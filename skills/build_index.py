"""Writes skills/index.html, one card per skills page.

    python skills/build_index.py          write the page
    python skills/build_index.py --check  exit 1 if the page is out of date

Plain HTML, no scripts. The cards come only from the pages' own words.
"""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORDER = ["digest", "researcher", "gatherer", "hands", "coder", "lookout", "study", "desk"]
ACCENT = {"digest": "#e8a33d", "researcher": "#4fb0c6", "gatherer": "#7bc67b", "hands": "#e8a33d",
          "coder": "#e58bb0", "lookout": "#9a8cf0", "study": "#d9c25b", "desk": "#8fa3b8"}


def part(text: str, title: str) -> str:
    m = re.search(r"^## " + re.escape(title) + r"[^\n]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    return m.group(1).strip() if m else ""


def render() -> str:
    cards = []
    names = [n for n in ORDER if (HERE / n / "SKILL.md").is_file()]
    names += sorted(p.parent.name for p in HERE.glob("*/SKILL.md") if p.parent.name not in names)
    for n in names:
        t = (HERE / n / "SKILL.md").read_text(encoding="utf-8")
        desc = re.search(r"^description: (.+)$", t, re.M).group(1)
        rating = re.search(r"(\d+)/10", part(t, "Rating"))
        score = rating.group(0) if rating else "unrated"
        untested = re.search(r"^Untested: (.+)$", part(t, "Rating"), re.M)
        c = ACCENT.get(n, "#e8a33d")
        cards.append(
            f'<section style="--c:{c}"><h2>{html.escape(n)}<span>{html.escape(score)}</span></h2>'
            f"<p>{html.escape(desc)}</p>"
            f"<h3>May touch</h3><p>{html.escape(part(t, 'What it may touch'))}</p>"
            f"<h3>Limits</h3><p>{html.escape(part(t, 'Limits'))}</p>"
            f"<h3>Untested</h3><p>{html.escape(untested.group(1) if untested else '')}</p></section>"
        )
    return (
        '<!doctype html><meta charset="utf-8"><title>Kosika agents: skills</title>'
        "<style>body{margin:0;background:#0b0b0d;color:#f1ece2;font:15px/1.5 system-ui,sans-serif;padding:32px}"
        "h1{font-size:26px;margin:0 0 4px}.sub{color:#a9a39a;margin:0 0 24px}"
        ".grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:16px}"
        "section{background:#141417;border:1px solid #2a2a2f;border-top:3px solid var(--c);border-radius:10px;padding:16px 18px}"
        "h2{margin:0 0 6px;font-size:20px;text-transform:capitalize;display:flex;justify-content:space-between}"
        "h2 span{color:var(--c);font-size:16px}h3{margin:12px 0 2px;font-size:12px;letter-spacing:.08em;"
        "text-transform:uppercase;color:var(--c)}p{margin:0;color:#d8d2c6}</style>"
        "<h1>Kosika agents: skills</h1><p class=sub>One page per agent, from skills/NAME/SKILL.md. "
        "Ratings are honest checks, not promises.</p><div class=grid>" + "".join(cards) + "</div>\n"
    )


def main(argv: list[str]) -> int:
    out = HERE / "index.html"
    page = render()
    if "--check" in argv:
        return 0 if out.is_file() and out.read_text(encoding="utf-8") == page else 1
    out.write_text(page, encoding="utf-8", newline="\n")
    print(f"wrote {out.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
