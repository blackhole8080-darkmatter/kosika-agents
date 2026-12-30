"""A whole job for an agent's hands: one yes, several steps, one report. On
Sarathi's pretend desktop anywhere, and in a real window on Windows."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import threading
import time
import unittest

from test_sarathi import HOME, OnPretendDesk, OnRealWindow

spec = importlib.util.spec_from_file_location("sarathi_job", HOME / "job.py")
hands = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hands)

NOTE = 'write "milk" in Note in practice'
SAVE = "press Save in practice so that I see Saved"


class Jobs:
    """Gives a job a home of its own, and answers its card."""

    def do(self, steps: list[str], answer: object = True, *, wait: float = 60, on=None, who: str = "Anu") -> dict:
        os.environ["KOSIKA_HANDS_HOME"] = os.environ["KOSIKA_KOSI_HOME"] = str(self.work / "home")
        self.addCleanup(os.environ.pop, "KOSIKA_HANDS_HOME", None)
        self.addCleanup(os.environ.pop, "KOSIKA_KOSI_HOME", None)
        if "SARATHI_PRETEND" in self.env:
            os.environ["SARATHI_PRETEND"] = self.env["SARATHI_PRETEND"]
            self.addCleanup(os.environ.pop, "SARATHI_PRETEND", None)
        job = hands.Job({"who": who, "colour": "pink", "title": "Shopping note", "steps": steps})
        over = threading.Event()

        def person() -> None:
            answered = False
            while not over.is_set():
                now = hands.read(job.file(".job.json"))
                if now.get("state") == "waiting" and not answered and answer is not None:
                    yes = {"yes": True, "seal": now["seal"]} if answer is True else answer
                    hands.write(job.file(".answer.json"), yes)
                    answered = True
                if on and now:
                    on(job, now)
                time.sleep(0.05)

        watching = threading.Thread(target=person)
        watching.start()
        try:
            end = job.run(wait)
        finally:
            over.set()
            watching.join()
        self.assertEqual(hands.read(job.file(".job.json")), end)
        self.assertEqual([e["n"] for e in end["events"]], list(range(1, len(end["events"]) + 1)))
        return end


class PretendJobs(Jobs, OnPretendDesk):
    def states(self, end: dict) -> list[str]:
        return [s["state"] for s in end["steps"]]

    def test_one_yes_covers_the_steps_and_each_is_proved(self) -> None:
        file = self.desk()
        end = self.do([NOTE, "show Send in practice", SAVE])
        self.assertEqual((end["state"], self.states(end), self.acts(file)), ("done", ["proved", "shown", "proved"], 2), end)
        self.assertIn("all 3 steps are done", end["report"])

    def test_without_a_true_yes_nothing_is_done(self) -> None:
        file = self.desk()
        for answer, state, wait in (({"yes": False}, "denied", 60), ({"yes": True, "seal": "of another job"}, "denied", 60),
                                    ({"yes": "true"}, "denied", 60), (None, "expired", 1)):
            with self.subTest(answer=answer):
                self.assertEqual(self.do([NOTE], answer, wait=wait)["state"], state)
        self.assertEqual(self.acts(file), 0)

    def test_it_stops_at_the_first_step_it_cannot_prove(self) -> None:
        file = self.desk()
        end = self.do(["press Save in practice so that I see Printed", NOTE])
        self.assertEqual((end["state"], self.states(end), self.acts(file)), ("stopped", ["unproved", ""], 1), end)
        file = self.desk()
        end = self.do(["press Hang in practice so that I see Hung", NOTE])
        self.assertEqual((end["state"], self.states(end), self.acts(file)), ("stopped", ["unknown", ""], 1), end)

    def test_a_job_with_a_step_that_is_yours_is_never_asked(self) -> None:
        file = self.desk()
        end = self.do([NOTE, "press Send in practice so that I see Sent"])
        self.assertEqual((end["state"], self.acts(file)), ("refused", 0))
        self.assertIn("stays yours", end["report"])

    def test_stop_ends_it_before_the_next_action(self) -> None:
        file = self.desk()

        def stop_after_one(job, now) -> None:
            if now["steps"][0]["state"] == "proved":
                job.file(".stop").touch()

        end = self.do([NOTE, SAVE, "show Note in practice"], on=stop_after_one)
        self.assertEqual((end["state"], self.states(end)[0], self.acts(file)), ("stopped", "proved", 1), end)
        self.assertIn("you pressed Stop", end["report"])

    def test_names_that_are_not_names_are_refused(self) -> None:
        for bad in ({"who": "../x"}, {"who": "Anu", "colour": "--name"}, {"who": "Anu", "steps": "all"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                hands.Job({"colour": "pink", "title": "T", "steps": [NOTE], **bad})


class PipedJobs(OnPretendDesk):
    """The program that starts the hands holds the only way to say yes."""

    def start(self, steps: list[str]) -> tuple[subprocess.Popen, dict]:
        env = {**os.environ, **self.env, "KOSIKA_HANDS_HOME": str(self.work / "home"), "KOSIKA_KOSI_HOME": str(self.work / "home")}
        ran = subprocess.Popen([sys.executable, str(HOME / "job.py"), "run", "-"], stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, encoding="utf-8", env=env)
        self.addCleanup(ran.communicate)
        self.addCleanup(ran.kill)
        job = {"who": "Anu", "colour": "pink", "title": "Café note", "steps": steps}
        ran.stdin.write(json.dumps(job, ensure_ascii=False) + "\n")
        ran.stdin.flush()
        return ran, json.loads(ran.stdout.readline())

    def answer(self, ran: subprocess.Popen, said: str) -> list[dict]:
        """Everything after the card. An empty answer closes the pipe."""
        if not said:
            return [json.loads(line) for line in ran.communicate(timeout=120)[0].splitlines()]
        ran.stdin.write(said)
        ran.stdin.flush()
        lines = [json.loads(ran.stdout.readline())]
        while "report" not in lines[-1]:
            lines.append(json.loads(ran.stdout.readline()))
        return lines

    def test_the_starters_yes_counts_and_no_file_does(self) -> None:
        file = self.desk()
        ran, card = self.start([NOTE])
        self.assertEqual((card["title"], card["steps"], card["apps"]), ("Café note", [NOTE], ["practice"]))
        jobs = self.work / "home" / "jobs"
        hands.write(jobs / f"{card['id']}.answer.json", {"yes": True, "seal": card["seal"]})
        time.sleep(1.5)
        self.assertEqual(hands.read(jobs / f"{card['id']}.job.json")["state"], "waiting")
        self.assertEqual(self.acts(file), 0)
        *events, end = self.answer(ran, f"yes {card['seal']}\n")
        self.assertEqual((end["state"], end["steps"], self.acts(file)), ("done", ["proved"], 1), end)
        self.assertEqual([e["n"] for e in events], [2, 3, 4])

    def test_it_stops_when_its_screen_is_gone(self) -> None:
        file = self.desk()
        ran, card = self.start([NOTE, SAVE, "show Note in practice"])
        ran.stdin.write(f"yes {card['seal']}\n")
        ran.stdin.flush()
        while json.loads(ran.stdout.readline())["steps"][0] != "proved":
            pass
        end = json.loads(ran.communicate(timeout=120)[0].splitlines()[-1])
        self.assertEqual((end["state"], end["steps"][0], end["steps"][2]), ("stopped", "proved", ""), end)
        self.assertEqual(self.acts(file), 1)

    def test_anything_else_from_the_starter_is_a_no(self) -> None:
        file = self.desk()
        for said in ("no\n", "yes\n", "yes of-another-job\n", ""):
            with self.subTest(said=said):
                ran, _ = self.start([NOTE])
                self.assertEqual(self.answer(ran, said)[-1]["state"], "denied")
        self.assertEqual(self.acts(file), 0)

    def test_yes_can_be_typed_where_it_is_asked(self) -> None:
        file, job = self.desk(), self.work / "job.json"
        job.write_text(json.dumps({"who": "Anu", "title": "Note", "steps": [NOTE]}), encoding="utf-8")
        env = {**os.environ, **self.env, "KOSIKA_HANDS_HOME": str(self.work / "home"), "KOSIKA_KOSI_HOME": str(self.work / "home")}
        for said, state, acts in (("no\n", "denied", 0), ("yes\n", "done", 1)):
            ran = subprocess.run([sys.executable, str(HOME / "job.py"), "here", str(job)], input=said,
                                 stdout=subprocess.PIPE, encoding="utf-8", env=env, timeout=120)
            self.assertIn(f"{state}: ", ran.stdout)
            self.assertEqual(self.acts(file), acts)

    def test_a_refused_job_shows_no_card(self) -> None:
        self.desk()
        _, first = self.start(["press Send in practice so that I see Sent"])
        self.assertEqual((first["state"], "seal" in first), ("refused", False))


class RealJob(Jobs, OnRealWindow):
    def test_a_real_job(self) -> None:
        end = self.do([NOTE, SAVE, "show Send in practice"])
        self.picture()
        print("\n".join(e["said"] for e in end["events"]))
        self.assertEqual(end["state"], "done", end)


if __name__ == "__main__":
    unittest.main()
