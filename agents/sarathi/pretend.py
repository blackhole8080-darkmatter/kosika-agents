"""A pretend desktop with one window, kept in a JSON file, answering the same
asks as view.ps1. Each thing may say what pressing it does:

    {"window": "w1", "title": "Kosika practice", "acts": 0, "things": [
      {"id": "2", "kind": "Button", "name": "Save", "adds": {"id": "9", "kind": "Text", "name": "Saved"}}]}

"adds" puts a new thing on the window; "hangs" does the press but never says so.
"between": {...} changes the window just after it was first looked at, as a busy
program would. "acts" counts what was really done, so a test can see that
nothing was done, or that it was done once, and "log" says what, in order.
"""

from __future__ import annotations

import json
from pathlib import Path


def full(thing: dict) -> dict:
    return {"value": "", "on": True, "secret": False, **thing}


def kept(text: str) -> str:
    from desk import kept as one_line

    return one_line(text)


class Desk:
    def __init__(self, file: Path) -> None:
        self.file = file
        self.now = json.loads(file.read_text(encoding="utf-8"))

    def save(self) -> None:
        self.file.write_text(json.dumps(self.now), encoding="utf-8")

    def view(self) -> dict:
        return {"window": self.now["window"], "title": self.now["title"], "things": [full(t) for t in self.now["things"]]}

    def ask(self, ask: dict) -> tuple[int, dict]:
        if ask["do"] == "look":
            seen = self.view()
            if "between" in self.now:
                self.now.update(self.now.pop("between"))
                self.save()
            return 0, seen
        if ask["window"] != self.now["window"]:
            return 4, {"why": "it is another window now"}
        thing = next((t for t in self.now["things"] if t["id"] == ask["id"]), None)
        if thing is None:
            return 4, {"why": f"'{ask['name']}' is gone"}
        t = full(thing)
        if (t["kind"], kept(t["name"]), "" if t["secret"] else kept(t["value"])) != (ask["kind"], ask["name"], ask["value"]):
            return 4, {"why": f"'{ask['name']}' is not as it was"}
        if ask["do"] == "check":
            return 0, {"x": 10, "y": 10}
        if t["secret"] or not t["on"]:
            return 2, {"why": f"'{ask['name']}' cannot be used"}
        self.now["acts"] = self.now.get("acts", 0) + 1
        self.now.setdefault("log", []).append([ask["do"], t["name"], *([ask["words"]] if ask["do"] == "write" else [])])
        if ask["do"] == "write":
            thing["value"] = t["value"] + ask["words"]
        if "adds" in thing:
            self.now["things"].append(thing["adds"])
        self.save()
        if thing.get("hangs"):
            return 8, {"why": "no answer"}
        return 0, self.view()
