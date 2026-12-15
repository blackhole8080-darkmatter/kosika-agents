"""Small model first: a Kosika program in a router reply must check, after
Kosika mends its shape if it can; only a failed check asks a bigger model."""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))

import kosika_gate  # noqa: E402
import learning_router  # noqa: E402
import router  # noqa: E402

KOSIKA_HOME = Path(os.environ.get("KOSIKA_HOME") or ROOT.parent / "kosika")

GOOD = "```kosika\nrecord A { n: Number }\nfn twice(a: A) -> A {\n  return {n: a.n * 2}\n}\nworkflow main(a: A) -> A {\n  answer = twice(a: a)\n}\n```"
RETURN_AT_END = "```kosika\nrecord A { n: Number }\nfn twice(a: A) -> A {\n  return {n: a.n * 2}\n}\nworkflow main(a: A) -> A {\n  b = twice(a: a)\n  return b\n}\n```"
CUT_OFF = "Here it is:\n```kosika\nrecord A { n: Number }\nworkflow main(a: A) -> A {\n  answer = tw"
HOPELESS = "```kosika\nrecord A { n: Number }\nworkflow main(a: A) -> A {\n  answer = nowhere(a: a)\n}\n```"


def fake_check(source: str) -> str | None:
    """Stands in for kosika-native check: rejects the two mistakes above."""
    if "nowhere(" in source:
        return "Unknown function 'nowhere'"
    body = source.split("workflow", 1)[1] if "workflow" in source else ""
    return "Unexpected workflow item 'return'" if "return" in body else None


def real_mend():
    return kosika_gate.load_mend(KOSIKA_HOME)


CONFIG = {
    "models": {"local": {"id": "l", "url": "u", "key": ""}, "strong": {"id": "s", "url": "u", "key": "K"}},
    "routes": {"easy": ["local", "strong"], "quick": ["local", "strong"], "strong": ["strong", "local"]},
    "quick_when": {"max_chars": 2500},
    "failure_words": ["Traceback"],
    "cool_seconds": 20,
    "timeout_seconds": 5,
}


class Scripted(learning_router.LearningRouter):
    def __init__(self, script: dict, mend=None) -> None:
        folder = Path(tempfile.mkdtemp())
        super().__init__(json.loads(json.dumps(CONFIG)), folder / "log.jsonl", learning_router.Ledger(folder / "ledger.json"))
        self.script = script
        self.asked: list[str] = []
        self._gate = (fake_check, mend)
        self.kept.find = lambda body: None
        self.kept.heard = lambda *a: None

    def route(self, start: str) -> list[str]:
        return list(CONFIG["routes"][start])

    def ask(self, name: str, body: dict) -> dict:
        self.asked.append(name)
        return router.reply_of(self.script[name])


def ask(r: Scripted) -> tuple[int, dict]:
    return r.answer({"messages": [{"role": "user", "content": "write main.kos"}]})


class GateTests(unittest.TestCase):
    def test_only_whole_programs_are_checked(self) -> None:
        self.assertEqual(kosika_gate.programs("no code here"), [])
        self.assertEqual(kosika_gate.programs("```kosika\nlet x = 1\n```"), [])
        self.assertEqual(len(kosika_gate.programs(GOOD)), 1)

    def test_a_checking_program_passes_unchanged(self) -> None:
        verdict = kosika_gate.gate(GOOD, fake_check)
        self.assertTrue(verdict.ok)
        self.assertEqual(verdict.text, GOOD)

    @unittest.skipUnless((KOSIKA_HOME / "kosika" / "shape_fix.py").exists(), "no Kosika checkout with shape_fix.py")
    def test_a_mendable_program_passes_mended(self) -> None:
        verdict = kosika_gate.gate(RETURN_AT_END, fake_check, real_mend())
        self.assertTrue(verdict.ok)
        self.assertEqual(verdict.mended, ("return-step:main",))
        self.assertNotIn("return b", verdict.text)

    def test_a_program_that_cannot_be_mended_is_a_problem(self) -> None:
        verdict = kosika_gate.gate(HOPELESS, fake_check, real_mend())
        self.assertFalse(verdict.ok)
        self.assertIn("nowhere", verdict.why)


    def test_a_cut_off_program_is_a_problem(self) -> None:
        self.assertTrue(kosika_gate.cut_off(CUT_OFF))
        self.assertFalse(kosika_gate.cut_off(GOOD))
        self.assertFalse(kosika_gate.cut_off("no code here"))
        verdict = kosika_gate.gate(CUT_OFF, fake_check)
        self.assertFalse(verdict.ok)
        self.assertIn("cut off", verdict.why)
        # A closed program followed by a cut-off one is still cut off.
        self.assertFalse(kosika_gate.gate(GOOD + "\n" + CUT_OFF, fake_check).ok)


