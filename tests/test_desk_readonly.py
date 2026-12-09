"""The desk agent may only look. Reads agents/desk/main.kos as text and checks it."""
import re, unittest, pathlib

SRC = (pathlib.Path(__file__).resolve().parent.parent / "agents" / "desk" / "main.kos").read_text(encoding="utf-8")


def tools():
    return re.findall(r"^tool\s+(\w+)\s*\{(.*?)^\}", SRC, re.S | re.M)


class DeskReadOnly(unittest.TestCase):
    def test_has_tools(self):
        self.assertGreaterEqual(len(tools()), 3)

    def test_every_tool_only_observes(self):
        for name, body in tools():
            m = re.search(r"access:\s*(\w+)", body)
            self.assertIsNotNone(m, name)
            self.assertEqual(m.group(1), "observe", name)

    def test_agent_can_only_use_declared_observe_tools(self):
        names = {n for n, _ in tools()}
        m = re.search(r"agent\s+desk\s*\{.*?can:\s*\[(.*?)\]", SRC, re.S)
        self.assertIsNotNone(m)
        can = {x.strip() for x in m.group(1).split(",") if x.strip()}
        self.assertTrue(can and can <= names)

    def test_step_cap(self):
        m = re.search(r"max_steps:\s*(\d+)", SRC)
        self.assertIsNotNone(m)
        self.assertLessEqual(int(m.group(1)), 8)

    def test_no_write_words(self):
        code = "\n".join(l for l in SRC.splitlines()
                         if not l.lstrip().startswith("//") and "instructions:" not in l)
        for w in ("access: write", "access: act", "shell", "delete", "move_file"):
            self.assertNotIn(w, code)


if __name__ == "__main__":
    unittest.main()
