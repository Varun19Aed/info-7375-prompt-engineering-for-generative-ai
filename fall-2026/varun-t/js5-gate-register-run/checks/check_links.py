"""Does every relative link in the Markdown files open? It does not check that the target supports the sentence."""
import re
import sys
from pathlib import Path

root, bad, n = Path(__file__).resolve().parent.parent, [], 0
for f in sorted(root.rglob("*.md")):
    if "evaluation/isolated" in str(f) or f.relative_to(root).parts[0] in ("demo", "demo_code", "as_released"):
        continue
    for link in re.findall(r"\]\(([^)\s]+)\)", f.read_text(encoding="utf-8")):
        if not link.startswith(("http", "#", "mailto")):
            n += 1
            if not (f.parent / link.split("#")[0]).exists():
                bad.append("%s -> %s" % (f.relative_to(root), link))
print("%d links checked, %d broken" % (n, len(bad)), *bad, sep="\n")
sys.exit(bool(bad))
