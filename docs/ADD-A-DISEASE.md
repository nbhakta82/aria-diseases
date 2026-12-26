# The next disease

## What do the experts send?

**The final guideline: the published PDF, and every Word file that it was made from.** Nothing else.

We worked backwards from the finished ALL pages: each field was traced to where it must come from.

| What the pages show | Needed for it | For ALL |
|---|---|---|
| Drugs, doses, days, conditions, footnotes | The regimen tables in Word. **For ALL they are in a file of their own ("Section 12"); the main Word file has only the headings** | 89 table rows. Every number, decimal and range is the same in Word and PDF; 3 cells were settled by reading |
| List of treatment plans | The same tables (`plan_list.py`) | The same 160 plans as in the team's own list |
| Survival group, risk tables | The main Word file | 105 branches and 19 tables, compared with the PDF. The guideline gives no survival group for infants |
| Page numbers, and proof that Word and publication say the same | The PDF | |
| Surgery, radiotherapy, pre-evaluations | The main Word file | 146 of 177 sentences stand there word for word. **For ALL we used the team's template; writing these pages from the guideline alone has not been tried** |

Why both kinds: a PDF loses table cells and changes letters, and a Word file may not be what was published. The scripts compare them.

**What this does not claim.** ALL was not built from these files alone: plan IDs, branches and survival groups were read from the team's workbook, and then found to be the same in the guideline. For the next disease somebody (usually the AI agent) writes the settings: `disease.json`, `risk-plan.json`, the sections in `pipeline/plans.py`, and plan IDs. The experts are not asked for them.

### What does not come from the experts

| What | Where it comes from |
|---|---|
| Drug codes, list of hospital resources | ARIA's own files, the same for every disease. New drugs get a code from the ARIA team |
| Plan and course IDs | Course IDs are given by the pipeline, plan IDs by the agent in ARIA's pattern. If the team already uses IDs, send that list, because an ID never changes |
| Answers and approval | **People.** One who answers questions, one who approves, a pharmacist for the doses. No file replaces them: ALL had 30 questions |

### Files that are not needed

| File | For ALL | For the next disease |
|---|---|---|
| Combined Excel (plans, courses, drugs) | Used for IDs and as a check made by people. The rest is in the guideline | Do not make one. If one exists already, we compare with it |
| The same tables in another order (Appendix I, by risk group), pathology and methotrexate appendices in Word | Not used | Only if the pages need them |
| Data template for pre-evaluations, surgery, radiotherapy | Used, because it existed | Optional. The experts correct the draft on the page instead |
| Earlier Excel files, notes, mock-ups | Not used for content. The mock-ups helped with the design once | Do not send |

## Does the disease fit the standard layout?

Settings are in `content/<CODE>/disease.json`; the pages contain no name of a disease. These variations need no code:

| Variation | Setting |
|---|---|
| Other branches in the decision tree | `tree.columns` |
| One or more backbones or subtypes, each in its own strata | `subtypes` |
| A choice before the tree, such as age group | `filters` |
| Doses by age, infant rules | `ageDoses`, `infantRule` |
| Advice for one group before any plan | `cards.groups` |
| Links to the care book, library and care tools | `related` |

Code is needed for a new kind of regimen table (`pipeline/interpret.py` stops at a line it cannot read) and for a new kind of page.

## Steps

