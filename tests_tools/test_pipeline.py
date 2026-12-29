"""The pipeline from the guideline tables to ARIA's documents. Each case is a way of writing in the guideline that was once misread."""
import contextlib
import csv
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import absences
import build
import cycle_answer_key
import cycle_build
import cycle_second_reading
import guide_pages
import intake
import words_build
from interpret import interpret  # noqa: E402
from word_text import for_reading, text_of as word_text  # noqa: E402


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


class CycleTables(unittest.TestCase):
    """One table for each kind of cycle (pipeline/cycle_build.py): what it cannot read stops the build."""
    BANDS = [{"drug": "Drugamine", "amount": 75.0, "page": 9, "rows": [["0.25-0.29 m²", "12 mg"], ["0.3-0.59 m²", "42 mg"], ["≥0.6 m²", "75 mg/m²"]]}]
    DRUGS = {"Drugamine": {"key": "drugamine", "name": "Drugamine"}}

    def row(self, **cells):
        return {"drug": "Drugamine", "route": "IV over 6 hours", "dose": "3.5 mg/kg", "day": "1", "notes": "", **cells}

    def read(self, row, bands=()):
        return cycle_build.row_of(row, bands, self.DRUGS)

    def test_days(self):
        read = lambda text: cycle_build.days_of(text, {})
        self.assertEqual(read("2-4, 30"), ("2-4, 30", [2, 3, 4, 30]))
        self.assertEqual(read("5+"), ("From day 5 on", None))
        self.assertEqual(read("A*, B, C"), ("Days A, B, C", None))
        with self.assertRaises(SystemExit):
            read("1 or 2")

    def test_ages_of_the_tables_of_patients(self):
        self.assertEqual([cycle_build.age_of(t) for t in ("<36 mos", "≥10 years", "1 to <10 years", "3-5 years", "Any")],
                         [{"below": 36}, {"from": 120}, {"from": 12, "below": 120}, {"from": 36, "below": 72}, {}])
        with self.assertRaises(SystemExit):
            cycle_build.age_of("young")

    def test_limits_with_and_without_their_boundary(self):
        self.assertEqual([cycle_build.age_of(t) for t in ("≤3 months", "12 to ≤18 months", "12-18 months", ">18 months")],
                         [{"below": 4}, {"from": 12, "below": 19}, {"from": 12, "below": 19}, {"from": 19, "over": 18}])

    def test_twice_daily_doses_by_weight_and_rounding(self):
        two = self.read(self.row(dose="<0.6 BSA: Refer to the appendix for dose banding. ≥0.6 BSA: 75 mg/m²/dose twice daily"), self.BANDS)
        self.assertEqual((two["frequency"], two["dose"]["amount"], len(two["bands"])), ("twice daily", 75, 2))
        by = self.read(self.row(dose="Weight >12 kg: 10 mg/m²/day\nWeight ≤12 kg: 0.33 mg/kg/day"))
        self.assertEqual([(b["upTo"], b["dose"]["amount"], b["dose"]["per"]) for b in by["byWeight"]], [(12, 0.33, "kg"), (None, 10, "m2")])
        with self.assertRaises(SystemExit):
            self.read(self.row(dose="Weight >12 kg: 10 mg/m²/day\nWeight ≤10 kg: 0.33 mg/kg/day"))
        self.assertEqual(cycle_build.rounding_in("Round the dose to the nearest 10 mg to simplify intake."), {(10, "mg", "nearest")})
        self.assertEqual(cycle_build.rounding_in("Dose may be capped and/or rounded to vial size per institutional policy."), set())
        row = {"drug": "Drugamine", "dose": "80 mg/m²/dose twice daily", "notes": "Round the dose to the nearest 10 mg."}
        self.assertEqual(cycle_answer_key.right_dose(row, 40, 0.76, 17, [])[0], "60 mg")

    def test_a_dose_that_is_not_understood_stops_the_run(self):
        for dose in ("75 mg", "75 mg/m² twice", "75 IU/m²", "Age-based dosing: young: 1 mg"):
            with self.subTest(dose=dose), self.assertRaises(SystemExit):
                self.read(self.row(dose=dose))
        with self.assertRaises(SystemExit):
            self.read(self.row(drug="Unknownol"))

    def test_dose_bands_must_fit_their_table(self):
        words = "<0.6 BSA: Refer to the appendix for dose banding. ≥0.6 BSA: 75 mg/m²"
        self.assertEqual([b["dose"] for b in self.read(self.row(dose=words), self.BANDS)["bands"]], [12, 42])
        for change in ({"amount": 60.0}, {"rows": [["0.25-0.29 m²", "12 mg"], ["0.35-0.59 m²", "42 mg"], ["≥0.6 m²", "75 mg/m²"]]}, {"rows": [["0.25-0.59 m²", "12 mg"], ["≥0.6 m²", "70 mg/m²"]]}):
            with self.subTest(change=change), self.assertRaises(SystemExit):
                self.read(self.row(dose=words), [{**self.BANDS[0], **change}])

    def test_a_drug_that_goes_on_states_its_end(self):
        drugs = {"Rescuol": {"key": "rescuol", "name": "Rescuol", "goesOn": True}}
        row = self.row(drug="Rescuol", day="2", notes="Every 6 hours for 11 doses.")
        self.assertEqual(cycle_build.row_of(row, [], drugs)["days"], "From day 2 on")
        with self.assertRaises(SystemExit):
            cycle_build.row_of({**row, "notes": "Every 6 hours."}, [], drugs)

    def test_powers_and_references_are_told_apart(self):
        self.assertEqual(for_reading("7,000/mm3 and >6 x 106 CD34+ cells/kg.{Smith, 2001 #12} Next.⁵"), "7,000/mm³ and >6 × 10⁶ CD34+ cells/kg. Next.")
        self.assertEqual(for_reading("signs have gone, etc., then start"), "signs have gone, etc., then start")

    def test_tracked_changes_are_read_as_accepted(self):
        w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
        node = ElementTree.fromstring(f'<w:p xmlns:w="{w}"><w:r><w:t>Give </w:t></w:r><w:del w:id="1" w:author="a"><w:r><w:delText>10</w:delText></w:r></w:del><w:ins w:id="2" w:author="a"><w:r><w:t>15</w:t></w:r></w:ins><w:r><w:t> mg/m</w:t></w:r><w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr><w:t>2</w:t></w:r></w:p>')
        self.assertEqual(word_text(node, raise_numbers=True), "Give 15 mg/m²")


