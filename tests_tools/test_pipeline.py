"""The pipeline from the guideline tables to ARIA's documents. Each case is a way of writing in the guideline that was once misread."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import build
import intake
from interpret import interpret  # noqa: E402


def rows(text):
    return [r for part in interpret(text) for r in part["rows"]]


class Reading(unittest.TestCase):
    def test_except_days_are_not_days_of_giving(self):
        row = rows("CNS 3 only:\nIT Cytarabine (lower dose) twice weekly (except Days 8 and 29 MTX) until CSF negative x 3")[0]
        self.assertNotIn("dayList", row)
        self.assertEqual(row["days"], "twice weekly (except Days 8 and 29) until CSF negative x 3")

    def test_omit_moves_into_the_drug_line(self):
        found = rows("IT MTX Days 1, 8, 15, 22\nCNS 3 only: Omit Days 15 and 22 [except do not omit if age <2 years]")
        self.assertEqual([(r["dayList"], r.get("omitIf")) for r in found], [([1, 8], None), ([15, 22], "CNS 3 [except do not omit if age <2 years]")])

    def test_also_give_adds_a_day_with_its_condition(self):
        found = rows("IT MTX Days 1,8,15\nCNS 3 only without available cRT or age <2 years: Also give on Day 22")
        self.assertEqual(found[1]["dayList"], [22])
        self.assertIn("CNS 3", " ".join(found[1]["when"]))

    def test_a_misspelled_condition_still_counts(self):
        found = rows("IT MTX Days 1, 31\n\nCN3 only AND if cRT is not available or age <2 years:\nPEG-asp@* 2500 IU/m2 [see dosing table for age <12 months] Days 2, 22")
        self.assertEqual(found[0]["when"], [])
        self.assertIn("CNS 3 only", found[1]["when"][0])

    def test_an_unknown_condition_above_a_drug_stops_the_run(self):
        with self.assertRaises(SystemExit):
            rows("Some new group only:\nVCR 1.5 mg/m2 (maximum dose 2 mg) Days 1, 8")

    def test_an_omission_without_its_days_stops_the_run(self):
        with self.assertRaises(SystemExit):
            rows("IT MTX Days 1, 8\nCNS 3 only: Omit Days 15 and 22")

    def test_reasons_for_a_change_of_plan_stay_together(self):
        found = rows("If any of the following is present:\nDay 8 PB shows PPR\nDay 15 BM with ≥25% lymphoblasts\ntransfer to HR treatment at end of induction")
        self.assertEqual(len(found), 1)
        self.assertRegex(found[0]["text"], "PPR; Day 15 .*lymphoblasts: transfer to HR")


class Documents(unittest.TestCase):
    """For every disease in content/, also one that is added later."""
    DISEASES = sorted(p.name for p in (ROOT / "content").iterdir() if p.is_dir())

    def test_second_reading_leaves_nothing_open(self):
        for code in self.DISEASES:
            with self.subTest(code=code):
                run = subprocess.run([sys.executable, "pipeline/second_reading.py", code], cwd=ROOT, capture_output=True, text=True)
                self.assertEqual(run.returncode, 0, run.stdout[-1500:] + run.stderr)

    def test_the_guideline_alone_gives_the_plan_list(self):
        """docs/ADD-A-DISEASE.md says that the experts need not make one."""
        for code in self.DISEASES:
            with self.subTest(code=code):
                run = subprocess.run([sys.executable, "pipeline/plan_list.py", code, "--check"], cwd=ROOT, capture_output=True, text=True)
                self.assertEqual(run.returncode, 0, run.stdout[-1500:] + run.stderr)

    def test_courses_without_an_id_of_the_team_get_one(self):
        used = []
        for label, infant in (("Induction", False), ("Induction", True), ("Re-intensification (II) – Part 1", False), ("Re-intensification (II) – Part 1", False), ("IM #1", False)):
            used.append(build.new_id(label, infant, used))
        self.assertEqual(used, ["CC-IND-001", "CC-IND-002-INF", "CC-RIIP1-001", "CC-RIIP1-002", "CC-IM1-001"])

    def test_the_documents_are_what_the_pipeline_writes(self):
        """Nobody edits the finished documents by hand."""
        for code in self.DISEASES:
            with self.subTest(code=code):
                folder = ROOT / "content" / code
                names = [f"{code}_{n}.json" for n in ("CHEMOTHERAPY_CYCLES", "TREATMENT_BUNDLE_CARDS", "TREATMENT_CARDS_DETAIL", "TREATMENT_STRATUM")]
                before = {n: (folder / n).read_text(encoding="utf-8") for n in names}
                ids = (ROOT / f"sources/{code}/course-ids.json").read_text(encoding="utf-8")
                try:
                    run = subprocess.run([sys.executable, "pipeline/build.py", code], cwd=ROOT, capture_output=True, text=True)
                    self.assertEqual(run.returncode, 0, run.stderr)
                    changed = [n for n in names if (folder / n).read_text(encoding="utf-8") != before[n]]
                finally:
                    for n, text in before.items():
                        (folder / n).write_text(text, encoding="utf-8")
                    (ROOT / f"sources/{code}/course-ids.json").write_text(ids, encoding="utf-8")
                self.assertEqual(changed, [])


class Intake(unittest.TestCase):
    """The first look at the files somebody hands over (pipeline/intake.py)."""
    PDF = {"pages": 100, "letters": 200000, "plain": ""}

    def test_a_guideline_file_cannot_be_saved_by_accident(self):
        for name in ("Guideline.pdf", "docs/Treatment tables.DOCX", "slides.pptx", "old.doc"):
            with self.subTest(name=name):
                self.assertEqual(subprocess.run(["git", "check-ignore", "-q", name], cwd=ROOT).returncode, 0)

    def test_a_reading_that_compares_nothing_does_not_pass(self):
        with tempfile.TemporaryDirectory() as folder:
            shutil.copytree(ROOT / "pipeline", Path(folder) / "pipeline")
            for part in ("content/ALL", "sources/ALL"):
                shutil.copytree(ROOT / part, Path(folder) / part)
            plan = json.loads((ROOT / "sources/ALL/second-reading.json").read_text(encoding="utf-8"))["plans"][0]["plan"]
            (Path(folder) / "sources/ALL/second-reading.json").write_text(json.dumps({"plans": [{"plan": plan, "courses": []}]}), encoding="utf-8")
            (Path(folder) / "sources/ALL/second-reading-settled.json").write_text('{"settled": [{"match": "courses", "why": "explained away"}]}', encoding="utf-8")
            run = subprocess.run([sys.executable, "pipeline/second_reading.py", "ALL"], cwd=folder, capture_output=True, text=True)
            self.assertEqual(run.returncode, 1, run.stdout[-500:] + run.stderr)
            self.assertIn("nothing was compared", run.stdout)

    def word(self, **facts):
        return {"name": "guideline.docx", "regimens": 0, "strata": 0, "doseTables": 0, "headings": [], "lines": [], "stops": [], "samples": 100, "inPdf": 95, "problem": "", **facts}

    def test_missing_files_are_asked_for(self):
        ask = intake.judge(None, [])[0]
        self.assertEqual(len(ask), 2)
        self.assertIn("treatment tables", intake.judge(self.PDF, [self.word()])[0][0])
        self.assertIn("scanned", intake.judge({**self.PDF, "letters": 100}, [self.word(doseTables=1)])[0][0])

    def test_a_draft_that_is_not_the_published_text_is_asked_about(self):
        ask = intake.judge(self.PDF, [self.word(doseTables=2, regimens=4, strata=4, inPdf=20)])[0]
        self.assertIn("earlier draft", ask[0])

    def test_new_layouts_and_new_drugs_are_named(self):
        work = " ".join(intake.judge(self.PDF, [self.word(doseTables=3, lines=["Vinblastine 6 mg/m2 Days 1, 15", "Max 2 mg/m2", "VCR 1.5 mg/m2 Day 1"])])[2])
        self.assertIn("CANNOT READ", work)
        self.assertIn("does not know: vinblastine.", work)


if __name__ == "__main__":
    unittest.main()
