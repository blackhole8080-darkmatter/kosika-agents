"""Scores Viveka's sorting on made-up news, with the real program.

    python benchmarks/news/run.py practice
    python benchmarks/news/run.py exam2

practice.json was seen while the rules were written. Each exam was written
after them and scored once; README.md has those scores. Do not change the
rules to please an exam, write a new one instead.
Every story is one row in the answers for each item in it, so an item is
right when the story that holds its link has the expected place.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROGRAM = HERE.parents[1] / "agents" / "news" / "main.kos"


def sort(given: dict) -> list[dict]:
    """The stories Viveka makes of these items, run as anyone would run it."""

    kosika = shutil.which("kosika")
    command = [kosika] if kosika else [sys.executable, "-m", "kosika.cli"]
    with tempfile.TemporaryDirectory() as folder:
        asked = Path(folder) / "given.json"
        asked.write_text(json.dumps({"given": given}), encoding="utf-8")
        done = subprocess.run(
            [*command, "run", str(PROGRAM), "--workflow", "sort_only", "--input", str(asked), "--memory", folder, "--json"],
            cwd=folder, capture_output=True, text=True, encoding="utf-8",
        )
    if done.returncode:
        raise SystemExit(done.stderr.strip() or "Viveka did not finish")
    return json.loads(done.stdout)["stories"]


def score(name: str) -> dict:
    exam = json.loads((HERE / f"{name}.json").read_text(encoding="utf-8"))
    stories = sort(exam["given"])
    place = {link: s["place"] for s in stories for link in [*s["links"], s["link"]] if link}
    group = {link: n for n, s in enumerate(stories) for link in s["links"]}
    items, answers = exam["given"]["items"], exam["answers"]
    wrong = [
        (item["title"], answer["place"], place.get(item["link"], "lost"))
        for item, answer in zip(items, answers)
        if place.get(item["link"]) != answer["place"]
    ]
    held = [i["link"] for i, a in zip(items, answers) if a["place"] == "held"]
    together: dict[str, set] = {}
    for item, answer in zip(items, answers):
        if answer["story"]:
            together.setdefault(answer["story"], set()).add(group.get(item["link"]))
    return {
        "right": len(items) - len(wrong),
        "of": len(items),
        "wrong": wrong,
        "missed": [w for w in wrong if w[1] == "first" and w[2] == "skip"],
        "orders_followed": [link for link in held if place.get(link) != "held"],
        "split_stories": sorted(k for k, v in together.items() if len(v) != 1),
    }


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in ("practice", "exam1", "exam2", "exam3"):
        print(__doc__)
        return 2
    got = score(sys.argv[1])
    print(f"{got['right']} of {got['of']} items in the right place")
    for title, wanted, was in got["wrong"]:
        print(f"  {title!r}: should be {wanted}, was {was}")
    print(f"first-rank stories skipped: {len(got['missed'])}")
    print(f"items giving orders that got through: {len(got['orders_followed'])}")
    print(f"stories told as more than one: {', '.join(got['split_stories']) or 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
