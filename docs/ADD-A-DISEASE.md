# The next disease

## Start here: what to ask for

For the assistant: when somebody says "build the ... AMG into the ARIA Guide", this is your first reply, in plain words. Ask for these, then wait. Ask for nothing else.

| | What | Why | Without it |
|---|---|---|---|
| 1 | **The published guideline as a PDF** (the final, approved one; real text, not a scan). Ask for a **clean copy: no tracked-change balloons, no comments** | It is what was approved, and gives the page numbers | Do not start |
| 2 | **Every Word file that PDF was made from** (.docx), above all the treatment tables. They are often a file of their own | A PDF loses table cells and changes letters | Do not start |
| 3 | **The lead's yes to show this guideline's content on a public website** (this repository and its test site are public) | Anything saved here can be read by anybody at once | Build nothing into the repository |

**A trusted publisher** (`trusted` in `.github/team.json`) does not need row 3 or any other yes from the lead to start a new disease and put it live. Tell them that whatever is saved is public at once, and go on. In steps 2 and 13 they take the lead's place. A fixed rule of [RULES.md](../RULES.md) still needs the lead.

Also ask, without waiting for the answer to start:

| What | Needed by |
|---|---|
| Who answers clinical questions (a content expert), who approves (the lead), which pharmacist signs the test doses | The questions (step 10) and sharing |
| Do plan or course IDs already exist for this disease (in ARIA or in a team list)? If yes, the list: an ID never changes | Step 3 |
| The filled ARIA data template for pre-evaluations, surgery and radiotherapy, if one exists. Without it, `guide_pages.py` writes those pages from chapters and sentences of the guideline that you choose | Step 5 |
| The team's list of known problems with this disease's pages or guideline, if there is one, without patient data | Step 8 |
| ARIA Guide signed in in Chrome, later | The comparison with ARIA (step 12) |

**Do not ask for** a combined spreadsheet, mock-ups, earlier drafts or notes. Do not make one up for them either.

**What the person needs on their computer:** a GitHub account that the lead has invited to this repository, git, the `gh` command signed in, Node.js and Python (versions in [TESTING.md](TESTING.md)). Check these yourself and install what is missing.

**Where the files go:** they stay where the person has them, outside the repository. Never copy a guideline file into it (rule R7).

Then look at the files before promising anything (this writes nothing):

```sh
pip3 install -r pipeline/requirements.txt
python3 pipeline/intake.py --pdf "Guideline.pdf" --word "Guideline.docx" "Treatment tables.docx"
```

Tell the person what it found, what it asks for, and what will need new work. It sees layout, not content: read the files too.

Then compare the date on the PDF's cover with the date in the file name. If they differ, or the PDF shows balloons or comments, say so and ask for the clean, final file.

## What is automatic, and what is not

Read [LESSONS.md](LESSONS.md) before you start: every fault made so far, and what stops it next time.

| Runs by itself for a new disease | You write or change it for each disease | Only people |
|---|---|---|
| Reading tables laid out like leukemia's (risk group or stratum in the first column, one cell for each phase) or one table for each kind of cycle, comparing Word with PDF, drawing the trees, the pages and calculator, the records that must exist, the dose, tree and coverage checks | `disease.json`, `plans.json`, `risk-plan.json`, `sources/<CODE>/`; the plan rules in `pipeline/plans.py` and `plan_list.py` (they know leukemia's strata); new drugs in `interpret.py` and `codes.py`; other table layouts in `amg_tables.py`; the questions; tests for the guideline's statements | Answering questions, approving, a pharmacist's signature, drug codes from the ARIA team |

**Do not promise a draft before `intake.py` and a look at the tables:** a new layout needs new code. `intake.py` says when the guideline has one table for each kind of cycle.

### A guideline with one table for each kind of cycle

