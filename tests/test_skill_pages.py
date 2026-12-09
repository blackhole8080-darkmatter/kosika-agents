"""Each agent's skills page keeps matching the agent it describes.

A page is skills/NAME/SKILL.md in the open skill format. These checks are
about structure and honesty, not about what a model answers: the page has
every section, its command and input fit the agent's main.kos, the sites it
names are sites the agent's header names, the hands it lists are the hands
in kits.kos, and it carries a rating and an untested line.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
SECTIONS = [
    "What it does", "Use it when", "What it may touch", "Limits",
    "Example", "Test", "Checked on", "Rating",
]
FIRST_SET = ["digest", "researcher", "gatherer", "hands", "coder", "lookout", "study", "desk"]


def pages() -> dict[str, str]:
    return {p.parent.name: p.read_text(encoding="utf-8") for p in sorted(SKILLS.glob("*/SKILL.md"))}


def section(text: str, title: str) -> str:
    m = re.search(r"^## " + re.escape(title) + r"[^\n]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    assert m, f"no section {title}"
    return m.group(1).strip()


def workflow_params(program: str, name: str) -> list[str]:
    m = re.search(r"^workflow " + re.escape(name) + r"\(([^)]*)\)", program, re.M)
    assert m, f"no workflow {name}"
    return [p.split(":")[0].strip() for p in m.group(1).split(",") if p.strip()]


class SkillPageTests(unittest.TestCase):
    def test_the_first_set_has_a_page_each(self) -> None:
        self.assertEqual(sorted(FIRST_SET), sorted(set(FIRST_SET) & set(pages())))

    def test_every_page_has_its_name_and_every_section(self) -> None:
        for name, text in pages().items():
            with self.subTest(agent=name):
                front = re.match(r"---\nname: (.+)\ndescription: (.+)\n---\n", text)
                self.assertIsNotNone(front, "frontmatter")
                self.assertEqual(front.group(1), name)
                self.assertGreater(len(front.group(2)), 20)
                for title in SECTIONS:
                    self.assertGreater(len(section(text, title)), 10, title)

    def test_the_agent_exists_and_the_example_fits_its_program(self) -> None:
        for name, text in pages().items():
            with self.subTest(agent=name):
                main = ROOT / "agents" / name / "main.kos"
                self.assertTrue(main.is_file())
                program = main.read_text(encoding="utf-8")
                example = section(text, "Example")
                cmd = re.search(r"^Command: `(.+)`$", example, re.M)
                self.assertIsNotNone(cmd, "Command line")
                words = cmd.group(1).split()
                self.assertEqual(words[0], "kosika")
                self.assertIn(words[1], ("run", "studio"))
                if words[1] == "run":
                    self.assertIn("main.kos", words)
                    flow = words[words.index("--workflow") + 1] if "--workflow" in words else "main"
                    params = workflow_params(program, flow)
                    inp = re.search(r"^Input: (.+)$", example, re.M)
                    self.assertIsNotNone(inp, "Input line")
                    if inp.group(1).startswith("{"):
                        given = json.loads(inp.group(1))
                        self.assertTrue(set(given) <= set(params), f"{set(given)} not in {params}")
                for i, w in enumerate(words):
                    if w == "--allow-site":
                        self.assertIn(words[i + 1], program, "site not named in the agent's header")

    def test_the_hands_on_the_hands_page_are_the_kits(self) -> None:
        text = pages()["hands"]
        touch = section(text, "What it may touch")
        kits = (ROOT / "agents" / "hands" / "kits.kos").read_text(encoding="utf-8")
        found = re.findall(r'\{name: "([^"]+)".*?hands: \[(.*?)\]', kits, re.S)
        self.assertGreaterEqual(len(found), 3)
        for name, hands in found:
            with self.subTest(kit=name):
                mine = re.search(re.escape(name) + r" has ([^;.]+)", touch)
                self.assertIsNotNone(mine, f"{name} not on the page")
                listed = set(mine.group(1).split())
                self.assertEqual(listed, set(re.findall(r'"([^"]+)"', hands)))

    def test_every_page_rates_itself_and_says_what_is_untested(self) -> None:
        for name, text in pages().items():
            with self.subTest(agent=name):
                self.assertRegex(section(text, "Rating"), r"\b\d+/10\b")
                self.assertRegex(section(text, "Rating"), r"Untested: .{15,}")
                self.assertNotIn("\u2014", text)
                self.assertIn("kosika test main.kos", section(text, "Checked on"))

    def test_the_index_page_is_up_to_date(self) -> None:
        import importlib.util

        spec = importlib.util.spec_from_file_location("skills_index", SKILLS / "build_index.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertEqual((SKILLS / "index.html").read_text(encoding="utf-8"), mod.render())


if __name__ == "__main__":
    unittest.main()
