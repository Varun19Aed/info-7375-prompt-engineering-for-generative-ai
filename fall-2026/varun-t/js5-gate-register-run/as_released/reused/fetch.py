"""The ONLY module allowed to open network connections (PLAN sections 4, 5, 6).

* validate_url(): parsed scheme / hostname / port / path / query checks (no prefix matching).
* http.client is used directly, so redirects are never followed by construction;
  any 3xx is reported as a failed attempt.
* Budgets: every attempt (retries included) is charged to a per-worker Allowance before it is made.
* Transport is injectable, so tests never contact a real board.

Nothing here runs by itself. Real network access only happens if RealTransport is passed to fetch().
"""
import sys

sys.dont_write_bytecode = True

import http.client
import re
import socket
import ssl
import time
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from common import Clock, append_line, load_budgets

CHUNK = 64 * 1024
USER_AGENT = "js4-job-agent/1.0"  # generic: no name, no email


class Refused(Exception):
    """A forbidden request was attempted (REF-ENDPOINT). No request is made."""


class BudgetExhausted(Exception):
    def __init__(self, what):
        super().__init__(what)
        self.what = what


# ---------------------------------------------------------------- allow-list
@dataclass(frozen=True)
class Row:
    name: str
    worker: str
    kind: str
    host: str
    path_re: "re.Pattern"
    query: str
    template: str


# Path templates for building URLs. The anchored regex in budgets.json is what actually gates a URL.
TEMPLATES = {
    "gitlab-list": "/v1/boards/gitlab/jobs",
    "gitlab-detail": "/v1/boards/gitlab/jobs/{id}",
    "palantir-list": "/v0/postings/palantir",
    "palantir-detail": "/v0/postings/palantir/{id}",
}


def rows_from_budgets(budgets):
    rows = []
    for r in budgets["allow_list"]:
        rows.append(Row(r["row"], r["worker"], r["kind"], r["host"], re.compile(r["path_regex"]), r["query"], TEMPLATES[r["row"]]))
    return rows


def validate_url(url, rows, max_length=200):
    """Return the matching Row or raise Refused. Parsed checks only (PLAN 5.2)."""
    if not isinstance(url, str) or not url or len(url) > max_length:
        raise Refused("length")
    if any(ord(c) < 33 or ord(c) > 126 for c in url):
        raise Refused("non-printable-ascii-or-space")
    if "\\" in url or "%" in url:
        raise Refused("backslash-or-percent")
    parts = urlsplit(url)
    if parts.scheme != "https":
        raise Refused("scheme")
    if "@" in parts.netloc or parts.username is not None or parts.password is not None:
        raise Refused("userinfo")
    try:
        port = parts.port
    except ValueError:
        raise Refused("port")
    if port not in (None, 443):
        raise Refused("port")
    if parts.fragment or "#" in url:
        raise Refused("fragment")
    host = parts.hostname
    if host is None:
        raise Refused("host")
    path = parts.path
    if "//" in path or any(seg in (".", "..") for seg in path.split("/")):
        raise Refused("path-segments")
    for row in rows:
        if host == row.host and parts.query == row.query and row.path_re.fullmatch(path):
            return row
    raise Refused("no-allow-list-row")


def build_url(rows, row_name, ident=None):
    """Build a URL from a row template and a validated id. Ids are untrusted data (PLAN 5.2 item 8)."""
    row = next(r for r in rows if r.name == row_name)
    path = row.template
    if "{id}" in path:
        if ident is None or not isinstance(ident, str):
            raise Refused("id-missing")
        path = path.replace("{id}", ident)
    url = "https://%s%s%s" % (row.host, path, ("?" + row.query) if row.query else "")
    validate_url(url, rows)  # the id must pass the row's own regex
    return url


def strip_query(url):
    return url.split("?", 1)[0]


# ---------------------------------------------------------------- budget allowance
@dataclass
class Allowance:
    """Fixed, non-transferable allowance for one worker process (PLAN 6.3). No shared counter."""

    worker: str
    requests_left: int
    retries_left: int
    bytes_left: int
    log_path: object = None
    requests_made: int = 0
    retries_made: int = 0
    bytes_read: int = 0
    log_extra: dict = field(default_factory=dict)

    @classmethod
    def for_worker(cls, budgets, worker, log_path=None):
        a = budgets["request_allowance_per_worker"]
        return cls(worker, a["total"], a["retry_pool"], budgets["byte_allowance_per_worker"][worker], log_path)

    def charge_request(self, url, attempt):
        """Charge BEFORE the attempt, and log the attempt BEFORE it is made."""
        if self.requests_left <= 0:
            raise BudgetExhausted("requests")
        if attempt > 0:
            if self.retries_left <= 0:
                raise BudgetExhausted("retry_pool")
            self.retries_left -= 1
            self.retries_made += 1
        self.requests_left -= 1
        self.requests_made += 1
        if self.log_path:
            append_line(self.log_path, {"worker": self.worker, "url": strip_query(url), "attempt": attempt,
                                        "requests_left": self.requests_left})

    def charge_bytes(self, n):
        self.bytes_read += n
        self.bytes_left -= n
        if self.bytes_left < 0:
            raise BudgetExhausted("bytes")