class TreatmentsInWords(unittest.TestCase):
    """Tables of patients that give the treatment as sentences (pipeline/words_build.py), on a made-up guideline: a sentence,
    a mark or a step that is not known stops the build."""
    def setUp(self):
        self.root = ROOT / "tests_tools" / ".scratch" / "in-words"
        shutil.rmtree(self.root, ignore_errors=True)
        self.addCleanup(shutil.rmtree, self.root, True)

    def write(self, change=lambda f: None):
        row = lambda age, marker, treatment: {"TCS": "G", "Risk": "LR", "Stage": "L1", "Age": age, "Marker": marker, "Treatment": treatment}
        files = {
            "content/ZW/disease.json": {"code": "ZW", "name": "Made-up tumor", "head": {"diseaseCode": "ZW"}, "guideline": {"name": "Made-up guideline", "version": "0"},
                                        "subtypes": [{"code": "AA", "name": "AA", "strata": ["A"]}], "cards": {"endOfTherapy": "Follow-up."}},
            "sources/ZW/amg-tables.json": {"regimens": [{"name": "Regimen W", "page": 5, "tables": [{"title": "Cycle 1 and 2", "page": 5, "before": ["Made-up cycles."], "notes": ["*Round the dose to the nearest 5 mg."], "rows": [
                                               {"drug": "Drugamine*", "route": "IV", "dose": "10 mg/m²", "day": "1", "notes": ""}]}]}], "bands": [],
                                           "assign": [{"table": 1, "stratum": "A", "backbone": "AA", "notes": [], "rowPages": [2, 2], "rows": [
                                               row(">18 months", "Not amplified, without any made-up sign", "Regimen W (2 cycles)."), row("Any", "Any", "Regimen W (2 cycles).")]}]},
            "sources/ZW/regimens.json": {"age": "Age", "ageUnit": "", "risk": "Risk", "stage": "Stage", "marker": "Marker", "treatment": "Treatment", "more": [], "skipLines": "^Refer",
                                         "shortMarkers": {"1.1": "Amplified?"}, "drugs": {"Drugamine": {"key": "drugamine", "name": "Drugamine"}},
                                         "regimens": [{"name": "Regimen W", "match": "Regimen W", "from": ["Made-up cycles."], "counts": "", "courses": [{"id": "CC-W-001", "name": "W", "phase": "Induction"}]}]},
            "sources/ZW/treatments.json": {"treatments": [{"words": ["Regimen W (2 cycles)."], "steps": ["w"]}],
                                           "steps": {"w": {"do": "chemo", "name": "Regimen W", "say": "Two cycles.", "start": "At once.", "cycles": [["CC-W-001", "Cycle 1"], ["CC-W-001", "Cycle 2"]]}}},
            "sources/ZW/review.json": {"points": []},
            "sources/ZW/card-texts.json": {"cards": {"eligibility": [{"type": "Paragraph", "text": "Made up."}], "followUpLR": [{"type": "Paragraph", "text": "Made up."}]}},
        }
        files["sources/ZW/amg-tables.json"]["assign"][0]["rows"][0]["Age"] = ">18"
        files["sources/ZW/regimens.json"]["ageUnit"] = "months"
        change(files)
        for name, data in files.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(json.dumps(data), encoding="utf-8")

    def build(self, change=lambda f: None):
        self.write(change)
        with contextlib.redirect_stdout(io.StringIO()):
            words_build.WordsBuilder("ZW", self.root).build(assign=True)
        body = lambda n: next(v for v in json.loads((self.root / f"content/ZW/ZW_{n}.json").read_text(encoding="utf-8")).values() if isinstance(v, list))[0]
        return body("TREATMENT_STRATUM")["diseaseSubCodes"][0]["stratumTable"], body("CHEMOTHERAPY_CYCLES")["diseaseSubCodes"][0]["chemoCycles"], body("TREATMENT_BUNDLE_CARDS")["planCourses"]

    def test_marks(self):
        self.assertEqual(words_build.marks_of("± surgery¶||, surveillance.#**"), ["¶", "||", "#", "**"])
        self.assertEqual(words_build.signature("Made-up × 4 cycles¶||"), words_build.signature("Made-up x 4 cycles"))

    def test_strict_ages_full_labels_rounding_and_what_is_not_known(self):
        branches, rows, courses = self.build()
        first = next(b for b in branches if b["age"].startswith(">18"))
        self.assertEqual(first["ageLimits"], {"from": 19, "over": 18, "at": "diagnosis"})
        self.assertEqual(first["marker"], "Not amplified, without any made-up sign")  # the short label lost the "not"
        self.assertEqual(rows[0]["round"], {"to": 5, "unit": "mg", "mode": "nearest"})
        self.assertIn("The guideline gives no length for this cycle.", courses[first["bundle"]][1]["criteria"])
        for name, change in (("another sentence", lambda f: f["sources/ZW/amg-tables.json"]["assign"][0]["rows"][1].update(Treatment="Regimen W (6 cycles).")),
                             ("a mark without its note", lambda f: f["sources/ZW/amg-tables.json"]["assign"][0]["rows"][1].update(Treatment="Regimen W (2 cycles).#")),
                             ("a treatment that no row has", lambda f: f["sources/ZW/treatments.json"]["treatments"].append({"words": ["Made-up"], "steps": ["w"]}))):
            self.setUp()
            with self.subTest(name), self.assertRaises(SystemExit):
                self.build(change)


