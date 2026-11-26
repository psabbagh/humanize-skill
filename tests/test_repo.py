"""The repo as a whole: one skill in the shape the plugin hosts load, nothing private in it, and
the manifests pointing at it. Run from the repo root: python3 -m unittest discover -s tests"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "humanize"
PRIVATE = re.compile(r"pierre|/Users/|content-hub|ownhealth|roof\.ai|obsidian|repos/hq|op://|"
                     r"1password|claude-501|scratchpad|CLAIMS\.md", re.I)


class Skill(unittest.TestCase):
    def test_only_the_humanize_skill(self):
        self.assertEqual([p.name for p in (ROOT / "skills").iterdir() if p.is_dir()], ["humanize"])

    def test_frontmatter_and_openai_yaml(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\nname: humanize\n"))
        self.assertIn("$humanize", (SKILL / "agents" / "openai.yaml").read_text(encoding="utf-8"))

    def test_nothing_private_anywhere(self):
        for p in ROOT.rglob("*"):
            if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts \
                    and p.name not in ("test_repo.py", "LICENSE"):
                for line in p.read_text(encoding="utf-8").splitlines():
                    self.assertIsNone(PRIVATE.search(line), f"{p.relative_to(ROOT)}: {line.strip()}")
        self.assertFalse((SKILL / "CLAIMS.md").exists())


class Manifests(unittest.TestCase):
    def load(self, rel):
        return json.loads((ROOT / rel).read_text(encoding="utf-8"))

    def test_claude_and_codex_agree(self):
        c, x = self.load(".claude-plugin/plugin.json"), self.load(".codex-plugin/plugin.json")
        for k in ("name", "version", "description", "license", "homepage"):
            self.assertEqual(c[k], x[k], k)
        self.assertEqual(c["name"], "humanize")
        self.assertEqual(x["skills"], "./skills/")

    def test_marketplaces_point_at_this_plugin(self):
        cm = self.load(".claude-plugin/marketplace.json")
        self.assertEqual(cm["name"], "humanize-skill")
        self.assertEqual([(p["name"], p["source"]) for p in cm["plugins"]], [("humanize", "./")])
        am = self.load(".agents/plugins/marketplace.json")
        self.assertEqual(am["name"], "humanize-skill")
        self.assertEqual([(p["name"], p["source"]["path"]) for p in am["plugins"]], [("humanize", "./")])

    def test_readme_install_commands_match_the_manifests(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for cmd in ("claude plugin marketplace add psabbagh/humanize-skill",
                    "claude plugin install humanize@humanize-skill",
                    "codex plugin marketplace add psabbagh/humanize-skill",
                    "codex plugin add humanize@humanize-skill"):
            self.assertIn(cmd, readme)

    def test_readme_count_matches_the_tests(self):
        # the "40 kinds" in the README is the count EveryTell and the other tests cover, one test each
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("40 kinds of habit", readme)
        tests = (SKILL / "tests" / "test_humanize.py").read_text(encoding="utf-8")
        self.assertIn("40 kinds", tests)


if __name__ == "__main__":
    unittest.main()