# ---------------------------------------------------------------- transports
class RealTransport:
    """HTTPS GET over http.client. No redirects followed, no proxies, certificate verification on."""

    def get(self, url, timeout):
        parts = urlsplit(url)
        conn = http.client.HTTPSConnection(parts.hostname, 443, timeout=timeout, context=ssl.create_default_context())
        target = parts.path + (("?" + parts.query) if parts.query else "")
        conn.request("GET", target, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        return _RealResponse(conn, conn.getresponse())


class _RealResponse:
    def __init__(self, conn, resp):
        self._conn, self._resp = conn, resp
        self.status = resp.status
        self.headers = {k.lower(): v for k, v in resp.getheaders()}

    def read(self, n):
        return self._resp.read(n)

    def close(self):
        try:
            self._conn.close()
        except Exception:
            pass


# ---------------------------------------------------------------- fetch
@dataclass
class FetchResult:
    url: str
    status: object = None  # int or None
    body: object = None  # bytes only if fully read within the cap
    headers: dict = field(default_factory=dict)
    reason: str = "ok"  # ok | http_404 | http_4xx | http_5xx | http_429 | redirect | oversize | timeout | error | budget | budget_bytes | retry_pool_exhausted | retry_after_too_long
    attempts: int = 0
    bytes_read: int = 0
    location: object = None  # untrusted Location header text, logged but never followed
    fetched_at: str = ""

    @property
    def ok(self):
        return self.reason == "ok" and self.status is not None and 200 <= self.status < 300 and self.body is not None


_TRANSIENT = (TimeoutError, socket.timeout, ConnectionError, ssl.SSLError, http.client.HTTPException, OSError)


def _printable(text, limit=200):
    return "".join(c if 32 <= ord(c) < 127 else "?" for c in str(text))[:limit]


def fetch(url, rows, allowance, cap, transport, budgets=None, sleeper=time.sleep, clock=None, timeout=20):
    """GET one allow-listed URL under the allowance. Never follows redirects. Never raises on network errors.

    Raises Refused (before anything is charged) if the URL fails validation.
    """
    budgets = budgets or load_budgets()
    clock = clock or Clock()
    cfg = budgets["retry"]
    validate_url(url, rows, budgets["url_limits"]["max_length"])
    res = FetchResult(url=url, fetched_at=clock.now())
    next_wait = 0
    for attempt in range(cfg["max_retries_per_url"] + 1):
        if attempt > 0:
            sleeper(next_wait)  # back-off (or Retry-After) before a retry
        elif allowance.requests_made > 0:
            sleeper(cfg["pause_between_requests_seconds"])
        try:
            allowance.charge_request(url, attempt)
        except BudgetExhausted as exc:
            res.reason = "retry_pool_exhausted" if exc.what == "retry_pool" else "budget"
            return res
        res.attempts = attempt + 1
        next_wait = cfg["backoff_seconds"][min(attempt, len(cfg["backoff_seconds"]) - 1)]
        try:
            resp = transport.get(url, timeout)
        except _TRANSIENT:
            res.status, res.reason = None, "timeout"
            continue
        except Exception:  # an unexpected transport error is still just a failed attempt
            res.status, res.reason = None, "error"
            continue
        try:
            res.status, res.headers = resp.status, dict(resp.headers or {})
            if 300 <= resp.status < 400:  # REF-REDIRECT: never followed, never retried
                res.reason, res.location = "redirect", _printable(res.headers.get("location", ""))
                return res
            if resp.status in (404, 410):
                res.reason = "http_404" if resp.status == 404 else "http_4xx"
                return res
            if resp.status == 429 or resp.status >= 500:
                res.reason = "http_429" if resp.status == 429 else "http_5xx"
                ra = res.headers.get("retry-after", "")
                if ra.isdigit():
                    if int(ra) > cfg["retry_after_ceiling_seconds"]:
                        res.reason = "retry_after_too_long"
                        return res
                    next_wait = int(ra)
                continue
            if resp.status >= 400:
                res.reason = "http_4xx"
                return res
            # 2xx: read within the cap, in chunks, charging bytes as they arrive
            length = res.headers.get("content-length", "")
            if length.isdigit() and int(length) > cap:
                res.reason = "oversize"
                return res
            chunks, total = [], 0
            while True:
                chunk = resp.read(CHUNK)
                if not chunk:
                    break
                total += len(chunk)
                res.bytes_read = total
                try:
                    allowance.charge_bytes(len(chunk))
                except BudgetExhausted:
                    res.reason = "budget_bytes"
                    return res
                if total > cap:
                    res.reason = "oversize"
                    return res
                chunks.append(chunk)
            res.body, res.reason = b"".join(chunks), "ok"
            return res
        except BudgetExhausted:
            res.reason = "budget"
            return res
        except _TRANSIENT:
            res.status, res.reason = None, "timeout"
            continue
        finally:
            try:
                resp.close()
            except Exception:
                pass
    return res
