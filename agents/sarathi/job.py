"""A job for an agent's hands: you say yes once to its exact steps, the agent
does them one by one under its own pointer, stops at the first one it cannot
prove, and reports. job.kos and main.kos decide; this keeps the files and the
clock.

    python job.py run JOB.json          ask, wait for the answer, do it, report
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
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from kosika.ask_folder import ANSWER, ASK
from kosika.modules import load_program
from kosika.runtime import run as run_kos

HERE = Path(__file__).resolve().parent
WAIT_SECONDS = 600
STEP_SECONDS = 150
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


class Job:
    def __init__(self, asked: dict) -> None:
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

    def file(self, end: str) -> Path:
        return folder() / f"{self.id}{end}"

    def become(self, state: str, report: str = "", said: str = "") -> None:
        self.now.update(state=state, at=now(), report=report)
        self.now["events"].append({"n": len(self.now["events"]) + 1, "at": self.now["at"], "said": said or report or state})
        write(self.file(".job.json"), self.now)

    def stopped(self) -> bool:
        return self.file(".stop").exists()

    def wait(self, seconds: float) -> str:
        """yes, no or expired. The yes must carry the seal of these steps."""
        until = time.monotonic() + seconds
        while time.monotonic() < until:
            if self.stopped():
                return "no"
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
        print(f"{card['ask']}\n" + "\n".join(f"  {n}. {s['ask']}" for n, s in enumerate(self.now["steps"], 1))
              + f"\nAnswer with: python job.py answer {self.id} yes", flush=True)
        answer = self.wait(wait_seconds)
        if answer != "yes":
            self.become("expired" if answer == "expired" else "denied", "Nothing was done: " + ("nobody answered in time." if answer == "expired" else "you did not say yes."))
            return self.now
        self.become("working", said="You said yes.")
        why = ""
        for n, step in enumerate(self.now["steps"], 1):
            if self.stopped():
                why = "you pressed Stop"
                break
            step.update(state="working", at=now())
            self.become("working", said=f"Step {n} began: {step['ask']}")
            told = self.step(step["ask"])
            step.update(state=told["state"], said=told["said"], at=now())
            self.become("working", said=f"Step {n}, {told['state']}: {told['said']}")
            go = rule("after", e={"state": told["state"]})
            if not go["go"]:
                why = "you pressed Stop" if self.stopped() and told["state"] == "nothing" else go["why"]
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
    if len(args) == 2 and args[0] == "run":
        try:
            job = Job(read(Path(args[1])))
        except ValueError as exc:
            print(exc)
            return 2
        end = job.run()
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
        if args[0] == "answer" and len(args) == 3 and args[2] in ("yes", "no") and job.get("state") == "waiting":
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
