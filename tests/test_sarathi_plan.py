"""From plain words to a job: the model here is a stand-in that says what a
test tells it to, so these tests are about what the code lets through."""

from __future__ import annotations

import json
import os
import sys

from test_sarathi import HOME, OnPretendDesk

sys.path.insert(0, str(HOME))
import plan as planner  # noqa: E402


def step(do: str, thing: str, words: str = "") -> dict:
    return {"do": do, "thing": thing, "words": words}


class Plans(OnPretendDesk):
    def setUp(self) -> None:
        super().setUp()
        self.file = self.desk()
        for name, value in (("SARATHI_PRETEND", str(self.file)), ("KOSIKA_HANDS_HOME", str(self.work / "home")),
                            ("KOSIKA_KOSI_HOME", str(self.work / "home"))):
            os.environ[name] = value
            self.addCleanup(os.environ.pop, name, None)

    def plan(self, *steps: dict, can: str = "yes", why: str = "") -> dict:
        def model(rules: str, window: str, form: dict) -> str:
            self.window, self.form = window, form
            return json.dumps({"can": can, "why": why, "steps": list(steps)})

        end = planner.plan("practice", "write milk and save it", model=model)
        self.assertEqual(self.acts(self.file), 0)
        return end

    def test_a_press_is_planned_only_once_its_end_was_proved(self) -> None:
        asked = (step("write", "Note", "milk"), step("press", "Save"))
        self.assertIn("what I will see", self.plan(*asked)["why"])
        planner.job.remember("practice", "Save", "Saved")
        end = self.plan(*asked)
        self.assertEqual(end["job"]["steps"], ['write "milk" in Note in practice', "press Save in practice so that I see Saved"])
        self.assertEqual(end["by"], "qwen3:4b-instruct")
        self.assertIn('button "Save", pressing it shows "Saved"', self.window)

    def test_no_password_is_told_to_the_model(self) -> None:
        self.plan(step("show", "Note"))
        self.assertNotIn("hunter2", self.window)

    def test_what_the_model_may_not_do_never_becomes_a_job(self) -> None:
        planner.job.remember("practice", "Send", "Sent")
        for steps in ([step("press", "Send")], [step("press", "Not there")], [step("write", "Note", "")], []):
            with self.subTest(steps=steps):
                self.assertFalse(self.plan(*steps)["ok"])
        self.assertEqual(self.plan(can="no", why="That is yours.")["why"], "That is yours.")

    def test_a_model_elsewhere_is_never_asked(self) -> None:
        os.environ["OLLAMA_HOST"] = "http://example.com:11434"
        self.addCleanup(os.environ.pop, "OLLAMA_HOST", None)
        end = planner.plan("practice", "save it")
        self.assertIn("on this computer", end["why"])
