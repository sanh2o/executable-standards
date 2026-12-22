"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

The static public edition (GitHub Pages): builds, no script but the self-hosted one, every page has the disclaimer, every
internal link resolves to a written file, no owner-only wording or local addresses leak, and the app returns
to local mode afterwards.
"""

from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import urljoin

from es_core import DISCLAIMER
from es_core.cards import load_cards, load_issues
from explorer import app as app_module
from scripts.build_static import SCRIPT, build

ANCHOR = re.compile(r'<a\b[^>]*?\bhref="([^"]+)"')


def test_static_edition(tmp_path: Path):
    pages = build(tmp_path)
    assert app_module.SITE["public"] is False
    assert "index.html" in pages
    for i in load_issues():
        assert f"issues/{i['id']}.html" in pages
    for c in load_cards().values():
        if c.get("archetypes"):
            assert f"cards/{c['id']}.html" in pages
    for rel in pages:
        text = (tmp_path / rel).read_text(encoding="utf-8")
        assert DISCLAIMER in text
        assert text.count(SCRIPT) == 1 and "<script" not in text.replace(SCRIPT, "").lower()
        assert "127.0.0.1" not in text or "esctl.sh start" in text  # only the run-locally hint
        assert "/home/" not in text and "owner-only ·" not in text
        assert "<form" not in text
        base = re.search(r'<base href="([^"]+)">', text).group(1)
        root = urljoin(f"http://x/{rel}", base)
        for href in ANCHOR.findall(text):
            if href.startswith(("http", "#")):
                continue
            target = urljoin(root, href).split("#")[0].replace("http://x/", "")
            assert (tmp_path / target).is_file(), (rel, href)
    for name in app_module.STATIC_FILES:
        assert (tmp_path / "static" / name).is_file()
    assert "ideas.html" in pages and "countries/IN.html" in pages
    assert "ops.html" in pages
    home = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "Same design, seven rulebooks" in home and "public edition" in home
    ops = (tmp_path / "ops.html").read_text(encoding="utf-8")
    assert "How this began" in ops and "public edition" in ops