class WholeGuidelineSearch(unittest.TestCase):
    """pipeline/absences.py: a statement of what the guideline does not say is searched in all of it, appendices too."""
    BLOCKS = [{"where": "page 3", "text": "Regimen Two is given after surgery.", "near": ""},
              {"where": "page 90", "text": "The evidence supports alternating blocks with 21-day intervals.", "near": "Appendix VIII / Regimen Two"},
              {"where": "page 91", "text": "Regimen Three is given every 28 days.", "near": "Appendix VIII"}]

    def test_a_length_that_an_appendix_states_is_found(self):
        found = absences.search(self.BLOCKS, ["Regimen Two"], [], ["length"])
        self.assertEqual([h["where"] for h in found], ["page 90"])
        self.assertEqual(absences.search(self.BLOCKS, [], ["after surgery"], [])[0]["where"], "page 3")

    def test_what_a_person_wrote_stays(self):
        statement = [{"says": "The guideline gives no length for this cycle.", "about": ["Regimen Two"], "topics": ["length"]}]
        first = absences.record_of(statement, {}, self.BLOCKS, {"version": "0"})
        entry = first["statements"][0]
        self.assertEqual((entry["hits"][0]["why"], entry["searched"]["topics"]), ("", ["length"]))
        entry["hits"][0]["why"], entry["terms"] = "Another regimen.", ["surgery"]
        again = absences.record_of(statement, first, self.BLOCKS, {"version": "0"})["statements"][0]
        self.assertEqual([(h["where"], h["why"]) for h in again["hits"]], [("page 3", ""), ("page 90", "Another regimen.")])

    def test_word_and_pdf_are_read_to_the_last_page(self):
        try:
            import docx
            import fitz
        except ImportError:
            self.skipTest("python-docx and PyMuPDF are not installed")
        folder = ROOT / "tests_tools" / ".scratch" / "search"
        folder.mkdir(parents=True, exist_ok=True)
        self.addCleanup(shutil.rmtree, folder, True)
        document = docx.Document()
        document.add_heading("Appendix. Regimen Two", 1)
        document.add_table(rows=1, cols=2).rows[0].cells[0].text = "Blocks with 21-day intervals"
        document.save(folder / "made-up.docx")
        pdf = fitz.open()
        for text in ("Made-up guideline.", "Appendix. Regimen Two is repeated every 21 days."):
            pdf.new_page().insert_text((72, 72), text)
        pdf.save(folder / "made-up.pdf")
        word = absences.read_word(folder / "made-up.docx", {})
        pages, count = absences.read_pdf(folder / "made-up.pdf")
        found = absences.search(word + pages, ["Regimen Two"], [], ["length"])
        self.assertEqual((count, sorted(h["where"] for h in found)), (2, ["made-up.docx, table 1", "page 2"]))


