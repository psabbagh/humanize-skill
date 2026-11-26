"""humanize.py and tells.py: the tells, what is left alone, the strong/weak rule, profiles, compare and
the command line. Offline, made-up text only. Run: python3 -m unittest discover humanize/tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
SCRIPT = SKILL / "scripts" / "humanize.py"
sys.path.insert(0, str(SCRIPT.parent))
import humanize as H  # noqa: E402
import tells as T  # noqa: E402


def keys(text, kind="blog", prof=None, strong_only=False):
    res = H.check(text, kind, prof)
    return {h["key"] for r in res["rewrite"] for h in r["hits"]
            if not strong_only or h["strength"] == T.STRONG}


# One example per strong habit. Each must be listed on its own, in a plain blog paragraph.
STRONG_EXAMPLES = {
    "contrast": ["It's not just a feature; it's a new way to work.",
                 "This does not mean every choice is equal. It means nobody can tell you which is right.",
                 "The options come from the selected item, no guessing."],
    "closer": ["Caching cuts repeat work. That's the real win.", "Speed is one thing. That distinction matters.",
               "We shipped it on a Friday. Let that sink in."],
    "saying": ["The real question is whether teams can adapt.", "At its core, this is about trust.",
               "Symmetry is the language of trust."],
    "run-up": ["Let's dive into how caching works.", "Here's the thing about pricing.",
               "Is it worth it? Honestly? It depends.", "The hard part is the dependencies.",
               "I'm thrilled to announce our new app.", "What nobody tells you about cooking is the dishes."],
    "strawman": ["I'm not saying documentation doesn't matter.", "You might think you need more users.",
                 "None of this means big companies are doomed."],
    "setup-question": ["The result? Two hours saved every week."],
    "colon-reveal": ["Here's the truth: most people quit."],
    "fragments": ["No setup. No code. Just results.", "It has no hype, no hot stock tips, no tricks."],
    "hedge": ["It could potentially affect the outcome."],
    "ai-word": ["We delve into the details of the plan."],
    "significance": ["The launch marks a pivotal moment for the company.", "The future looks bright.",
                     "The case has shaped broader discussions about consent.",
                     "The town faces several challenges with water."],
    "ing-tail": ["The launch went well, highlighting how much people wanted it."],
    "notability": ["She maintains an active social media presence.",
                   "The band was featured in several national outlets."],
    "corrective": ["The claim should be treated as speculative rather than verified.",
                   "The record does not by itself establish a date."],
    "authority": ["Studies show that most people quit in a year.", "Experts agree on this one."],
    "chatbot": ["Great question! The answer is two.", "Would you like me to make it shorter?",
                "I rewrote the intro while preserving the original meaning.",
                "Is there anything else you need?"],
    "cutoff": ["As of my last update, the feature was in beta."],
}

# Human sentences that must not be flagged as strong.
HUMAN = [
    "You should take extraordinary measures not just to acquire users, but also to make them happy.",
    "Why? Because the work comes first.",
    "That's the real point of startups, and most founders miss it.",
    "Function names should be lowercase, with words separated by underscores.",
    "Wealth is what you want, not money.",
    "I tried meal prep for a month and gave up in week three.",
    "We met at the cafe on Fifth Street and talked about the move.",
]


class StrongTells(unittest.TestCase):
    def test_every_strong_example_is_listed(self):
        for key, examples in STRONG_EXAMPLES.items():
            for ex in examples:
                with self.subTest(key=key, text=ex):
                    self.assertIn(key, keys(ex, strong_only=True))

    def test_every_phrase_entry_has_a_strength_group_and_hint(self):
        for k, rx, st, g, h in T.PHRASES:
            self.assertIn(st, (T.STRONG, T.WEAK))
            self.assertIn(g, T.GROUPS)
            self.assertTrue(h and rx)

    def test_human_sentences_are_not_flagged_strong(self):
        for s in HUMAN:
            with self.subTest(text=s):
                self.assertEqual(keys(s, strong_only=True), set())


class LeftAlone(unittest.TestCase):
    def test_code_quotes_links_and_frontmatter_are_never_read(self):
        text = ("---\ntitle: Let's dive in\n---\n\nThe tool renames files by date.\n\n"
                "```\n# Let's dive in. Here's the thing.\n```\n\n"
                "She said \"let that sink in\" and walked out. See `delve()` and "
                "[the guide](https://example.com/lets-dive-in).\n\n> Here's the thing: quoted.\n")
        res = H.check(text, "docs")
        self.assertEqual(res["rewrite"], [])
        self.assertEqual(res["verdict"], "No tells found. Leave it as it is.")
        self.assertEqual(res["left_alone"].get("code"), 1)
        self.assertEqual(res["left_alone"].get("quotations"), 1)

    def test_rst_literal_blocks_and_headings(self):
        text = ("Examples\n========\n\nUse it like this::\n\n    def f():\n        return 1\n\n"
                "    def f():\n        return 1\n\nThe function returns one.\n")
        bl = H.blocks(text, "docs")
        types = [b["type"] for b in bl]
        self.assertEqual(types[0], "heading")
        self.assertIn("code", types)
        self.assertEqual(keys(text, "docs"), set())

    def test_readme_lead_in_lines_and_short_files_are_not_rhythm(self):
        # found on 2026-11-26 in READMEs written by GPT and by Claude
        text = ("# tool\n\nRename photos by date.\n\n## Usage\n\nPass a photo to `tool`:\n\n"
                "```sh\ntool a.jpg\n```\n\nRename several\n\n```sh\ntool *.jpg\n```\n\n"
                "Then check the result\n\n- a.jpg\n- b.jpg\n\nKeep a backup first.\n\n"
                "Dates come from the file.\n\nIt keeps the extension.\n\nIt skips videos.\n")
        res = H.check(text, "docs")
        self.assertEqual(res["whole_text"], [])

    def test_punchline_paragraphs_still_listed(self):
        text = ("We moved the whole team to a four-day week last spring after a long debate "
                "about deadlines and clients.\n\nIt worked.\n\nThe clients noticed nothing at all "
                "and the backlog shrank through the summer.\n\nThat mattered.\n\nNobody wants to go "
                "back now, including the two people who argued hardest against it.\n\nLesson learned.\n")
        res = H.check(text, "blog")
        self.assertTrue(any("one-line paragraphs" in f for f in res["whole_text"]))

    def test_mechanical_fixes_skip_code(self):
        text = "Hello​ world here.\n\n```\nkeep​\n```\n"
        out, changes = H.clean(text)
        self.assertEqual(out, "Hello world here.\n\n```\nkeep​\n```\n")
        self.assertTrue(any("zero-width" in c["what"] for c in changes))


class StrongAndWeak(unittest.TestCase):
    def test_a_weak_tell_alone_is_not_listed(self):
        res = H.check("The plan is robust and the team knows it well. We start Monday.", "blog")
        self.assertEqual(res["rewrite"], [])
        self.assertGreaterEqual(res["quiet_weak"], 1)

    def test_a_weak_tell_with_company_is_listed(self):
        res = H.check("The plan is robust. At its core, it is simple.", "blog")
        found = {h["key"]: h["strength"] for r in res["rewrite"] for h in r["hits"]}
        self.assertEqual(found.get("ai-word"), T.WEAK)
        self.assertEqual(found.get("saying"), T.STRONG)

    def test_message_needs_two_different_tells_or_a_chatbot_line(self):
        self.assertEqual(H.check("honestly? worst service ever. never again", "message")["rewrite"], [])
        self.assertEqual(H.check("ugh, the real question is why I paid", "message")["rewrite"], [])
        self.assertTrue(H.check("Certainly! I can come at 5.", "message")["rewrite"])
        self.assertTrue(H.check("The real question is cost. Let that sink in.", "message")["rewrite"])

    def test_dashes_are_weak_and_need_company(self):
        # Wikipedia lists heavy em dash use as a historical sign: alone it is not listed
        alone = "We shipped it \u2014 finally. The team \u2014 all four \u2014 cheered."
        self.assertNotIn("dash", keys(alone))
        company = "We shipped it \u2014 finally. At its core, the team \u2014 all four \u2014 cheered."
        found = {h["key"]: h["strength"] for r in H.check(company, "blog")["rewrite"] for h in r["hits"]}
        self.assertEqual(found.get("dash"), T.WEAK)

    def test_sales_wording_is_weak(self):
        self.assertEqual(keys("The hotel is nestled in the hills."), set())
        self.assertIn("sales", keys("The hotel is nestled in the hills. At its core, it is a farm."))

    def test_triads_need_density(self):
        one = "We sell bread, cakes, and coffee. The shop opens at seven."
        self.assertNotIn("triad", keys(one))
        many = ("We sell bread, cakes, and coffee. It is warm, bright and quiet. "
                "Staff are kind, quick and fair. Prices are low, fixed and clear.")
        self.assertIn("triad", keys(many, strong_only=True))

    def test_whole_text_notes(self):
        doc = ("# Big Launch Plan Today\n\nText here.\n\n## Next Steps For Everyone\n\n"
               "- **Speed:** It is fast.\n- **Price:** It is cheap.\n- \U0001F680 Rocket item\n"
               "- \U0001F4A1 Idea item\n")
        notes = " ".join(H.check(doc, "article")["whole_text"])
        self.assertIn("bold label", notes)
        self.assertIn("emoji", notes)
        self.assertIn("Title Case", notes)

    def test_clean_text_gets_leave_it_verdict(self):
        res = H.check("I moved the charger to the kitchen. Now I read before bed instead.", "blog")
        self.assertEqual(res["verdict"], "No tells found. Leave it as it is.")


class EveryTell(unittest.TestCase):
    """Each of the 40 kinds the Reel counts fires on at least one made-up example."""

    WEAK_WITH_COMPANY = {
        "same-opening": "We met. We talked. We left. At its core, it was simple.",
        "mirrored-pair": "The fix takes an hour. The routing takes a week. At its core, it is simple.",
        "hyphen": "The report is high-quality. At its core, it is simple.",
        "copula": "The barn serves as a office. At its core, it is simple.",
        "self-ref": "In this post, we'll look at barns. At its core, a barn is simple.",
        "stock": "When it comes to barns, I know little. At its core, a barn is simple.",
        "connector": "Moreover, the barn is old. At its core, a barn is simple.",
    }

    def test_weak_tells_fire_with_company(self):
        for key, text in self.WEAK_WITH_COMPANY.items():
            with self.subTest(key=key):
                self.assertIn(key, keys(text))

    def test_heading_echo(self):
        text = "# Pricing\n\nPricing.\n\nIt costs ten dollars a month, billed yearly.\n"
        self.assertIn("heading-echo", keys(text, "article", strong_only=True))

    def test_whole_text_checks(self):
        body = "The barn was built in 1904 by the Moller family and rebuilt after a fire in 1931."
        cases = {
            "stock section heading": f"# Barn\n\n{body}\n\n## Conclusion\n\n{body}\n",
            "top-level": f"# Barn\n\n{body}\n\n# Farm\n\n{body}\n",
            "bold": f"{body} **One** and **two** and **three** and **four** here.\n",
            "rule": f"# Barn\n\n{body}\n\n---\n\n## A\n\n{body}\n\n---\n\n## B\n\n{body}\n\n---\n\n## C\n\n{body}\n",
            "same length": " ".join(["The barn stood on a low hill near the road." for _ in range(6)]
                                     + ["The roof was red and the walls were grey." for _ in range(6)]
                                     + ["We sold the hay to farms in the next town." for _ in range(6)]),
        }
        for what, text in cases.items():
            with self.subTest(what=what):
                notes = " ".join(H.check(text, "article")["whole_text"]).lower()
                self.assertIn(what, notes)


class RawText(unittest.TestCase):
    def test_placeholders(self):
        res = H.check("Hi [Client name],\n\nWe deliver on [new date]. See the [guide](https://example.com), "
                      "note [1] and [sic].\n\nBest,\n[Your name]\n", "email")
        matches = [h["match"] for r in res["rewrite"] for h in r["hits"] if h["key"] == "placeholder"]
        self.assertEqual(matches, ["[Client name]", "[new date]", "[Your name]"])

    def test_chatbot_links_and_citation_markers(self):
        k = keys("Read it at https://example.com/a?utm_source=chatgpt.com today. "
                 "It opened in 1990. contentReference[oaicite:1]")
        self.assertTrue({"chatbot-link", "citation-artifact"} <= k)

    def test_raw_tells_skip_code(self):
        self.assertEqual(keys("Set it up:\n\n```\nURL=PASTE_URL_HERE\n```\n", "docs"), set())
        # inline code is someone discussing the tag (found 2026-11-26 in this skill's own README)
        self.assertEqual(keys("Look for `utm_source=chatgpt.com` and `[Client name]` in a draft.", "docs"), set())

    def test_stock_headings_and_two_titles(self):
        doc = "# Plan\n\nText here.\n\n# Awards and recognition\n\nMore text here.\n"
        notes = " ".join(H.check(doc, "article")["whole_text"])
        self.assertIn("stock section heading", notes)
        self.assertIn("top-level headings", notes)


class Kinds(unittest.TestCase):
    def test_detect_kind(self):
        self.assertEqual(H.check("Hi Sam,\n\nThe parts are late.\n\nBest,\nAlex\n")["kind"], "email")
        self.assertEqual(H.check("lol same")["kind"], "message")
        self.assertEqual(H.check("Subject: Late parts\n\nHi Sam,\n\nThe parts are late.\n\nBest,\nP\n")["kind"],
                         "email")
        self.assertEqual(H.check("# Title\n\nSome text.\n")["kind"], "article")
        # a blog post about software is not docs (found 2026-11-26)
        self.assertEqual(H.check("# Small teams\n\n## Why\n\nWe run the API with four people.\n")["kind"],
                         "article")
        self.assertEqual(H.check("# tool\n\n## Use\n\nRun `tool -n` first, then `tool`.\n")["kind"], "docs")

    def test_email_greeting_and_signoff_are_skipped(self):
        text = "Hi Sam,\n\nThe parts arrive Friday, so we deliver on the 14th.\n\nBest regards,\nAlex\n"
        bl = H.blocks(text, "email")
        self.assertEqual([b["type"] for b in bl], ["greeting", "para", "signoff"])


class Profiles(unittest.TestCase):
    SAMPLES = [
        "I don't plan on Sundays anymore — I do it Friday. It's easier. The real question is energy, "
        "and I've got more of it before the weekend. I can't explain why it works but it does, so I keep it.",
        "My phone ate my mornings — so I moved the charger. It's a dumb fix. The real question is habit, "
        "not willpower, and I'm sticking with it because it's worked for six weeks now without a slip.",
        "I can't cook — so I learned five dinners. That's it. The real question is repetition, and I don't "
        "mind it. I've made the same pasta forty times and it's still the thing I want on a Tuesday.",
    ]

    def test_their_habits_are_never_flagged(self):
        prof = H.build_profile(self.SAMPLES)
        self.assertGreater(prof["dashes_per_100"], 0)
        self.assertTrue(prof["used_tells"])
        draft = "The real question is time — and I don't have it. I'm fine with that."
        k = keys(draft, prof=prof)
        self.assertNotIn("saying", k)
        self.assertNotIn("dash", k)
        self.assertIn("saying", keys(draft))

    def test_long_forms_listed_for_someone_who_contracts(self):
        prof = H.build_profile(self.SAMPLES)
        res = H.check("I do not think it is ready yet, and we are not shipping it today.", "blog", prof)
        self.assertTrue(res["unlike_you"])
        self.assertIn("do not", res["unlike_you"][0]["reasons"][0])

    def test_profile_paths_and_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ, XDG_CONFIG_HOME=d)
            env.pop("HUMANIZE_PROFILE", None)
            sdir = Path(d) / "s"
            sdir.mkdir()
            for i, s in enumerate(self.SAMPLES):
                (sdir / f"{i}.txt").write_text(s)
            r = subprocess.run([sys.executable, str(SCRIPT), "learn", str(sdir)], env=env,
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue((Path(d) / "humanize" / "profile-default.json").exists())
            self.assertEqual(len(list((Path(d) / "humanize" / "samples" / "default").glob("*.txt"))), 3)
            r = subprocess.run([sys.executable, str(SCRIPT), "show", "--as", "email"], env=env,
                               capture_output=True, text=True)
            self.assertIn("Using profile 'default'", r.stdout)

    def test_env_profile_file(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "p.json"
            env = dict(os.environ, HUMANIZE_PROFILE=str(f))
            sdir = Path(d) / "s"
            sdir.mkdir()
            (sdir / "all.txt").write_text("\n===\n".join(self.SAMPLES))
            subprocess.run([sys.executable, str(SCRIPT), "learn", str(sdir)], env=env, check=True,
                           capture_output=True)
            self.assertEqual(json.loads(f.read_text())["samples"], 3)


class Compare(unittest.TestCase):
    BEFORE = ("The Statistical Institute of Catalonia opened in 1989. Its budget grew 40% by 2004, "
              "according to \"the annual report\", and it moved to Via Laietana. See https://example.org "
              "or write to info@example.org. Run `idx --all`.")

    def test_missing_and_new(self):
        after = "The Statistical Institute of Catalonia opened in 1989 and later moved to Barcelona."
        res = H.compare(self.BEFORE, after)
        missing = {v for vs in res["missing"].values() for v in vs}
        self.assertTrue({"40%", "2004", "the annual report", "Via Laietana", "https://example.org",
                         "info@example.org", "idx --all"} <= missing)
        self.assertIn("Barcelona", res["new"].get("name", []))
        self.assertNotIn("1989", missing)

    def test_spelled_out_numbers_count(self):
        res = H.compare("A team of twelve has sixty-six links, a third of them idle.", "A big team has many links.")
        self.assertEqual(set(res["missing"]["number"]), {"twelve", "sixty-six", "third"})

    def test_nothing_lost(self):
        res = H.compare(self.BEFORE, self.BEFORE.replace("opened", "was set up"))
        self.assertEqual(res["missing"], {})

    def test_strict_exit_code(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "a.md", Path(d) / "b.md"
            a.write_text(self.BEFORE)
            b.write_text("It opened in 1989.")
            r = subprocess.run([sys.executable, str(SCRIPT), "compare", str(a), str(b), "--strict"],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 2)
            self.assertIn("Missing from the rewrite", r.stdout)


class CommandLine(unittest.TestCase):
    def test_check_json_report_output_strict(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "d.md"
            src.write_text("Here's the thing​: it works. Let that sink in.\n")
            env = dict(os.environ, HUMANIZE_PROFILE=str(Path(d) / "none.json"))
            r = subprocess.run([sys.executable, str(SCRIPT), "check", str(src), "--json", "--strict",
                                "--report", str(Path(d) / "r.md"), "-o", str(Path(d) / "o.md")],
                               env=env, capture_output=True, text=True)
            self.assertEqual(r.returncode, 2)
            data = json.loads(r.stdout)
            self.assertTrue(data["rewrite"])
            report = (Path(d) / "r.md").read_text()
            self.assertIn("## Rewrite these", report)
            self.assertNotIn("detector", report)  # no closing disclaimer since 2026-11-26
            self.assertNotIn("​", (Path(d) / "o.md").read_text())

    def test_stdin(self):
        r = subprocess.run([sys.executable, str(SCRIPT), "check", "--no-profile"], input="Great question! Yes.",
                           capture_output=True, text=True)
        self.assertIn("a chatbot's wrapper", r.stdout)


class Hygiene(unittest.TestCase):
    def test_no_network_and_standard_library_only(self):
        for f in (SKILL / "scripts").glob("*.py"):
            src = f.read_text()
            for bad in ("import urllib", "import socket", "import requests", "http.client"):
                self.assertNotIn(bad, src, f"{f.name} uses {bad}")

    def test_shared_tells_matches_ig_voice_copy(self):
        other = SKILL.parent / "ig-voice" / "scripts" / "tells.py"
        if not other.exists():
            self.skipTest("ig-voice is not beside this skill")
        self.assertEqual((SKILL / "scripts" / "tells.py").read_text(), other.read_text(),
                         "tells.py differs from ig-voice's copy: change both")

    def test_description_fits_codex_limit(self):
        import re
        desc = re.search(r"^description: (.*)$", (SKILL / "SKILL.md").read_text(), re.M).group(1)
        self.assertLessEqual(len(desc), 1024)


if __name__ == "__main__":
    unittest.main()
