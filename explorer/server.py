"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Run the owner-only dashboard: ``python -m explorer.server [--host 127.0.0.1] [--port 8785]``.
Binds to loopback only; FrontDoor's owner-device proxy is the one way in from the tailnet.
"""

from __future__ import annotations

import argparse
import ipaddress
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

LOOPBACK_NAMES = {"localhost"}


def is_loopback(host: str) -> bool:
    if host in LOOPBACK_NAMES:
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[2])
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8785)
    args = ap.parse_args(argv)
    if not is_loopback(args.host):
        print(f"refusing to bind {args.host}: the dashboard is owner-only and binds to loopback (no public "
              "exposure before Gate G3)", file=sys.stderr)
        return 2
    import uvicorn

    from explorer.app import app
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning", access_log=False, proxy_headers=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