class MadeUpDisease(unittest.TestCase):
    """The made-up disease of tests/made-up: the builder, the second reading and the answer key know no disease."""
    MADE = ROOT / "tests" / "made-up"

    def setUp(self):
        self.root = ROOT / "tests_tools" / ".scratch" / "made-up"
        shutil.rmtree(self.root, ignore_errors=True)
        shutil.copytree(self.MADE, self.root)
        self.addCleanup(shutil.rmtree, self.root, True)

    def build(self, **change):
        path = self.root / "sources" / "ZZ" / "regimens.json"
        settings = json.loads(path.read_text(encoding="utf-8"))
        for r in settings["regimens"]:
            r.update(change.get(r["name"], {}))
        path.write_text(json.dumps(settings), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            cycle_build.Builder("ZZ", self.root).build()

    def cards(self, root):
        document = json.loads((root / "content" / "ZZ" / "ZZ_TREATMENT_BUNDLE_CARDS.json").read_text(encoding="utf-8"))
        return document["zz_treatment_bundle_cards_val"][0]["diseaseSubCodes"][0]["treatmentBundleCards"]

    def test_the_committed_documents_are_what_the_builder_writes(self):
        self.build()
        for made in sorted((self.MADE / "content" / "ZZ").glob("*.json")):
            self.assertEqual((self.root / "content" / "ZZ" / made.name).read_text(encoding="utf-8"), made.read_text(encoding="utf-8"), made.name)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cycle_build.check_plans("ZZ", self.root), 0)

    def test_an_alternative_regimen_that_speaks_of_radiotherapy_needs_its_card(self):
        with self.assertRaises(SystemExit):
            self.build(**{"Regimen Two": {"radiotherapy": ""}})
        self.build(**{"Regimen Two": {"radiotherapy": "as the plan"}})
        self.assertEqual([c.get("alsoFor") for c in self.cards(self.root) if c["cardType"] == "Radiotherapy"], [["Regimen Two"]] * 2)

    def test_answer_key_and_second_reading(self):
        self.build()
        with mock.patch.object(cycle_answer_key, "ROOT", self.root), contextlib.redirect_stdout(io.StringIO()):
            cycle_answer_key.write("ZZ", ["child", "age_years", "age_months", "height_cm", "weight_kg", "bsa_m2", "plan", "course_number", "course", "drug", "guideline_words", "guideline_page", "right_dose", "times_a_day", "signed_by", "signed_on", "note"])
        with (self.root / "sources" / "ZZ" / "answer-key.csv").open(encoding="utf-8") as f:
            self.assertTrue(any(r["drug"] == "Drugamine" and r["right_dose"].endswith(" mg") for r in csv.DictReader(f)))

        drug = lambda name, dose, unit, days, **more: {"drug": name, "route": "IV", "dose": dose, "unit": unit, "days": days, **more}
        plan = lambda name, tcs, principal, alternates, rt="": {"plan": name, "tcs": tcs, "principal": principal, "alternates": alternates, "radiotherapy": rt}
        reading = {"plans": [plan("ZZ-B-1", "G", "Regimen One", ["Regimen Two"], "10 Gy"), plan("ZZ-B-2", "G", "Regimen One", ["Regimen Two"], "10 Gy"), plan("ZZ-B-3", "A", "Regimen One", []), plan("ZZ-A-1", "", "Referral", [])],
                   "regimens": [{"name": "Regimen One", "cycles": [{"length_days": 21, "drugs": [drug("drugamine", 10, "mg/m²", [1, 8])]}]},
                                {"name": "Regimen Two", "cycles": [{"length_days": 21, "drugs": [drug("drugamine", 20, "mg/m²", [1]), drug("rescuol", 5, "mg/m²/dose", [2], schedule="every 6 hours")]},
                                                                   {"length_days": 42, "drugs": [drug("drugamine", 2, "mg/kg", [1])]}]}], "bands": []}
        path = self.root / "sources" / "ZZ" / "second-reading.json"
        for dose, result in ((10, 0), (15, 1)):
            reading["regimens"][0]["cycles"][0]["drugs"][0]["dose"] = dose
            path.write_text(json.dumps(reading), encoding="utf-8")
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                self.assertEqual(cycle_second_reading.compare("ZZ", self.root), result, said.getvalue())