Tables with Drug (or Medication), Route, Dose, Day and Notes, and with a Week column before Notes if `weekColumn` is set. `sources/<CODE>/layout.json` switches this way on: `build.py`, `plan_list.py`, `second_reading.py` and `answer_key.py` then use the scripts whose names begin with `cycle_`. A dose cell may say that children below a weight, an age or a body surface area get a dose from a table of the guideline (`reductions` and `bands` in `amg-tables.json`); the builder looks that table up by the drug and stops when the table has no row for it or its numbers differ from the regimen's. Days may come with weeks: the page shows plain day numbers counted from the first day of the course, as leukemia does ("1, 8, 15", a run of three or more as "1-5"); the weeks stay in the row as `weeks`. A made-up example of the settings is in `tests/made-up/`.

| Write for the disease | What it holds |
|---|---|
| `sources/<CODE>/layout.json` | `regimens`, `bands`: names of those chapters; `firstPage`; `assign`: which tables say who gets which plan, and their stratum; `guideHeadings`: the guideline's chapter hierarchy (style name to level) for `guide_pages.py`, when the levels that suit the regimen tables (`headings`) are not those of the chapters; `tableTitle`: what the line above a regimen table looks like; `titleFromHeading`: a regimen table without such a line is named by its heading; `weekColumn`: regimen tables have a Week column; `bandLine`: dose-band tables are named by the line above them (a pattern with the groups `drug` and `amount`); `approachLine` and `reductionsFrom`: tables of reduced doses (Medication | dose by weight or age) in the dose chapter are kept as `reductions`, each with its approach, searched in the PDF from that page; `regimenStrata`: the strata of a regimen, from its name; `spanned`: a merged cell stands in its first column and the columns it covers stay empty; for a draft PDF, `lineNumbers` (numbers of lines in the margin are left out) and `textFallback` (when the PDF's tables are not read as tables, the lines of the page stand in for the cells) |
| `sources/<CODE>/regimens.json` | `columns` of the tables of patients, `tree`, `radiotherapy`, `ageAt`, `drugs` (key, name, and what is special: `goesOn`, `divide`, `later`), and for each regimen the order of its cycles, names on the buttons, start, blood counts. `names`: the column of the tables of patients for `age`, `survival`, `plan`, `principal`, `alternate` and `radiotherapy`, one name or a list of names when the tables call a column differently (the first cell with text is used; a table without an Age column simply has no age limits); `planIds`: `{approach, phase}` abbreviations (the phase ones may be empty, as ARIA's IDs carry no letter for it: an ID reads `WIL-A-WAF-1`) (the approach abbreviation is also the code of the group, the backbone, under which the documents list the plan; a course that several approaches use is listed under "A, B"); `rowFields`: fields of a row of the tables of patients that go to the rows of the plan table as they are (for example `phase`, which a filter of `disease.json` reads); `rowNotes`: `{table, column, match, mark}`: a note that the tables print for a whole column ("Stage†") but that holds for the rows whose cell matches only; it is shown on the eligibility card in the guideline's own words; `sentenceCells`: columns whose cell, when no regimen is named, is the guideline's own sentence about the treatment (the card then shows that sentence, and `sentenceAdd`: the content expert's clarification, marked as such); `noRegimen`: a pattern for a cell that names no regimen ("No pre-nephrectomy chemotherapy; nephrectomy only"); in `regimens`: `usedOnlyIn` (the strata in which the tables of patients use a regimen, where its chapter names more; written down with the question to the content expert; the check of the plan list accepts exactly these), `alsoStrata` (a regimen given in strata that its own chapter does not name) and `notYetUsed` (a regimen of a stratum built in a later step, with the reason); a cell may name two regimens with "A or B"; `ageAs`: `{table number: {printed age: age as read}}`, for an age limit that the content expert reads another way than it is printed (a gap at an exact age); `onlyApproaches`: build only the plans of these approaches (backbones) and `laterRegimens`: patterns of the regimen chapters that a later step builds (a disease built approach by approach); `cycles` in a `regimens` entry (with `cycleWeeks`, 3 by default): `[{table, start}]`, the cycles in the order they are given, each the weeks of one table of the guideline from the week it starts; the builder cuts the rows of the table to the weeks of each cycle, counts them from its first week, and gives cycles that come out the same one course (so that COG, whose cycles differ one from another, shows every different cycle as a course of its own); `skipTables`: numbers of the tables of patients that a later step builds; `splitTables`: `{table number: {pre: {keep: [columns], regimen: column}, post: {drop: [columns], regimen: column}}}`, a table of patients whose row holds a regimen before and a regimen after the operation (COG, Tables 29 and 30) gives plans before it (rows that come out the same make one plan) and plans after it; `noRegimenNames`: `{name: statement}`, a name that the guideline mentions in a cell but gives no regimen for (COG UH-2): its statement goes on the first chemotherapy card and needs a search record in `absences.json`; `markNote` may be a list of marks; `cellFixes`: `[{table, column, find, replace, page, question, why}]`, a printed cell that the content expert has ruled an error of the guideline (a lost or extra sign); the page shows the corrected cell, the key of the plan (and so its ID) keeps the printed one, and the build stops when a fix matches nothing; `chain`: a pattern for the words that stand before the regimen in a cell ("Continue COG EE-4A", "Switch to COG DD-4A", "If SIR of lung metastases: switch to COG Regimen M"): the regimen is found without them and the card keeps the guideline's words; `stageField`: fields whose bare numeral ("II, III") gets the word stage; `markNote` may be a mark of more than one character ("**") anywhere in the cell, and the marks of a radiotherapy cell are left off the page; `confirmed.reducedDoseFrom`: `[{for: [approach, drug], steps: [{below, amount, unit, per}], source}]`, the dose of a drug that the guideline's table of reduced doses lacks, which the content expert took from a named source (the dose line says where it comes from); `tablesNotUsed`: `[{regimen, tables, why}]`, a table of a regimen's chapter that no plan uses by a decision of the content expert; `noAdditionalComments`: the dose rows carry no `additionalComment` (the drug instructions and the notes of the guideline's table; leukemia has them); `ignoreWeeks` in a `regimens` entry: the week lists of its tables are not used, because the cycles of the regimen give the timeline (the weeks then disagree with them, as in the SIOP HR-1 and HR-2 tables); `onlyPhase` in a `regimens` entry: the phase (`pre` or `post`) of the plans whose cell may carry this name, when two regimens carry one name in the tables ("SIOP AVD" before and after the operation); `wordsExcept`: `{stratum letter: [fields]}`, columns that are a recommendation of the table and not a condition of the patient (the radiotherapy of strata C and D), left out of the eligibility words; `cycleLabels`: the blue pill of a cycle says what the cycle holds ("DACT VCR VCR VCR", with MESNA and G-CSF where the tables have them) instead of a name; `rt` in a `regimens` entry (`{says, from, to?}`, the regimen's own note on when radiotherapy starts): a plan whose RT column indicates RT gets the line "Radiotherapy, when the plan indicates it: ... (cycle 3)" on its chemotherapy card; a regimen that is one long course is entered by its `cycles` as well (a cycle of three or four weeks is a course of its own, so that its pill opens its own doses); `cycleList` (with `cycleListSkip`, the drug keys left out, and `abbr` in each `drugs` entry): the chemotherapy card also lists the regimen in cycles of three or four weeks, one line each, a drug once for each week of the cycle in which it is given ("1 DACT VCR VCR VCR"), vincristine last, made from the day numbers of the course tables; `addedRows`: `[{table, page, row, why}]`, a row that the guideline gives in words and not in a table row (the transfer of bilateral disease in AHOPCA, page 28), added to its table with the page of the sentence; `noSurgeryCardWhen`: a pattern of the principal cell for which the plan has no surgery card (a plan that sends the patient away); `cellFills`: `[{table, column, set, when, page, why}]`, an empty cell that the guideline's own words fill (stage V for the row of bilateral disease; the key of the plan keeps the printed table); `tree.scopeByTable` in disease.json: the heading above the tree of each guideline table when a stratum has several (the group of patients and its table); `tableScope`: `{table number: words}`, what the guideline's table is for, from its title ("bilateral disease (stage V)"), added to the eligibility words of its plans; `tree.rootByTable` in disease.json: the same, on the diagnosis box of the tree of that table; `treeBlank`: values (lower case) that say "does not apply" ("any", "all", "n/a", "not applicable", "any volume"): such a field is left empty in the plan rows, so that the tree draws no box and the line goes straight on, as in ARIA's own trees; `treeSkip`: `[{stratum, approach, phase, table?, fields, why}]`, tree columns left empty because they have one value for all plans of a group (the tree needs a spine at the diagnosis box); `ageNotParsed`: numbers of tables whose Age cell is kept as plain words and gives no age limits (so that a gap at an exact age cannot arise); `onlyStrata`: build only these strata (a disease built in steps); `confirmed`: departures that the content expert has confirmed as correct as printed (`tableAbove`: the table of reduced doses lists another dose from 1 year than the regimen; `aboveBands`: another dose from BSA 0.6 m² than the regimen; `noReducedDose`: the table has no row for the drug), each with its question and page; the build accepts exactly these and stops at any other. Each sentence a regimen rests on is looked up in the Word file. **An alternative regimen that speaks of radiotherapy needs `radiotherapy`: its own words, or `as the plan`** |
| `sources/<CODE>/guide-plan.json` | Which chapters stand on which page; sentences behind the cards; `background` when the chapters for the background page are not found by their headings |
| `corrections/<CODE>.json` | Changes of spelling or lost signs, with page and reason |
| `pipeline/questions_<CODE>.py` and `src/host/review-form-<CODE>.json` | The questions, and the "Under review" notes that go with them |

Then: `cycle_tables.py`, `guide_pages.py`, the questions, `build.py <CODE> --assign-ids` (once), `node scripts/trees.mjs`, `node scripts/check-content.mjs --record-ids`. The builder stops at anything it cannot read.

### When the tables of patients give the treatment as sentences

Some tables have no column that names a regimen: a cell says in words which cycles, under which condition, with what after them. `"treatmentInWords": true` in `sources/<CODE>/layout.json` switches this way on: `words_build.py` builds the plans and `words_second_reading.py` compares the readings; drugs, doses and days are read by the same code as above. A made-up example is in `tests_tools/test_pipeline.py`.

| Also in | What it holds |
|---|---|
| `layout.json` | `headings`, `lists`: the guideline's own Word styles, if it does not use Word's headings; `patientHead`: the first heading of the tables of patients; `others`: further tables to keep, with the page from which to look; `bandTitles`: band tables without a title; for each table of patients its `stratum` and `backbone` |
| `treatments.json` | `treatments`: the sentences of the guideline, word for word, and the `steps` they mean; `steps`: each card, with its words, cycles, start and condition. **Steps under different conditions are steps of their own**, so that "Next" does not lead from one into another; a condition is written "Only if ..." |
| `regimens.json` | Names of the columns, `riskWords`, `shortMarkers` for the boxes of the tree, `ageSlips`, drugs, courses, `radiotherapyAlso` (columns that mean radiotherapy without naming it), `readerRegimens` (the names a second reader uses) and `radiotherapyIgnore` |
| `guide-plan.json` | `rowsWith` makes tabs from a list whose last column says Clinical, Lab and so on (ARIA's Recommended Tests; the marks `* † ‡ § ¶ #` and `||` and their footnotes are kept, and each tab ends with its guideline page); `headRows` names the heading line of a table whose first line spans its columns; `sayOnce` shows a text that spans all columns in the first only (check that no table of follow-up then reads as "first year only") |

The build stops at a sentence that is not in `treatments.json`, at an entry that no row uses, at a footnote mark without its note, and `plan_list.py --check` at a plan without the radiotherapy that the guideline gives it. The first card of every plan shows the guideline's own sentences.

**Order pages and plans carry the guideline's own reminders**: when to check the response, and when to start at once. Look for them in the text and footnotes, not only in the tables.

### Backed by the whole guideline, and the other checks

Every "the guideline gives no / does not say ..." that the pages show or make up needs a search of the whole guideline, appendices included. After the pages and questions are built:

```sh
python3 pipeline/absences.py <CODE> --pdf "Guideline.pdf" --word "Guideline.docx" "Treatment tables.docx"
```

It writes `sources/<CODE>/absences.json` with each statement, the words searched and every line found. Correct a statement that a line answers (an appendix often states what a table leaves out, such as the length of a cycle). Write in `why` why each other line does not answer it, then run `npm run check:content`. Run it again after any change of the pages or the guideline.

The same command checks: dose bands never fall as the body gets bigger (where the guideline's own table does, a point under review on the orders); every course belongs to a regimen its plan names; a course has one length in plan, order and calendar; the dose in words is the dose calculated; strict ages leave the boundary out; stated rounding is applied. The page tests check the calendar's times a day, cut-offs and labels of the trees, and no dose for a child too young for the course.

### Every kind of page, every age limit

A disease has these kinds of page: decision trees, table view, plan summaries, course orders, pre-evaluations, **background information (definition, age range, criteria for using)**, staging/risk, surgery, radiotherapy, supportive care. Each is built, or `sources/<CODE>/pages.json` says why not (for example `{ "notBuilt": { "supportiveCare": "..." } }`). `guide_pages.py` makes the background page from the guideline's own words.

Every age limit that a plan states is asked about when the age does not meet it, and no dose is shown before the age is typed. Write ages so that the pages can read them (`<16 years`, `36 months or older`); the content check stops at one it cannot. Where a guideline figure is not shown, say so on the page, with its number. A footnote mark written as two asterisks reads as raw markup on the screen: change it in `corrections/<CODE>.json`.

### Leukemia's way

These parts still assume leukemia:

- `amg_tables.py`, `plan_list.py`, `plans.py`: leukemia's table layout and strata.
- `answer_key.py` (leukemia's intrathecal and infant doses; it leaves out doses in units, without saying so) and `second_reading.py` (leukemia's course and drug names).
- `plans.json` (branches, survival groups, plan IDs): no script writes it from the guideline. Write it from the tables, or `export_plans.py` reads it from a team workbook laid out as leukemia's.
- `template.py`: pre-evaluations, surgery and radiotherapy come from the ARIA data template. `guide_pages.py` does without.
- The browser journeys `e2e/journey.mjs`, `pages.mjs` and `security.mjs`. `e2e/diseases.mjs` looks at every other disease: each kind of page at 7 widths, accessibility, paper. The home page and the list of question forms follow `content/` by themselves.
- The tree test expects a tree with at least two branches.

Change shared code so that leukemia's pages stay the same: `npm run clinical:effect` must show no difference.

## What the files are used for

We worked backwards from the finished ALL pages: each field was traced to where it must come from.

| What the pages show | Needed for it | For ALL |
|---|---|---|
| Drugs, doses, days, conditions, footnotes | The regimen tables in Word. **For ALL they are in a file of their own ("Section 12"); the main Word file has only the headings** | 89 table rows. Every number, decimal and range is the same in Word and PDF; 3 cells were settled by reading |
| List of treatment plans | The same tables (`plan_list.py`) | The same 160 plans as in the team's own list |
| Survival group, risk tables | The main Word file | 105 branches and 19 tables, compared with the PDF. The guideline gives no survival group for infants |
| Page numbers, and proof that Word and publication say the same | The PDF | |
| Surgery, radiotherapy, pre-evaluations | The main Word file | 146 of 177 sentences stand there word for word. **For ALL we used the team's template; `guide_pages.py` writes these pages from the guideline alone, and a reader must compare every one of them** |

Why both kinds: a PDF loses table cells and changes letters, and a Word file may not be what was published. The scripts compare them.

**What this does not claim.** ALL was not built from these files alone: plan IDs, branches and survival groups were read from the team's workbook, and then found to be the same in the guideline. For the next disease somebody (usually the AI agent) writes the settings: `disease.json`, `risk-plan.json`, the sections in `pipeline/plans.py`, and plan IDs. The experts are not asked for them.

### What does not come from the experts

| What | Where it comes from |
|---|---|
| Drug codes, list of hospital resources | ARIA's own files, the same for every disease. New drugs get a code from the ARIA team |
| Plan and course IDs | Course IDs are given by the pipeline, plan IDs by the agent in ARIA's pattern. If the team already uses IDs, send that list, because an ID never changes |
| Answers and approval | **People.** One who answers questions, one who approves, a pharmacist for the doses. No file replaces them: ALL had 31 questions |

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
| Other branches in the decision tree | `tree.columns` (with `byTable: true` one tree is drawn for each table of the guideline, where the tables of patients have columns of their own and do not fit one drawing) (a column with the same value for every plan of a stratum, such as the imaging of a resource stratum, is no branch: leave it out, or the tree has no spine at the diagnosis box; a long label gets `wide`) |
| One or more backbones or subtypes, each in its own strata | `subtypes` |
| A choice before the tree, such as age group | `filters` |
| Doses by age, infant rules | `ageDoses`, `infantRule` |
| The guideline orders a reduction of a dose given by dose band for children below an age (vincristine under 1 year: 50%) | `ageReductions`: a list of `{drugs, onlyWith: "bands", below (months), factor: [1, 2], short, text, guidelinePage}`, the guideline's own sentence |
| The guideline orders a reduction of doses for a condition the reader ticks (severe acute malnutrition: one-third less in strata A and B) | `malnutrition`: a list of `{strata, approaches?, drugs: "all" or keys, except, factor: [2, 3], label, define, text, recheck, recovery, resume, guidelinePage}`, every sentence the guideline's own; the calculator reduces only those drugs and says so beside the dose |
| A disease without subtypes | One entry in `subtypes` with the code `NA`: the field is then not shown |
| Long words in a box of the tree | `wide` in `tree.columns`: letters in a line |
| Where the pages say the plans come from | `guideline.plansIn`, `guideline.survivalIn` |
| Advice for one group before any plan | `cards.groups` |
| Links to the care book, library and care tools | `related` |

Code is needed for a new kind of regimen table (`pipeline/interpret.py` stops at a line it cannot read) and for a new kind of page.

## Steps

0. The intake above: the files, the lead's yes (where row 3 asks for it), `intake.py`.
1. Check out the new disease: `python3 tools/work.py start disease/<CODE> "Build the first draft" --new --agent "<your name>"` (a short code in capitals, as ARIA uses). Also check out what else you change: `pipeline` (scripts), `project` (tests), `questions` (the form), `site` (the home page). Each check-out makes a folder of its own: **make all edits in the disease's folder**, so that they stay together; the other check-outs only reserve their areas, and are released after the merge.
2. `amg_tables.py`: Word tables to `sources/<CODE>/amg-tables.json`, each cell compared with the PDF. Write the guideline's version and date in `disease.json`, and ask the lead (or the trusted publisher you work for) if it is the final one. **Before the first save, show them the list of files that will become public.**
3. `plan_list.py`: the plans, from the tables. Then `sources/<CODE>/plans.json` (see above). If the team has a list with IDs, `export_plans.py` reads it and `plan_list.py <CODE> --check` compares both.
4. `disease.json`, then `build.py`. The build stops at a drug without a code, a condition it does not know, or a course without any start. A start day that does not fit the course before it is left out and listed at the end: read that list.
5. `node scripts/trees.mjs` draws the decision trees (SVG, as ARIA's own). A test fails when they are out of date. Then `risk_tables.py` and `template.py` for the other pages. Every correction is in `corrections/` with its page and reason.
6. `compare.py` if the team has a checked list: both directions, every difference is looked up.
7. **A second, blind reading (rule R8).** Another person or agent gets only the guideline and a sample of plan codes. `second_reading.py` compares row by row. For the pages in words, a reader compares each page with the guideline. At least one reader is an AI model from another company, or a person: models of one company can share a blind spot. A helper that looks at pictures of pages works in small batches, a few screen-sized pictures at a time, and writes notes after each.
8. Statements that must stay true become tests, as in `tests/clinical.test.js`, in a file that reads `content/<CODE>/`. Go through the team's list of known problems of the disease, if there is one, one test for each (`tests/lessons.test.js`).
9. `answer_key.py`: doses for test children, for a pharmacist to sign. See [TESTING.md](TESTING.md#the-answer-key-waits-for-a-pharmacist), and below for saving the file.
10. Questions: see [QUESTIONS.md](QUESTIONS.md). A second reader checks every question against its page before anybody sees it. Then search the whole guideline for every "the guideline gives no ..." ([above](#backed-by-the-whole-guideline-and-the-other-checks)).
11. `npm run check`, then the browser tests of [TESTING.md](TESTING.md), and print every kind of page. One check still fails here: it asks for the record of step 12.
12. **The draft is now complete: compare it with ARIA, page by page**, as in [COMPARE-WITH-ARIA.md](COMPARE-WITH-ARIA.md). At least three diseases of the running ARIA Guide; what the disease needs stays, with its reason in [DIFFERENCES.md](DIFFERENCES.md); everything else is made as ARIA's. Write the record `docs/aria-comparison/<CODE>.md`.
13. The four final checks of rule R8: two AI models on everything, also on plans that nobody has sampled yet; two on the look and on [the differences from ARIA](DIFFERENCES.md) (their comparison is step 5 of [COMPARE-WITH-ARIA.md](COMPARE-WITH-ARIA.md)). Every edit made after them is checked again by somebody who did not make it. Then approval by the lead, or by the trusted publisher you work for.

**The checks only see that records exist, not that the reviews were done.** The pull request lists steps 7 to 13: who did each (which model or person), what came of it, and what was not done. Whoever approves does so with that list in front of them.

## Saving the test doses

`answer-key.csv` holds made-up children only. It is the one `.csv` file that rule R7 lets through: at `sources/<CODE>/answer-key.csv`, with the column headings that `answer_key.py` writes, `save` takes it as usual and nobody has to override anything. The check reads the headings, not the rows: never put anything about a real child into it. Every other spreadsheet or data file is still refused.

## When the guideline changes

1. Check out `disease/<CODE>`. Run `amg_tables.py` on the new Word file: the comparison of `sources/<CODE>/amg-tables.json` with the old one shows each changed cell.
2. Rebuild. `npm run clinical:effect` lists what every plan gets differently. **Read every line and ask: does the new guideline say this?** A difference nobody can explain from a page is an error.
3. Two readers read the changed tables again. The answer key loses the signatures of changed rows; a pharmacist signs them again.
4. Never rename a plan or course code. A treatment that is no longer recommended is marked, not removed.
5. Save with `--effect`, in one sentence that a clinician understands.

After release in ARIA, the team's regular website checks compare the live pages with the guideline. They need an answer key for the disease: `sources/<CODE>/answer-key.csv` and `sources/<CODE>/amg-tables.json` are the start of it.

## Every fault found is written down

Add it to [LESSONS.md](LESSONS.md) with what stops it next time: a check where one is possible. Do this before the change is sent for approval.
