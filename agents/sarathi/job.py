"""A job for an agent's hands: you say yes once to its exact steps, the agent
does them one by one under its own pointer, stops at the first one it cannot
prove, and reports. job.kos and main.kos decide; this keeps the files and the
clock.

    python job.py run JOB.json          ask, wait for the answer, do it, report
    python job.py here JOB.json         the same, but you type yes in this window
    python job.py run -                 the same, but only for the program that starts it
    python job.py list                  the jobs, newest last
    python job.py answer ID yes|no      your answer, from a terminal
    python job.py stop ID               stop it before its next action

JOB.json: {"who": "Anu", "colour": "pink", "title": "Shopping note",
           "steps": ["write \\"milk\\" in Note in practice",
                     "press Save in practice so that I see Saved"]}

A screen that shows jobs (Maya OS) needs only the folder ~/.kosika/hands/jobs
(KOSIKA_HANDS_HOME/jobs when that is set):

    ID.job.json     written here, whole, at every change: id, who, colour,
                    title, ask, seal, state, steps [{ask, state, said, at}],
                    asked_at, ends_at (of the wait), at, report, and events
                    [{n, at, said}] with n rising by one, so a screen that
                    reads now and then misses nothing
    ID.answer.json  written by the person's click: {"yes": true, "seal": ...}
    ID.stop         an empty file: stop

state is waiting, then working, then done or stopped; or refused, denied or
expired, when nothing was done. The seal is of the id, the agent and the exact
steps, so a yes counts for those steps only, and once. It does not prove who
said it: any program running as you can write the answer file. So hands never
act in a window that has such a file open, nor in Maya or a terminal, and a
step that cannot be undone (send, buy, delete ...) is refused, yes or no.

"run -" trusts no file for the yes. The program that starts it (Maya OS) holds
both ends, each message one line of UTF-8:

    in    the job, as in JOB.json, on one line
    out   the card: {"id", "who", "title", "ask", "steps": [...], "apps": [...], "seal", "ends_at"}
          (or, when the job is refused, the end below straight away)
    in    yes SEAL     anything else, or closing the pipe first, is a no
    out   an event for each thing that happens: {"id", "n", "at", "state",
          "said", "steps": [the state of each step, "" when not begun]}
    out   the end: {"id", "state", "report", "steps"}

Keep the pipe open while it works. Any further line, or closing the pipe, stops
the job before its next action, so hands never work on after their screen is
gone. Every line can be told by its fields: the card has "seal", an event has
"n", the end has "report".

Show the card from this pipe, not from ID.job.json, which another program could
change. ID.job.json is still written, as the record, with "answer": "pipe"; an
ID.answer.json is ignored, and ID.stop still stops. This keeps others from
answering Maya's card. It cannot keep a program from starting these hands with
a yes of its own.
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from kosika.ask_folder import ANSWER, ASK
from kosika.modules import load_program
from kosika.runtime import run as run_kos

HERE = Path(__file__).resolve().parent
WAIT_SECONDS = 600
STEP_SECONDS = 150
DRAW_SECONDS = 120
_ID = re.compile(r"[0-9]{8}-[0-9]{6}-[0-9a-f]{6}")
_NAME = re.compile(r"[A-Za-z][A-Za-z0-9-]{0,23}")
_COLOUR = re.compile(r"#[0-9a-fA-F]{6}|[a-z]{0,12}")


def folder() -> Path:
    home = os.environ.get("KOSIKA_HANDS_HOME")
    return (Path(home) if home else Path.home() / ".kosika" / "hands") / "jobs"


def now(later: float = 0) -> str:
    return (datetime.now(timezone.utc) + timedelta(seconds=later)).isoformat(timespec="seconds")


def rule(workflow: str, **inputs: object) -> dict:
    return run_kos(load_program(str(HERE / "job.kos")), workflow, None, inputs=inputs)


def seal(job: dict) -> str:
    said = json.dumps([job["id"], job["who"], job["title"], [s["ask"] for s in job["steps"]]], ensure_ascii=False)
    return hashlib.sha256(said.encode("utf-8")).hexdigest()


def write(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fresh = path.with_name(path.name + ".new")
    fresh.write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    for left in range(20, -1, -1):
        try:
            os.replace(fresh, path)
            return
        except PermissionError:  # Windows, while a screen is reading it
            if not left:
                raise
            time.sleep(0.05)


def read(path: Path) -> dict:
    try:
        got = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def line_in() -> str:
    """One line from the program that started this one; empty when it is gone.
    Read straight from the pipe, so a wait that ends early leaves no lock."""
    got = b""
    while not got.endswith(b"\n") and len(got) < 100_000:
        try:
            one = os.read(0, 1)
        except OSError:
            one = b""
        if not one:
            return ""
        got += one
    return got.decode("utf-8", "replace").strip()


def line_out(value: dict) -> None:
    try:
        print(json.dumps(value, ensure_ascii=False), flush=True)
    except OSError:  # nobody listens any more; the job's own file has it
        pass


def remember(app: str, name: str, shows: str) -> None:
    """What a proved press showed, so a later plan needs no guess (plan.py)."""
    file = folder().parent / "seen.json"
    seen = read(file)
    known = seen.setdefault(app, {})
    if known.get(name) != shows:
        known[name] = shows
        write(file, seen)


def draw_pointer(who: str, colour: str) -> subprocess.Popen | None:
    """Draw the agent's pointer while the person reads the card. The first time
    takes most of a minute on a small laptop; afterwards the pictures are kept.
    It shows nothing. A pointer that cannot be drawn is told by its step."""
    if sys.platform != "win32" or os.environ.get("SARATHI_PRETEND"):
        return None
    env = dict(os.environ)
    beside = HERE.parents[2] / "kosika"
    if beside.exists():
        env.setdefault("KOSIKA_HOME", str(beside))
    try:
        return subprocess.Popen([sys.executable, str(HERE.parent / "hands" / "pointer.py"), "--name", who, "--colour", colour, "--draw"],
                                env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return None


class Job:
    def __init__(self, asked: dict, piped: bool = False, typed: bool = False) -> None:
        steps = asked.get("steps")
        words = [asked.get(k, "") for k in ("who", "colour", "title")]
        if not isinstance(steps, list) or not all(isinstance(t, str) for t in [*steps, *words]):
            raise ValueError("a job is who, colour, title and a list of steps, all in words")
        who, colour, title = words
        if not _NAME.fullmatch(who):
            raise ValueError("who is a name of letters, digits and -, 24 at most")
        if not _COLOUR.fullmatch(colour):
            raise ValueError("colour is #rrggbb or one of Kosika's colour names")
        self.id = f"{datetime.now():%Y%m%d-%H%M%S}-{secrets.token_hex(3)}"
        self.now = {"id": self.id, "who": who, "colour": colour, "title": title, "ask": "", "seal": "", "state": "",
                    "steps": [{"ask": s, "state": "", "said": "", "at": ""} for s in steps],
                    "asked_at": now(), "ends_at": "", "at": "", "report": "", "events": []}
        self.now["seal"] = seal(self.now)
        self.now["answer"] = "pipe" if piped else "typed" if typed else "file"
        self.piped = piped
        self.typed = typed
        self.gone = False

    def file(self, end: str) -> Path:
        return folder() / f"{self.id}{end}"

    def become(self, state: str, report: str = "", said: str = "") -> None:
        self.now.update(state=state, at=now(), report=report)
        self.now["events"].append({"n": len(self.now["events"]) + 1, "at": self.now["at"], "said": said or report or state})
        write(self.file(".job.json"), self.now)
        if self.typed and state == "working":
            print(self.now["events"][-1]["said"], flush=True)
        if self.piped and state == "working":
            event = self.now["events"][-1]
            line_out({"id": self.id, "n": event["n"], "at": event["at"], "state": state, "said": event["said"], "steps": self.states()})

    def states(self) -> list[str]:
        return [s["state"] for s in self.now["steps"]]

    def stopped(self) -> bool:
        return self.gone or self.file(".stop").exists()

    def why_stopped(self) -> str:
        return "you pressed Stop" if self.file(".stop").exists() or not self.gone else "the screen that asked stopped it or was closed"

    def listen(self) -> None:
        """After the yes: any more from the starter, or its end, means stop."""
        line_in()
        self.gone = True

    def wait(self, seconds: float) -> str:
        """yes, no or expired. The yes must carry the seal of these steps."""
        until = time.monotonic() + seconds
        heard: list[str] = []
        if self.piped or self.typed:
            threading.Thread(target=lambda: heard.append(line_in()), daemon=True).start()
        while time.monotonic() < until:
            if self.stopped():
                return "no"
            if self.piped or self.typed:
                if heard:
                    return "yes" if heard[0] == ("yes" if self.typed else f"yes {self.now['seal']}") else "no"
                time.sleep(0.05)
                continue
            answer = self.file(".answer.json")
            if answer.exists():
                got = read(answer)
                return "yes" if got.get("yes") is True and got.get("seal") == self.now["seal"] else "no"
            time.sleep(0.3)
        return "expired"

    def step(self, text: str) -> dict:
        """One step, by main.kos. Its own questions are answered here: yes only
        to a look at this step's program and to the step's own action."""
        how = text.split(" ", 1)[0].lower()
        app = text.split(" so that I see ")[0].rsplit(" ", 1)[-1].lower()
        with tempfile.TemporaryDirectory() as held:
            asks, ask = Path(held) / "asks", Path(held) / "ask.json"
            asks.mkdir()
            ask.write_text(json.dumps({"a": {"text": text}}), encoding="utf-8")
            env = {**os.environ, "PYTHONUTF8": "1", "SARATHI_AGENT": self.now["who"], "SARATHI_COLOUR": self.now["colour"]}
            out = (Path(held) / "out.txt").open("w+", encoding="utf-8")
            with out:
                ran = subprocess.Popen(
                    [sys.executable, "-m", "kosika.cli", "run", str(HERE / "main.kos"), "--input", str(ask), "--allow-shell",
                     "--allow-folder", str(HERE), "--approve-in", str(asks)], cwd=held, env=env,
                    stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT)
                until, acted, seen = time.monotonic() + STEP_SECONDS, False, set()
                while ran.poll() is None and time.monotonic() < until:
                    for file in asks.glob("*" + ASK):
                        wants = read(file)
                        if file.name in seen or not wants:
                            continue
                        seen.add(file.name)
                        args = (wants.get("arguments") or {}).get("args") or []
                        looks = args[:3] == ["desk.py", "look", app] or args[:2] == ["desk.py", "nothing"]
                        acts = not acted and args[:3] == ["desk.py", how, app]
                        yes = (looks or acts) and not self.stopped()
                        acted = acted or (acts and yes)
                        write(file.with_name(file.name[: -len(ASK)] + ANSWER), {"answer": "yes" if yes else "no", "by": f"job {self.id}"})
                    time.sleep(0.05)
                late = ran.poll() is None
                if late:
                    ran.kill()
                    ran.wait()
                out.seek(0)
                said = [line for line in out.read().splitlines() if line.startswith("{")]
            if ran.returncode == 0 and said:
                return ast.literal_eval(said[-1])
            if acted:
                return {"state": "unknown", "said": "I lost sight of this step after it began. Please look at the window yourself."}
            return {"state": "nothing", "said": "Nothing was done." + (" It took too long." if late else "")}

    def run(self, wait_seconds: float = WAIT_SECONDS) -> dict:
        card = rule("card", j={"who": self.now["who"], "title": self.now["title"], "steps": [s["ask"] for s in self.now["steps"]]})
        if not card["ok"]:
            self.become("refused", card["why"])
            return self.now
        self.now.update(ask=card["ask"], ends_at=now(wait_seconds))
        self.become("waiting", said=card["ask"])
        if self.piped:
            line_out({**{k: self.now[k] for k in ("id", "who", "title", "ask", "seal", "ends_at")}, "steps": [s["ask"] for s in self.now["steps"]], "apps": card["apps"]})
        else:
            print(f"{card['ask']}\n" + "\n".join(f"  {n}. {s['ask']}" for n, s in enumerate(self.now["steps"], 1))
                  + ("\nType yes and press Enter. Anything else is a no." if self.typed else f"\nAnswer with: python job.py answer {self.id} yes"), flush=True)
        drawing = draw_pointer(self.now["who"], self.now["colour"])
        answer = self.wait(wait_seconds)
        if answer != "yes":
            self.become("expired" if answer == "expired" else "denied", "Nothing was done: " + ("nobody answered in time." if answer == "expired" else "you did not say yes."))
            return self.now
        if self.piped:
            threading.Thread(target=self.listen, daemon=True).start()
        self.become("working", said="You said yes.")
        until = time.monotonic() + DRAW_SECONDS
        while drawing and drawing.poll() is None and time.monotonic() < until and not self.stopped():
            time.sleep(0.05)
        why = ""
        for n, step in enumerate(self.now["steps"], 1):
            if self.stopped():
                why = self.why_stopped()
                break
            step.update(state="working", at=now())
            self.become("working", said=f"Step {n} began: {step['ask']}")
            told = self.step(step["ask"])
            step.update(state=told["state"], said=told["said"], at=now())
            press = re.fullmatch(r"press (.+) in (\S+) so that I see (.+)", step["ask"])
            if press and told["state"] == "proved":
                remember(press[2].lower(), press[1], press[3])
            self.become("working", said=f"Step {n}, {told['state']}: {told['said']}")
            go = rule("after", e={"state": told["state"]})
            if not go["go"]:
                why = self.why_stopped() if self.stopped() and told["state"] == "nothing" else go["why"]
                break
        end = rule("report", e={"who": self.now["who"], "title": self.now["title"], "why": why,
                                "steps": [{k: s[k] for k in ("ask", "state", "said")} for s in self.now["steps"]]})
        self.become(end["state"], end["text"])
        self.tell(end)
        return self.now

    def tell(self, end: dict) -> None:
        """One line in the agents' room, when this Kosika has one."""
        try:
            from kosika import agent_room

            agent_room.say(self.now["who"], end["text"], to="Kosi", about=self.now["title"],
                           kind="did" if end["state"] == "done" else "stuck", proof=end["proof"])
        except Exception:  # the job's own file has the report
            pass


