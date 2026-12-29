import json
import re

from helpers import ROOT, Scratch

import rules

SETTINGS = {"owners": ["lead"], "content": ["content/**"], "identifiers": ["content/**/*.json"], "tests": ["tests/**"],
            "fixed": [{"rule": "R9", "files": ["RULES.md", ".github/workflows/**"]}, {"rule": "R4", "files": ["styles/**"]}]}
HEART = "content/heart.json"
SINCE = "2026-12-23T09:00:00Z"


def rules_headings():
    """As the program that writes the test doses has them, so that the two cannot drift apart."""
    text = (ROOT / "pipeline/answer_key.py").read_text(encoding="utf-8")
    return ",".join(json.loads(re.search(r"^FIELDS = (\[.*\])$", text, re.M)[1]))


def comment(body, who="lead", at="2026-12-23T10:00:00Z", edited=None):
    return {"user": {"login": who}, "created_at": at, "updated_at": edited or at, "body": body, "html_url": "x"}


class Rules(Scratch):
    def broken(self, path, old, new):
        return [r for r, _ in rules.evaluate([path], lambda _: old, lambda _: new, SETTINGS)]

    def test_an_ordinary_change_is_free(self):
        self.assertEqual(self.broken("docs/page.md", "a", "b"), [])
        self.assertEqual(self.broken(HEART, '{"id": "heart", "text": "a"}', '{"id": "heart", "text": "b"}'), [])

    def test_fixed_files_and_fixed_parts(self):
        for path, rule in (("RULES.md", "R9"), (".github/workflows/guard.yml", "R9"), ("styles/main.css", "R4")):
            self.assertEqual(self.broken(path, "a", "b"), [rule], path)
        part = "{} <!-- fixed: R9 -->{}<!-- /fixed -->"
        self.assertEqual(self.broken("AGENTS.md", part.format("x", "never"), part.format("x", "maybe")), ["R9"])
        self.assertEqual(self.broken("AGENTS.md", part.format("x", "never"), part.format("y", "never")), [])

    def test_identifiers_and_reviews(self):
        self.assertEqual(self.broken(HEART, '{"id": "heart"}', '{"id": "cardiac"}'), ["R6"])
        self.assertEqual(self.broken(HEART, '{"id": "heart"}', None), ["R6"])
        self.assertEqual(self.broken(HEART, '{"id": "heart"}', '{"id": "heart", "reviewed": true}'), ["R3"])
        self.assertEqual(self.broken(HEART, None, '{"id": "heart", "reviewed": true}'), ["R3"])

    def test_tests_are_not_removed_or_switched_off(self):
        for path, old, fewer, off in (
                ("tests/a.test.js", "test('a', () => { expect(1) })", "test('a', () => {})", "test.skip('a', () => { expect(1) })"),
                ("tests/test_a.py", "def test_a():\n    assert 1", "def test_a():\n    pass", "@pytest.mark.skip()\ndef test_a():\n    assert 1")):
            self.assertIn("R5", self.broken(path, old, fewer), path)
            self.assertIn("R5", self.broken(path, old, off), path)
            self.assertIn("R5", self.broken(path, old, None), path)
            self.assertEqual(self.broken(path, old, old + "\n// more"), [], path)

    def test_files_that_may_hold_patients_are_stopped(self):
        for path in ("content/patients.xlsx", "data/export.csv", ".env"):
            self.assertEqual(self.broken(path, None, "x"), ["R7"], path)

    def test_only_the_made_up_test_doses_get_through(self):
        doses = rules_headings() + "\nChild of 3 years,3\n"
        self.assertEqual(self.broken("sources/WT/answer-key.csv", None, doses), [])
        for path, text in (("sources/WT/answer-key.csv", "name,mrn\n"),
                           ("sources/WT/answer-key.csv", doses.replace(",note", ",note,mrn")),
                           ("sources/WT/patients.csv", doses), ("answer-key.csv", doses),
                           ("sources/WT/more/answer-key.csv", doses), ("content/WT/answer-key.csv", doses)):
            self.assertEqual(self.broken(path, None, text), ["R7"], (path, text))

    def test_an_override_needs_the_lead_a_reason_and_the_present_version(self):
        given = lambda *c: sorted(rules.overrides(c, SETTINGS["owners"], SINCE))
        words = "OVERRIDE R4: the style guide allows this blue"
        self.assertEqual(given(comment(f"Yes.\n{words}\nOVERRIDE R9: with it")), ["R4"])
        self.assertEqual(given(comment(words, who="maria")), [])
        self.assertEqual(given(comment(words, at="2026-12-23T08:59:00Z")), [])
        self.assertEqual(given(comment(f"Please write {words}")), [])
        self.assertEqual(given(comment(f"> {words}")), [])

    def test_an_edited_comment_is_no_override(self):
        """Everybody with write access can edit the lead's comment, and it keeps the lead's name."""
        words = comment("OVERRIDE R4: the style guide allows this blue", edited="2026-12-23T10:05:00Z")
        self.assertEqual(rules.overrides([words], SETTINGS["owners"], SINCE), {})

    def test_the_leads_approval_of_this_version_covers_the_listed_rules_only(self):
        review = lambda state, sha="v2", who="lead": {"state": state, "commit_id": sha, "user": {"login": who}}
        given = lambda *r: sorted(rules.approvals(r, SETTINGS["owners"], "v2", ["R4"]))
        self.assertEqual(given(review("APPROVED"), review("COMMENTED")), ["R4"])
        self.assertEqual(given(review("APPROVED", sha="v1")), [])
        self.assertEqual(given(review("APPROVED", who="maria")), [])
        self.assertEqual(given(review("APPROVED"), review("CHANGES_REQUESTED")), [])

    def test_the_time_a_version_arrived_comes_from_github(self):
        class Fake:
            repo = "lead/project"

            def _api(self, path):
                return {"workflow_runs": [{"created_at": "2026-12-23T12:00:00Z"}, {"created_at": "2026-12-23T11:00:00Z"}]}
        self.assertEqual(rules.arrived(Fake(), "a" * 40), ["2026-12-23T11:00:00Z"])

    def test_every_rule_that_is_checked_has_a_title(self):
        titles = rules.names(ROOT)
        used = set(re.findall(r'"(R[0-9]+)"', (ROOT / "tools/rules.py").read_text(encoding="utf-8")))
        used |= {g["rule"] for g in json.loads((ROOT / rules.RULES).read_text(encoding="utf-8"))["fixed"]}
        self.assertEqual(used - set(titles), set())
