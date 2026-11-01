"""Fetch one public Greenhouse board. Only hosts in config.ALLOWED_HOSTS are ever contacted,
including across redirects, which are followed manually so each hop is checked before it is requested."""
import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import requests

from jobagent import config
from jobagent.errors import DisallowedHostError, FetchError
from jobagent.evidence import save_evidence, stamp, utcnow

REDIRECT_CODES = {301, 302, 303, 307, 308}


def check_url(url: str) -> None:
    parts = urlsplit(url)
    try:
        port = parts.port
    except ValueError as e:
        raise DisallowedHostError(f"refusing URL with invalid port: {url}") from e
    ok = (
        parts.scheme == "https"
        and parts.hostname in config.ALLOWED_HOSTS
        and parts.username is None
        and parts.password is None
        and port in (None, 443)
    )
    if not ok:
        raise DisallowedHostError(f"refusing to fetch {url!r}: not https on an approved host {sorted(config.ALLOWED_HOSTS)}")


def board_url(board: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", board or ""):
        raise FetchError(f"invalid board identifier: {board!r}")
    return f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true"


@dataclass
class FetchResult:
    raw: bytes
    path: Path
    meta: dict


def fetch_board(board: str, session, out_dir: Path, now: datetime | None = None, url: str | None = None) -> FetchResult:
    now = now or utcnow()
    start = url or board_url(board)
    current, hops = start, 0
    while True:
        check_url(current)  # before every request, including redirect targets
        try:
            resp = session.get(current, timeout=config.FETCH_TIMEOUT_S, allow_redirects=False, headers={"Accept": "application/json"})
        except requests.RequestException as e:
            raise FetchError(f"fetch failed: {e}") from e
        if resp.status_code in REDIRECT_CODES:
            hops += 1
            location = resp.headers.get("Location")
            if hops > config.MAX_REDIRECTS or not location:
                raise FetchError("too many redirects or redirect without Location")
            current = urljoin(current, location)
            continue
        break
    if resp.status_code != 200:
        raise FetchError(f"unexpected HTTP status {resp.status_code} from {current}")
    raw = resp.content
    if len(raw) > config.MAX_BODY_BYTES:
        raise FetchError("response body too large")
    try:
        payload = json.loads(raw)
    except ValueError as e:
        raise FetchError("response is not JSON") from e
    if not isinstance(payload, dict) or not isinstance(payload.get("jobs"), list):
        raise FetchError("response JSON lacks a 'jobs' list")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{board}_{stamp(now)}.json"
    meta = save_evidence(
        path,
        raw,
        {
            "kind": "real_fetch",
            "board": board,
            "requested_url": start,
            "final_url": current,
            "http_status": resp.status_code,
            "fetched_at": now.isoformat(),
            "content_type": resp.headers.get("Content-Type"),
        },
    )
    return FetchResult(raw, path, meta)


def new_session() -> requests.Session:
    s = requests.Session()
    s.headers["User-Agent"] = "job-search-agent-1/0.1 (read-only research script)"
    return s
