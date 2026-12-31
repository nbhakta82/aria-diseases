# Testing

| Command | What it checks | On GitHub |
|---|---|---|
| `npm run check:content` | The documents: every plan, course and code fits together, and ARIA can read them | Every change |
| `npm test` | Doses, clinical statements, look, rules, questions, and that these documents match the code | Every change |
| `npm run build`, `npm run build:lib` | The test site and the module for ARIA | Every change |
| `node e2e/journey.mjs` | The way a clinician goes, in a browser. Add `webkit` or `firefox` for another one | When something a page is made of changes |
| `npm run e2e:plans` | Opens **every** plan and course and compares each drug, dose, day and condition on the page with the documents | When something a page is made of changes |
| `npm run e2e:security` | Network, storage, security policy, hostile links, accessibility (WCAG 2.2 AA), 7 screen widths | When something a page is made of changes |
| `node e2e/diseases.mjs` | Every disease after leukemia: each kind of page at 7 widths, each part of an accordion, accessibility, paper | By hand, before approval |
| `npm run clinical:effect` | What a change means for each plan, compared with the approved version, each version worked out with its own calculator. A difference must be explained in words | Every change |
| `python3 -m unittest discover -s tests_tools` | The pipeline, the second reading, and the tools for working together | Every change |

`npm run clinical:effect` works out doses for two children (8 years, 26 kg; 16 years, 78 kg) and, in courses for infants, two infants (7 months, 7.5 kg; 2 months, 5 kg). It does **not** cover ages and sizes between and beyond these: a maximum, rounding or age step that none of them reaches does not show. Nor does it compare the calculation written under a dose, or apply the age questions of the page: a dose is listed also where the page would ask or refuse first. If the approved version's calculator cannot be run, or a disease cannot be compared at all, the check on GitHub fails, whatever words were given: repair `scripts/clinical-effect.mjs`, or the cause it names, in the same change.

Node.js 22.22 or later. The pipeline needs Python 3.9 or later and `pip3 install -r pipeline/requirements.txt`; the checks on GitHub do not. The browser tests need `npm run build` first, and once per computer `npx playwright install chromium webkit firefox`.

## What the tests protect

| File | Subject |
|---|---|
| `tests/clinical.test.js` | Statements of the guideline: who gets radiotherapy, conditions beside drugs, start days, infants |
| `tests/lessons.test.js` | Mistakes that are easy to make when leukemia is put on a website |
| `tests/answer-key.test.js` | Doses for test children, against `sources/ALL/answer-key.csv` |
| `tests/schema.test.js` | Every field of the documents is in the published format |
| `tests/engine.test.js` | Dose, day and tree functions |
| `tests/every-page.test.js` | For every disease: every kind of page, every age limit (none confirmed at a strict limit, none for a child too young for a later course), stated numbers of doses, times a day on the calendar, cut-offs and labels of the trees, radiotherapy of alternative regimens, no raw marks on screen |
| `tests/general.test.js` | Abilities that leukemia does not use (dose bands, alternative regimens, age limits), on the made-up disease in `tests/made-up/`, and planted faults |
| `tests/age-reduction.test.js` | Vincristine by dose band for children under 1 year (50%, page 135) and the SIOP rule of strata C and D (vincristine and dactinomycin one-third less, doxorubicin not): every expected dose worked by hand; the age is needed; which doses make the course page ask for the age (`dependsOnAge`) |
| `tests/malnutrition.test.js` | The switch for severe acute malnutrition (Wilms, strata A and B): two-thirds of every chemotherapy dose, not of G-CSF or mesna, only when ticked; a dose that cannot be reduced gives no number |
| `tests/small-children.test.js` | The table of reduced doses for children below a weight or an age (Wilms, Appendix II): every expected dose worked by hand, the drug the table omits, the drug it does not list, and a dose that the content expert took from a named source (carboplatin, SIOP protocol page 67) |
| `tests/guards.test.js` | The checks of `scripts/guards.mjs` and of the pages, each against a planted fault: bands, courses, lengths, dose words, ages, earlier courses, rounding, times a day, trees, "the guideline gives no ..." |
| `tests/module.test.js` | The module inside another application; the questions for experts |
| `tests/design.test.js`, `tests/rules.test.js` | ARIA's text sizes, weights and colors; no network, no storage, no raw HTML |
| `tests/instructions.test.js` | Numbers, commands, files and links in these documents |
| `tests/effect.test.js` | The list of what changes for patients: it shows a change of the calculator alone, and says when the approved calculator could not be run; the check then fails |

