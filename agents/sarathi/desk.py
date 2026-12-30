"""Sarathi's eyes and hand on this Windows computer. It decides nothing:
main.kos does, and Kosika asks the person before each run of this file.

    python desk.py look APP
    python desk.py show  APP WINDOW ID KIND NAME VALUE
    python desk.py press APP WINDOW ID KIND NAME VALUE
    python desk.py write APP WINDOW ID KIND NAME VALUE WORDS
    python desk.py nothing WHY

WINDOW, ID, KIND, NAME and VALUE are what `look` said. view.ps1 looks again
just before acting and does nothing if any of them changed.

How it ends:
    0  done; after press and write, the window as it is now follows
    2  not possible, nothing was done
    3  Escape was held, nothing was done
    4  something changed since the look, nothing was done
    5  there was nothing to do
    8  the action may have begun and nobody can say how it ended

With SARATHI_PRETEND=FILE.json it works on a pretend desktop (pretend.py)
in place of the real one, on any computer. The tests use it.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
HANDS = HERE.parent / "hands"
#: The programs it may look at: the window's class, its title, or both.
APPS = {
    "notepad": {"class": "Notepad", "title": ""},
    "calculator": {"class": "ApplicationFrameWindow", "title": "Calculator"},
    "practice": {"class": "", "title": "Kosika practice"},
}
#: Kosika keeps this much of what a program says; a longer view is cut at a
#: whole line and says so.
MOST = 40000
SAFE_ENDS = (0, 2, 4)
ACT_SECONDS = 20
#: Whose hands these are: each agent has its own pointer, name and colour.
AGENT = os.environ.get("SARATHI_AGENT", "Sarathi")
COLOUR = os.environ.get("SARATHI_COLOUR", "gold")


def kept(text: object) -> str:
    """One line, whatever the window wrote: main.kos's `kept` does the same."""
    flat = str(text or "").replace("\\", "\\\\").replace("\r\n", "\n").replace("\r", "\n")
    return flat.replace("\n", "\\n").replace("\t", "\\t")


def lines(view: dict) -> str:
    out = ["\t".join(("window", view["window"], kept(view["title"])))]
    size, whole = len(out[0]), bool(view.get("whole", True))
    for t in view["things"]:
        # A password field's words are never read, so there are none to say.
        value = "" if t["secret"] else kept(t["value"])
        line = "\t".join(("thing", t["id"], t["kind"], "on" if t["on"] else "off",
                          "secret" if t["secret"] else "plain", kept(t["name"]), value))
        if size + len(line) > MOST:
            whole = False
            break
        out.append(line)
        size += len(line) + 1
    return "\n".join([*out, "end\t" + ("whole" if whole else "cut")])


def windows(ask: dict) -> tuple[int, dict]:
    """Run view.ps1 on one ask. The ask goes in the environment, so no word in
    it can be taken for a flag."""
    began = ask["do"] in ("press", "write")
    try:
        ran = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(HERE / "view.ps1")],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=ACT_SECONDS,
            stdin=subprocess.DEVNULL, env={**os.environ, "SARATHI_ASK": json.dumps(ask)})
    except subprocess.TimeoutExpired:
        return (8 if began else 2), {"why": f"Windows did not answer in {ACT_SECONDS} seconds"}
    try:
        said = json.loads(ran.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return (8 if began else 2), {"why": (ran.stderr.strip() or "view.ps1 said nothing")[:300]}
    if ran.returncode not in SAFE_ENDS:
        return (8 if began else 2), said
    return ran.returncode, said


def escape_held() -> bool:
    if sys.platform != "win32":
        return False
    import ctypes

    return bool(ctypes.windll.user32.GetAsyncKeyState(0x1B) & 0x8000)


def point(x: int, y: int, state: str, wait: float) -> str:
    """Send the agent's own pointer there (the hands' pointer.py). Returns why it
    is not on the screen, or nothing when it says it is. The mouse is never moved."""
    folder = Path.home() / ".kosika" / "pointers"
    folder.mkdir(parents=True, exist_ok=True)
    target, ready = folder / f"{AGENT}.json", folder / f"{AGENT}.ready"
    fresh = ready.exists() and target.exists() and time.time() - target.stat().st_mtime < 80
    target.write_text(json.dumps({"x": x, "y": y, "state": state}), encoding="utf-8")
    if fresh:
        time.sleep(0.8)  # it glides over
        return ""
    ready.unlink(missing_ok=True)
    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NO_WINDOW", 0)
    env = dict(os.environ)
    beside = HERE.parents[2] / "kosika"
    if beside.exists():
        env.setdefault("KOSIKA_HOME", str(beside))
    trouble = folder / f"{AGENT}.log"
    with trouble.open("w", encoding="utf-8") as log:
        pointer = subprocess.Popen([sys.executable, str(HANDS / "pointer.py"), "--name", AGENT, "--colour", COLOUR],
                                   creationflags=flags, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
    until = time.time() + wait
    while time.time() < until:
        if ready.exists():
            time.sleep(0.8)  # it glides in
            return ""
        if pointer.poll() is not None:
            said = trouble.read_text(encoding="utf-8", errors="replace").strip().splitlines()
            return "the pointer stopped: " + (said[-1][:300] if said else "it did not say why")
        time.sleep(0.25)
    return f"the pointer did not come up in {wait:.0f} seconds"


def main(args: list[str]) -> int:
    if len(args) == 2 and args[0] == "nothing":
        print(args[1])
        return 5
    if len(args) < 2 or args[0] not in ("look", "show", "press", "write") or args[1] not in APPS:
        print("that is not something I can do")
        return 2
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9-]{0,23}", AGENT):
        print("an agent's name is letters, digits and -")
        return 2
    do, app = args[0], args[1]
    if len(args) != {"look": 2, "show": 7, "press": 7, "write": 8}[do]:
        print("the action does not name one window and one thing")
        return 2
    pretend = os.environ.get("SARATHI_PRETEND")
    if pretend:
        from pretend import Desk

        eyes, pointer = Desk(Path(pretend)).ask, lambda *_: ""
    elif sys.platform == "win32":
        eyes, pointer = windows, point
    else:
        print("this needs Windows")
        return 2
    ask = {"do": do, "app": app, **APPS[app]}
    if do == "look":
        code, said = eyes(ask)
        print(lines(said) if code == 0 else said.get("why", ""))
        return code
    ask.update(zip(("window", "id", "kind", "name", "value"), args[2:7]))
    ask["words"] = args[7] if do == "write" else ""
    code, there = eyes({**ask, "do": "check"})
    if code != 0:
        print(there.get("why", ""))
        return code
    if escape_held():
        return 3
    missing = pointer(there["x"], there["y"], {"show": "idle", "press": "press", "write": "typing"}[do], 30)
    if do == "show":
        if missing:
            print(missing)
        return 2 if missing else 0
    if escape_held():
        return 3
    code, said = eyes(ask)
    print(lines(said) if code == 0 else said.get("why", ""))
    return code


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", newline="\n")
    sys.exit(main(sys.argv[1:]))