class RouterTests(unittest.TestCase):
    def test_a_cut_off_reply_asks_the_next_model(self) -> None:
        r = Scripted({"local": CUT_OFF, "strong": GOOD})
        code, reply = ask(r)
        self.assertEqual((code, r.asked), (200, ["local", "strong"]))
        self.assertIn("twice", reply["choices"][0]["message"]["content"])

    def test_the_ledger_never_puts_a_cloud_model_before_the_local_one(self) -> None:
        folder = Path(tempfile.mkdtemp())
        ledger = learning_router.Ledger(folder / "ledger.json")
        for _ in range(5):
            ledger.note("plain", "strong", True, 100)
            ledger.note("plain", "local", False, 90000)
        r = learning_router.LearningRouter(json.loads(json.dumps(CONFIG)), folder / "log.jsonl", ledger)
        r.local.body = {"messages": [{"role": "user", "content": "write main.kos"}]}
        r.local.kind = "plain"
        saved = learning_router.kosika_order
        learning_router.kosika_order = lambda *a: None
        try:
            self.assertEqual(r.route("quick")[0], "local")
            self.assertEqual(r.route("strong")[0], "local")
            os.environ["KOSIKA_ROUTER_CHECK"] = "0"
            self.assertEqual(r.route("quick")[0], "strong")
        finally:
            learning_router.kosika_order = saved
            os.environ.pop("KOSIKA_ROUTER_CHECK", None)

    def test_think_goes_only_to_local_models(self) -> None:
        sent: list[dict] = []

        class Answer:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def fake_open(request, timeout=None):
            sent.append(json.loads(request.data))
            return Answer()

        config = json.loads(json.dumps(CONFIG))
        for model in config["models"].values():
            model["url"] = "http://127.0.0.1:9/v1/chat/completions"
        r = router.Router(config, Path(tempfile.mkdtemp()) / "log.jsonl")
        saved_open, saved_load = router.urllib.request.urlopen, router.json.load
        router.urllib.request.urlopen = fake_open
        router.json.load = lambda answer: router.reply_of("ok")
        os.environ.setdefault("K", "test-key")
        try:
            body = {"messages": [{"role": "user", "content": "hi"}], "think": False}
            r.ask("local", body)
            r.ask("strong", body)
        finally:
            router.urllib.request.urlopen, router.json.load = saved_open, saved_load
        self.assertIn("think", sent[0])
        self.assertNotIn("think", sent[1])

    def test_the_small_model_answers_when_its_program_checks(self) -> None:
        r = Scripted({"local": GOOD, "strong": GOOD})
        code, reply = ask(r)
        self.assertEqual((code, r.asked), (200, ["local"]))

    def test_a_failed_check_asks_the_next_model(self) -> None:
        r = Scripted({"local": HOPELESS, "strong": GOOD})
        code, reply = ask(r)
        self.assertEqual((code, r.asked), (200, ["local", "strong"]))
        self.assertIn("twice", reply["choices"][0]["message"]["content"])

    @unittest.skipUnless((KOSIKA_HOME / "kosika" / "shape_fix.py").exists(), "no Kosika checkout with shape_fix.py")
    def test_kosika_mends_the_small_models_program_instead_of_asking_more(self) -> None:
        r = Scripted({"local": RETURN_AT_END, "strong": GOOD}, mend=real_mend())
        code, reply = ask(r)
        self.assertEqual((code, r.asked), (200, ["local"]))
        self.assertEqual(reply["kosika_mended"], ["return-step:main"])

    def test_when_no_program_checks_the_first_comes_back_marked(self) -> None:
        r = Scripted({"local": HOPELESS, "strong": HOPELESS})
        code, reply = ask(r)
        self.assertEqual(code, 200)
        self.assertTrue(reply["kosika_unchecked"])
        self.assertEqual(r.asked, ["local", "strong"])

    def test_edits_are_never_checked(self) -> None:
        r = Scripted({"local": HOPELESS, "strong": GOOD})
        code, _ = r.answer({"messages": [{"role": "user", "content": "x <<<<<<< FIND y"}]})
        self.assertEqual(r.asked, ["local"])


@unittest.skipUnless(shutil.which("go") and (KOSIKA_HOME / "native").is_dir(), "needs Go and a Kosika checkout")
class EngineTests(unittest.TestCase):
    def test_the_go_engine_check_tells_good_from_bad(self) -> None:
        found = learning_router.engine()
        self.assertIsNotNone(found)
        check = kosika_gate.engine_check(found)
        self.assertIsNone(check(kosika_gate.programs(GOOD)[0]))
        self.assertIn("return", check(kosika_gate.programs(RETURN_AT_END)[0]))


if __name__ == "__main__":
    unittest.main()
