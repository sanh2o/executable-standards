"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Render SOURCES.md from config/sources.yaml (the register is the single source of truth).

Usage:  python scripts/render_sources.py            # write SOURCES.md
        python scripts/render_sources.py --check    # exit 1 if SOURCES.md is stale (used by tests/CI)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "config" / "sources.yaml"
OUT = ROOT / "SOURCES.md"

DISCLAIMER = (
    "Research, education, and cross-code comparison tool. Not for engineering design. "
    "Always verify against the current official published standard."
)
PILOT_TITLES = {
    "civil_water": "civil_water — drinking-water limits",
    "electrical_grid": "electrical_grid — low-voltage supply band at the consumer's terminals",
    "life_safety_building": "life_safety_building — stairs, ramps, guards, ceilings and doors",
    "mechanical_thermal": "mechanical_thermal — machinery noise at work",
    "structural_loads": "structural_loads — truck weight on roads and bridges",
}
TIER1 = ["US", "CA", "IN", "UK", "EU", "JP", "AU"]

HEADER = f"""# SOURCES — ExecutableStandards

> {DISCLAIMER}

Generated from `config/sources.yaml` by `scripts/render_sources.py`. Edit the register, not this file.

## Rules (clean room)

- Only official texts that are free to read. Each source has an access class and a storage rule:
  - `public_domain` / `open_licence`: a private copy may be kept in `sources/raw/` (gitignored) to compute its SHA-256.
  - `free_to_read` / `registration_required`: readable free of charge but not licensed for redistribution. Same
    private-copy rule; the repository holds numbers, own-words summaries and pinpoint quotes of 25 words or fewer.
  - `paywalled`: never downloaded, stored, quoted or paraphrased. Cite by number and edition only.
- No source text is ever committed. `sources/` is gitignored and `es_core/publish_guard.py` blocks document
  binaries (`.pdf`, `.docx`, …) anywhere in the publishable tree.
- Every number used in a finding lives in a clause card with units, the canonical URL, the SHA-256 where one
  exists, and a pinpoint citation.
- `http_status` is what an automated check from the server saw on the `checked` date. Several government sites
  refuse or time out for non-browser clients; that is recorded as such rather than hidden.
"""


def _disc(src: dict) -> list[str]:
    d = src["discipline"]
    return d if isinstance(d, list) else [d]


def _cell(s: object) -> str:
    return str(s if s is not None else "—").replace("|", "\\|").replace("\n", " ")


def render(doc: dict) -> str:
    sources = doc["sources"]
    lines = [HEADER]

    lines.append("## Coverage by discipline (Tier-1)\n")
    lines.append("| Discipline | " + " | ".join(TIER1) + " |")
    lines.append("|---|" + "---|" * len(TIER1))
    for disc in PILOT_TITLES:
        row = []
        for j in TIER1:
            ids = [s["id"] for s in sources if s["jurisdiction"] == j and disc in _disc(s) and s["role"] == "pilot"]
            ctx = [s["id"] for s in sources if s["jurisdiction"] == j and disc in _disc(s) and s["role"] == "context"]
            row.append(", ".join(f"`{i}`" for i in ids) or (f"gap (context: `{ctx[0]}`)" if ctx else "gap"))
        lines.append(f"| `{disc}` | " + " | ".join(row) + " |")
    lines.append("")

    for disc, title in PILOT_TITLES.items():
        lines.append(f"## {title}\n")
        lines.append("| ID | Jur. | Title | Issuer | Access | Store | SHA-256 | Checked / HTTP | Role |")
        lines.append("|---|---|---|---|---|---|---|---|---|")
        for s in sources:
            if disc in _disc(s) and s["role"] != "excluded":
                sha = f"`{s['sha256'][:12]}…`" if s["sha256"] else "—"
                lines.append(
                    f"| `{s['id']}` | {s['jurisdiction']} | [{_cell(s['title'])}]({s['url']}) | {_cell(s['issuer'])} | "
                    f"{s['access']} | {s['store']} | {sha} | {s['checked']} · {_cell(s['http_status'])} | {s['role']} |"
                )
        lines.append("")
        notes = [s for s in sources if disc in _disc(s) and s["role"] != "excluded"]
        lines.append("Licence and access notes:\n")
        for s in notes:
            extra = f" {s['notes']}" if s.get("notes") else ""
            lines.append(f"- `{s['id']}`: {s['licence_note']}{extra}")
        lines.append("")

    lines.append("## Explicit copyright exclusions (never downloaded, stored or quoted)\n")
    lines.append("| ID | Title | Issuer | Access | Why excluded |")
    lines.append("|---|---|---|---|---|")
    for s in sources:
        if s["role"] == "excluded":
            lines.append(f"| `{s['id']}` | {_cell(s['title'])} | {_cell(s['issuer'])} | {s['access']} | "
                         f"{_cell(s['licence_note'])} |")
    lines.append("")

    lines.append("## Full SHA-256 of privately held copies\n")
    for s in sources:
        if s["sha256"]:
            lines.append(f"- `{s['id']}`: `{s['sha256']}`")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    text = render(yaml.safe_load(REGISTER.read_text(encoding="utf-8")))
    if args.check:
        current = OUT.read_text(encoding="utf-8") if OUT.is_file() else ""
        if current != text:
            print("SOURCES.md is stale: run python scripts/render_sources.py")
            return 1
        return 0
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
