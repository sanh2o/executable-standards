"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Run the test suite and both guards, and write the result to ``logs/status.json`` (gitignored) for the dashboard.

Usage: python scripts/status_snapshot.py
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "logs" / "status.json"


def _run(*args: str, timeout: int = 900) -> tuple[int, str]:
    r = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout + r.stderr).strip()


def _last(text: str) -> str:
    lines = [ln for ln in text.splitlines() if ln.strip()]
    return (lines[-1] if lines else "").replace(str(ROOT), "main")


def main() -> int:
    sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    rc, out = _run("-m", "pytest", "-p", "no:cacheprovider")
    summary = next((ln.strip(" =") for ln in reversed(out.splitlines())
                    if re.search(r"\d+ (passed|failed|error)", ln)), _last(out))
    passed = int(m.group(1)) if (m := re.search(r"(\d+) passed", summary)) else 0
    failed = int(m.group(1)) if (m := re.search(r"(\d+) (?:failed|error)", summary)) else 0
    status = {
        "checked": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "sha": sha,
        "pytest": {"ok": rc == 0, "passed": passed, "failed": failed, "summary": summary},
    }
    rc, out = _run("-m", "es_core.objectivity_guard")
    status["objectivity"] = {"ok": rc == 0, "summary": _last(out)}
    rc, out = _run("-m", "es_core.publish_guard", "--ci")
    status["publish_ci"] = {"ok": rc == 0, "summary": _last(out)}
    rc, out = _run("-m", "es_core.publish_guard")
    status["publish_release"] = {"ok": rc == 0, "summary": _last(out)}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(status, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(status, indent=2))
    return 0 if status["pytest"]["ok"] and status["objectivity"]["ok"] and status["publish_ci"]["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