class BackgroundPage(unittest.TestCase):
    """guide_pages.py makes the page "Background Information" from the guideline's own chapters."""
    def test_the_background_chapters_are_found_and_a_missing_page_stops_the_run(self):
        heading = lambda text, level: {"kind": "heading", "level": level, "text": text, "near": 2}
        guide = guide_pages.Guideline.__new__(guide_pages.Guideline)
        guide.first = 2
        guide.blocks = [heading("1. Introduction", 1), heading("Definition", 2), {"kind": "text", "text": "Made up.", "near": 2}, heading("Treatment", 1), heading("Criteria for using this guideline", 2), heading("Surgery", 2)]
        self.assertEqual(guide.background(), [{"at": 0}, {"at": 4}])
        pages = guide_pages.Pages.__new__(guide_pages.Pages)
        pages.guide, pages.not_built, pages.plan = guide, {}, {"preEvaluations": [{"type": "Recommended Tests", "use": []}]}
        self.assertEqual(pages.pre_evaluation_pages()[0], {"type": "Background Information", "use": [{"at": 0}, {"at": 4}]})
        guide.blocks = [heading("Treatment", 1)]
        with self.assertRaises(SystemExit):
            pages.pre_evaluation_pages()
        pages.not_built = {"background": "made-up reason"}
        self.assertEqual(len(pages.pre_evaluation_pages()), 1)


class Intake(unittest.TestCase):
    """The first look at the files somebody hands over (pipeline/intake.py)."""
    PDF = {"pages": 100, "letters": 200000, "plain": ""}

    def test_a_guideline_file_cannot_be_saved_by_accident(self):
        for name in ("Guideline.pdf", "docs/Treatment tables.DOCX", "slides.pptx", "old.doc"):
            with self.subTest(name=name):
                self.assertEqual(subprocess.run(["git", "check-ignore", "-q", name], cwd=ROOT).returncode, 0)

    def test_the_private_status_page_cannot_be_saved_by_accident(self):
        self.assertEqual(subprocess.run(["git", "check-ignore", "-q", "STATUS.md"], cwd=ROOT).returncode, 0)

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

    def test_one_table_for_each_cycle_is_recognized_and_tracked_changes_are_told(self):
        work = " ".join(intake.judge(self.PDF, [self.word(doseTables=3, cycleTables=3, changes=12)])[2])
        self.assertIn("cycle_tables.py", work)
        self.assertIn("12 tracked changes", work)
        self.assertNotIn("CANNOT READ", work)

    def test_new_layouts_and_new_drugs_are_named(self):
        work = " ".join(intake.judge(self.PDF, [self.word(doseTables=3, lines=["Vinblastine 6 mg/m2 Days 1, 15", "Max 2 mg/m2", "VCR 1.5 mg/m2 Day 1"])])[2])
        self.assertIn("CANNOT READ", work)
        self.assertIn("does not know: vinblastine.", work)


if __name__ == "__main__":
    unittest.main()
