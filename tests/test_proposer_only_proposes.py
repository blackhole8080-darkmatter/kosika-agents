"""The proposer has no model, no tool and no agent: it can only compute a text."""
import re, unittest, pathlib

SRC = (pathlib.Path(__file__).resolve().parent.parent / "agents" / "proposer" / "main.kos").read_text(encoding="utf-8")
CODE = "\n".join(l for l in SRC.splitlines() if not l.lstrip().startswith("//"))


class ProposerOnlyProposes(unittest.TestCase):
    def test_no_model_tool_or_agent(self):
        for kw in ("model", "tool", "agent", "memory", "import"):
            self.assertIsNone(re.search(r"^%s\s" % kw, CODE, re.M), kw)


if __name__ == "__main__":
    unittest.main()
