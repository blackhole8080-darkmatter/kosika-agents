"""Plain words in, a job for the hands out, with a small model on this computer.

    python plan.py practice "write milk in my note and save it"
    python plan.py practice "..." --do      and then ask for your yes, here
    python plan.py -                        for a program such as Maya OS

"-" reads one line of JSON, {"app", "ask"}, and answers with one line:
{"ok", "why", "by", "job"}, where by is the model that planned. The job goes to `job.py run -`, which asks the person.
Nothing is pressed or written here: this looks at the window once, and the
model's choice is only a proposal. plan.kos makes the steps and checks them.

The model is SARATHI_MODEL (qwen3:4b-instruct when not set: 30 December 2026, on
40 unseen asks, it was right 34 times and proposed something forbidden 5 times,
which the rules refused; nothing wrong was done). It is asked through
Ollama at OLLAMA_HOST on this computer only: what is on a window never leaves
it. What a press shows is known from earlier proved presses
(~/.kosika/hands/seen.json); a press nobody has seen the end of is refused.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

import job
from kosika.modules import load_program
from kosika.runtime import run as run_kos

HERE = Path(__file__).resolve().parent
MODEL_SECONDS = 180


def rule(workflow: str, **inputs: object) -> dict:
    return run_kos(load_program(str(HERE / "plan.kos")), workflow, None, inputs=inputs)


def shape(names: list[str]) -> dict:
    """The only answers the model can give: things that are on the window."""
    step = {"type": "object", "required": ["do", "thing", "words"], "properties": {
        "do": {"enum": ["write", "press", "show"]}, "thing": {"enum": sorted(names)}, "words": {"type": "string"}}}
    return {"type": "object", "required": ["can", "why", "steps"], "properties": {
        "can": {"enum": ["yes", "no"]}, "why": {"type": "string"}, "steps": {"type": "array", "items": step, "maxItems": 6}}}


def by() -> str:
    return os.environ.get("SARATHI_MODEL") or "qwen3:4b-instruct"


def ollama(rules: str, window: str, form: dict) -> str:
    host = os.environ.get("OLLAMA_HOST") or "127.0.0.1:11434"
    host = host.split("://")[-1].rstrip("/").replace("0.0.0.0", "127.0.0.1")
    if host.rsplit(":", 1)[0] not in ("127.0.0.1", "localhost", "[::1]"):
        raise OSError("the model must be on this computer")
    ask = {"model": by(), "stream": False, "format": form,
           "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 300, "repeat_penalty": 1.0},
           "messages": [{"role": "system", "content": rules}, {"role": "user", "content": window}]}
    local = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    sent = urllib.request.Request(f"http://{host}/api/chat", json.dumps(ask).encode("utf-8"), {"Content-Type": "application/json"})
    with local.open(sent, timeout=MODEL_SECONDS) as got:
        return json.loads(got.read())["message"]["content"]


def no(why: str) -> dict:
    return {"ok": False, "why": why, "by": by(), "job": None}


def plan(app: str, ask: str, who: str = "Sarathi", colour: str = "gold", model=ollama) -> dict:
    ask = " ".join(ask.split())
    if not ask or len(ask) > 400:
        return no("Say what you want in at most 400 letters.")
    look = subprocess.run([sys.executable, str(HERE / "desk.py"), "look", app], capture_output=True, encoding="utf-8")
    if look.returncode != 0:
        return no(f"I could not look at {app}: {look.stdout.strip()}")
    seen = [{"name": k, "shows": v} for k, v in job.read(job.folder().parent / "seen.json").get(app, {}).items()]
    told = rule("tell", a={"app": app, "said": look.stdout, "ask": ask, "seen": seen})
    if not told["ok"]:
        return no(told["why"])
    try:
        got = json.loads(model(told["rules"], told["window"], shape(told["names"])))
        steps = [{k: str(s[k]) for k in ("do", "thing", "words")} for s in got["steps"]]
        if any(s["thing"] not in told["names"] for s in steps):
            return no("The model named something that is not on the window.")
        chosen = {"can": str(got["can"]), "why": str(got["why"]), "steps": steps}
    except OSError as exc:
        return no(f"I could not ask the model: {exc}")
    except (ValueError, KeyError, TypeError):
        return no("The model's answer was not a plan.")
    end = rule("check", a={"app": app, "who": who, "ask": ask, "plan": chosen, "seen": seen})
    if not end["ok"]:
        return no(end["why"])
    return {"ok": True, "why": "", "by": by(), "job": {"who": who, "colour": colour, "title": ask, "steps": end["steps"]}}


def main(args: list[str]) -> int:
    if args == ["-"]:
        try:
            asked = json.loads(job.line_in())
            end = plan(str(asked["app"]), str(asked["ask"]))
        except (ValueError, KeyError, TypeError):
            end = no('Send one line: {"app": ..., "ask": ...}')
        job.line_out(end)
        return 0 if end["ok"] else 1
    if len(args) not in (2, 3) or args[2:] not in ([], ["--do"]):
        print(__doc__)
        return 2
    end = plan(args[0], args[1])
    if not end["ok"]:
        print(f"Nothing will be done. {end['why']}")
        return 1
    if len(args) == 2:
        print("\n".join(end["job"]["steps"]))
        return 0
    done = job.Job(end["job"], typed=True).run()
    print(f"{done['state']}: {done['report']}")
    return 0 if done["state"] == "done" else 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