def main(args: list[str]) -> int:
    if len(args) == 2 and args[0] in ("run", "here"):
        piped, typed = args == ["run", "-"], args[0] == "here"
        try:
            asked = json.loads(line_in()) if piped else read(Path(args[1]))
            job = Job(asked if isinstance(asked, dict) else {}, piped, typed)
        except ValueError as exc:
            line_out({"id": "", "state": "refused", "report": f"This is not a job: {exc}", "steps": []}) if piped else print(exc)
            return 2
        end = job.run()
        if piped:
            line_out({**{k: end[k] for k in ("id", "state", "report")}, "steps": job.states()})
        else:
            print(f"{end['state']}: {end['report']}")
        return 0 if end["state"] == "done" else 1
    if args == ["list"]:
        for file in sorted(folder().glob("*.job.json")):
            job = read(file)
            print(f"{job.get('id')}  {job.get('state')}  {job.get('who')}: {job.get('title')}  {job.get('report')}")
        return 0
    if len(args) >= 2 and args[0] in ("answer", "stop") and _ID.fullmatch(args[1]):
        job = read(folder() / f"{args[1]}.job.json")
        if args[0] == "stop" and len(args) == 2 and job.get("state") in ("waiting", "working"):
            (folder() / f"{args[1]}.stop").touch()
            return 0
        if args[0] == "answer" and len(args) == 3 and args[2] in ("yes", "no") and job.get("state") == "waiting" and job.get("answer") == "file":
            write(folder() / f"{args[1]}.answer.json", {"yes": args[2] == "yes", "seal": job["seal"]})
            return 0
        print("no such job is waiting for that")
        return 2
    print(__doc__)
    return 2


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