1. Check out `disease/<CODE>`.
2. `amg_tables.py`: Word tables to `sources/<CODE>/amg-tables.json`, each cell compared with the PDF.
3. `plan_list.py`: the plans, from the tables. If the team has a list with IDs, `export_plans.py` reads it and `plan_list.py ALL --check` compares both.
4. `disease.json`, then `build.py`. The build stops at a drug without a code, a condition it does not know, or a start day that does not follow the course before it.
5. `node scripts/trees.mjs` draws the decision trees (SVG, as ARIA's own). A test fails when they are out of date. Then `risk_tables.py` and `template.py` for the other pages. Every correction is in `corrections/` with its page and reason.
6. `compare.py` if the team has a checked list: both directions, every difference is looked up.
7. **A second, blind reading (rule R8).** Another person or agent gets only the guideline and a sample of plan codes. `second_reading.py` compares row by row. For the pages in words, a reader compares each page with the guideline. At least one reader is an AI model from another company, or a person: models of one company can share a blind spot.
8. Statements that must stay true become tests, as in `tests/clinical.test.js`. Go through the list of known problems of the disease in the team's issue log, one test for each (`tests/lessons.test.js`).
9. `answer_key.py`: doses for test children, for a pharmacist to sign. See [TESTING.md](TESTING.md#the-answer-key-waits-for-a-pharmacist).
10. Questions: see [QUESTIONS.md](QUESTIONS.md).
11. `npm run check`, then the browser tests of [TESTING.md](TESTING.md). One check still fails here: it asks for the record of step 12.
12. **The draft is now complete: compare it with ARIA, page by page**, as in [COMPARE-WITH-ARIA.md](COMPARE-WITH-ARIA.md). At least three diseases of the running ARIA Guide; what the disease needs stays, with its reason in [DIFFERENCES.md](DIFFERENCES.md); everything else is made as ARIA's. Write the record `docs/aria-comparison/<CODE>.md`.
13. The four final checks of rule R8: two AI models on everything, two on the look and on [the differences from ARIA](DIFFERENCES.md) (their comparison is step 5 of [COMPARE-WITH-ARIA.md](COMPARE-WITH-ARIA.md)). Then approval by the lead.

## When the guideline changes

1. Check out `disease/<CODE>`. Run `amg_tables.py` on the new Word file: the comparison of `sources/<CODE>/amg-tables.json` with the old one shows each changed cell.
2. Rebuild. `npm run clinical:effect` lists what every plan gets differently. **Read every line and ask: does the new guideline say this?** A difference nobody can explain from a page is an error.
3. Two readers read the changed tables again. The answer key loses the signatures of changed rows; a pharmacist signs them again.
4. Never rename a plan or course code. A treatment that is no longer recommended is marked, not removed.
5. Save with `--effect`, in one sentence that a clinician understands.

After release in ARIA, the team's regular website checks compare the live pages with the guideline. They need an answer key for the disease: `sources/<CODE>/answer-key.csv` and `sources/<CODE>/amg-tables.json` are the start of it.

## What went wrong with ALL, so that it does not again

- "Twice weekly (except Days 8 and 29)" was read as day 8.
- A typing slip, "CN3 only", took the condition off the drugs below it.
- A footnote took radiotherapy away from one group; the row above did not show it.
- A course shared by several plans starts on different days. The start belongs to the plan.
- A sentence above or below a table ("only for patients with...") was lost with the title.
- One row of the guideline had a line that no similar row has: a copy. **Compare the same line across all tables**, not only each table with the page.
- Calculated doses can carry a wrong unit or a wrong maximum. **Recalculate them with other code**, and check that a bigger child never gets less.

- "CNS 3 only: Omit days 15 and 22" was read as a condition for the line below it too: rescue folinate for CNS 3 only. A second reader had seen it, but **one explanation for a whole group of differences covered it up.** Explain a group only if every row in it was looked at.
- **An abbreviation was guessed.** KMT2A-g means germline, no rearrangement; the page said the opposite. Look up every abbreviation where the guideline defines it.
- The dose in the line was the goal, and the starting dose stood in the sentence below. The calculator showed the goal.
- Sentences under every table ("should NOT be held for low counts only") were on no page, because they carry no footnote mark.
- A comparison of Word and PDF that ignored the decimal point would have let 15 pass for 1.5. No such error was there; now every number is compared exactly.
- "Identical" was reported from a program that had stopped early. **Look at the end of the output, not only at the result file.**
- On paper, columns were cut off. **Print every kind of page.**

Every one was found by a second reader, a final reviewer or the comparison, none by the first reading.
