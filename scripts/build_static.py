"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Build the static public edition of the dashboard (GitHub Pages): render the app in public mode and crawl every
internal link from the home page, writing one ``.html`` file per page. The only script allowed is the self-hosted
``static/live.js``; the result is checked for any other script, the disclaimer, and links that resolve to a file.

Usage: python scripts/build_static.py OUT_DIR
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from collections import deque
from pathlib import Path
from urllib.parse import urljoin, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from es_core import DISCLAIMER  # noqa: E402
from explorer import app as app_module  # noqa: E402

HREF = re.compile(r'<a\b[^>]*?\bhref="([^"]+)"')  # anchors only, as the app rewrites them
HOST = "http://static.invalid"
MAX_PAGES = 2000
SCRIPT = '<script src="static/live.js" defer></script>'


def _file_for(path: str) -> str:
    """URL path of a rendered link (``issues/ES-ISSUE-0001.html``) -> request path for the app."""
    p = path.lstrip("/")
    if p in ("", "index.html"):
        return "/"
    return "/" + (p[:-5] if p.endswith(".html") else p)


def build(out: Path) -> list[str]:
    app_module.SITE["public"] = True
    try:
        client = TestClient(app_module.app)
        out.mkdir(parents=True, exist_ok=True)
        seen: set[str] = set()
        queue: deque[str] = deque(["index.html"])
        written: list[str] = []
        problems: list[str] = []
        while queue and len(seen) < MAX_PAGES:
            rel = queue.popleft()
            if rel in seen:
                continue
            seen.add(rel)
            r = client.get(_file_for(rel))
            if r.status_code != 200:
                problems.append(f"{rel}: HTTP {r.status_code}")
                continue
            text = r.text
            if "<script" in text.replace(SCRIPT, "", 1).lower():
                problems.append(f"{rel}: contains a script other than static/live.js")
            if DISCLAIMER not in text:
                problems.append(f"{rel}: disclaimer missing")
            dest = out / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(text, encoding="utf-8")
            written.append(rel)
            page_url = f"{HOST}/{rel}"
            base = re.search(r'<base href="([^"]+)">', text)
            base_url = urljoin(page_url, base.group(1)) if base else page_url
            for href in HREF.findall(text):
                if href.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                target = urlsplit(urljoin(base_url, href.replace("&amp;", "&")))
                if not target.geturl().startswith(HOST):
                    continue
                path = target.path.lstrip("/")
                if path.startswith("static/"):
                    continue
                if "?" in href:
                    problems.append(f"{rel}: query-string link {href!r} cannot work on a static site")
                    continue
                if not path.endswith(".html"):
                    problems.append(f"{rel}: link {href!r} has no .html file")
                    continue
                if path not in seen:
                    queue.append(path)
        shutil.copytree(ROOT / "explorer" / "static", out / "static", dirs_exist_ok=True)
        (out / ".nojekyll").write_text("", encoding="utf-8")
        (out / "robots.txt").write_text("User-agent: *\nAllow: /\n", encoding="utf-8")
        if problems:
            raise SystemExit("static build failed:\n  " + "\n  ".join(problems))
        return written
    finally:
        app_module.SITE["public"] = False


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    args = ap.parse_args(argv)
    pages = build(args.out)
    print(f"wrote {len(pages)} pages to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