**Add a test whenever a wrong plan is found.**

**What the tests cannot see.** Planted faults showed it: a condition that gets lost, or a wrong start day, is found by the second reading (50 plans), by the comparison with what the pipeline writes, and by the table of what changes for patients. A misreading that was there from the start is found only by people and by readers who compare with the guideline. That table and the owner's approval are therefore required for every change of content.

## The answer key waits for a pharmacist

`sources/ALL/answer-key.csv` holds doses for 8 invented children, worked out from the guideline's words by other code than the one behind the pages. The computer agrees with itself; that does not make the answers right.

1. Open the guideline at the page given and compare the words and the dose.
2. Right: write your name in `signed_by` and the date (2027-01-31) in `signed_on`. Wrong: say why in `note`, and do not sign.
3. Unclear: write the question in `note`.

The person who signs must not be the one who wrote the row. Signatures stay when the file is written again, as long as the row does not change. In Excel import the columns as text: it turns `1-3` into a date.

## Readings so far

| Who | What | Result |
|---|---|---|
| Program | All tables, each cell of the Word file against the PDF | Every cell found |
| Program | The team's workbook, both directions | Differences are questions or explained |
| Second readers, blind: two AI models of different companies | 50 plans: drug, dose, times a day, days, who gets it, start day | Every difference repaired or explained |
| Final reader, an AI model that had not seen the work | 22 more plans | Found the double dose of imatinib and the lost "instead of" for triple intrathecal therapy; both repaired and now tests |
| Second reader | Risk, surgery, radiotherapy and pre-evaluation pages | 26 differences, repaired |
| Two final reviewers, models of different companies, each alone | Each 48 plans that no second reader had seen, all pages, calculator, print, questions, tests, documents | Both found that rescue folinate stood under a condition in 6 courses, that KMT2A-g was explained the wrong way round, and that infants with T-cell ALL are offered a non-high risk plan (now question 29). Also: the goal dose of mercaptopurine shown without the starting dose, columns cut off on paper, no warning for 75 kg instead of 7.5 kg. All repaired and now tests |
| Two reviewers of the look | Every kind of page against ARIA 6.3.0 at three screen widths | A calendar that marked an omitted drug as given and ended too early; tabs, steps, headings. Repaired. What differs on purpose is in [DIFFERENCES.md](DIFFERENCES.md) |

**Experts have given partial input; there is no full sign-off.** A content expert answered 29 of the 31 questions of the form, and those answers are applied. No clinician or pharmacist has reviewed the content as a whole, and no pharmacist has signed any of the 362 doses of the answer key. That is the first gate before any clinical use.

## Acceptance test in ARIA

In ARIA's staging environment, in Chrome, Edge, Firefox and Safari, on one Android phone and one iPhone:

| # | Do | Expect |
|---|---|---|
| 1 | Turn the feature flag off | ARIA is as before |
| 2 | Turn it on, sign out, open a plan's address | Sign-in, then that plan |
| 3 | Choose the disease in the menu as users of two hospitals with different resources | Each sees the tree of its own stratum |
| 4 | Enter the ID `ALL-E-COG-I1` | The plan opens (ARIA 6.3.0 cannot find stratum E) |
| 5 | `ALL-A-COG-B1`, first course, 175 cm, 78 kg, 16 years | Vincristine 2 mg, the maximum |
| 6 | `ALL-C-COG-I2`, first course, 68 cm, 8 kg, 7 months | Vincristine 0.4 mg (0.05 mg/kg); pegaspargase 780 IU (80% of 2,500 IU/m²) |
| 7 | Weight 4570 kg | A message, no dose |
| 8 | Open the next course, then another plan | The measurements stay for the course and are gone for the plan |
| 9 | `ALL-D-COG-T5`, all courses, 6 years, CNS 1 | No cranial radiotherapy |
| 10 | Keyboard only, then a screen reader | Everything can be reached; tree and calendar are read in order |
| 11 | Publish a new version while a page is open, then click on | The page goes on |
| 12 | Open other diseases and tools of ARIA | They look and work as before |
