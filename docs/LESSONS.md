# Lessons, and what makes each one happen next time

Read this before building a disease, and add to it whenever something goes wrong. A new line needs its "applied by": a check where one is possible, otherwise a step in [ADD-A-DISEASE.md](ADD-A-DISEASE.md), or a person. The lessons were learned building leukemia (ALL), except the last list, from building a second disease.

**Check** = runs by itself for every folder in `content/`. **Step** = the builder must do it. **Person** = only a human can.

## Before building

| Lesson | Applied by |
|---|---|
| Two kinds of file are needed: the published PDF (what was approved) and every Word file (where the table cells are). The treatment tables may be a Word file of their own | Step 0: `pipeline/intake.py` |
| A Word file can be an earlier draft than the PDF | Step 0: `pipeline/intake.py` compares the long paragraphs; step 2 compares every number in the tables |
| Nobody has to make a combined spreadsheet for us. If plan IDs already exist, ask for that list: an ID never changes | Step 0 |
| Mock-ups, drafts and notes are ideas, not sources | Rule R1 |
| Anything saved to this repository is public at once, also on a branch | Step 0: the lead says yes before the first save; step 2: the lead sees the list of files (a trusted publisher takes the lead's place in both). Check: PDF and Word files are ignored, spreadsheets refused |
| The newest file is not always the final one: drafts, failed downloads and later revisions all turned up | Step 2: record version and date, the lead (or the trusted publisher) confirms; a new file is compared with `amg-tables.json` |

## Reading the guideline

| Lesson | Applied by |
|---|---|
| "Twice weekly (except Days 8 and 29)" was read as day 8 | Check: `tests_tools/test_pipeline.py` |
| A typing slip, "CN3 only", took the condition off the drugs below it | Check: the build stops at a condition it does not know |
| "CNS 3 only: Omit days 15 and 22" was read as a condition for the next line too. A second reader had seen it, but one explanation for a whole group of differences covered it up | Step 7: explain a group only after every row in it was looked at |
| A footnote, or a sentence above or below a table, changes who gets a drug, also without a footnote mark | Step 7: readers compare each page with the guideline |
| Sentences under every table ("should NOT be held for low counts only") were on no page: they carry no footnote mark | Step 7 |
| A copied row had a line no similar row has. Compare the same line across all tables | Step 7 |
| An abbreviation was guessed and said the opposite of what it means | Step: look up every abbreviation where the guideline defines it |
| The dose in the line was the goal; the starting dose stood in the sentence below | Step 9: the answer key, then a pharmacist |
| A comparison that ignored the decimal point would have let 15 pass for 1.5 | Step 2: `pipeline/amg_tables.py` compares every number exactly |
| A calculated dose can have a wrong unit or maximum, and a bigger child must never get less | Check: `tests/answer-key.test.js` |
| One course is shared by plans that start it on different days | Step 4: `pipeline/build.py` lists every start day that does not fit, and leaves it out: read the list |
| The first reading found none of these faults itself | Rule R8: two blind readings. Check: `tests/every-disease.test.js` (the sample covers every group) |

## Building the pages

| Lesson | Applied by |
|---|---|
| Never type into the finished documents | Check: `tests_tools/test_pipeline.py` rebuilds the four treatment documents. The other pages: step 5, change the source or `corrections/` and run the script |
| A plan that is not to be used still showed its doses | Built into the pages; check: it names the plan to use instead |
| A limit added after an expert's answer left one group of children with no treatment | Step: after any change of a condition, ask who now meets none of them |
| Courses repeated by shared plans can give radiotherapy twice on paper | Step 7: read each plan's courses in order, as one treatment |
| A screen that moved lost its warning, source line and print view | Step 12: [COMPARE-WITH-ARIA.md](COMPARE-WITH-ARIA.md) |
| On paper, columns were cut off | Step 11: print every kind of page |
| A statement that is true today must still be true after the next change | Step 8. Check: a test file reads the disease's content (`tests/every-disease.test.js`); whether it says the right things is for the builder and the readers |

## Looking like ARIA

| Lesson | Applied by |
|---|---|
| The first draft passed the automatic checks and still differed from ARIA in many places | Step 12, and a check that fails without its record (`tests/instructions.test.js`) |
| Decision trees must be crisp drawings (SVG) with ARIA's boxes and line positions, not stacked web boxes | Check: `tests/engine.test.js` |
| Labels must be the words other ARIA diseases use. Changing one disease's label changes all, or none | Step 12, and ask the lead |
| What the disease needs stays, even where ARIA has nothing like it | [DIFFERENCES.md](DIFFERENCES.md) |
| No font or logo from outside without permission | Rule R4 |

## Questions to experts

| Lesson | Applied by |
|---|---|
| Some drafted questions said things the guideline does not say | Step 10: a second reader checks every question against its page |
| An answer that can be read two ways was not clear enough | [QUESTIONS.md](QUESTIONS.md): ask again, narrower |
| The expert needs one place to answer and see what is still open | The question form; answered ones are folded away. For a document to fill in, `pipeline/questions_page.py` (words still leukemia's) |
| An answer changes more than the plan it was asked about | Step: rebuild, read `npm run clinical:effect`, have the changes read a second time |
| Answers can arrive before the form is updated | Check which numbers are answered before asking again |

## Sharing and working together

| Lesson | Applied by |
|---|---|
| A broad final check by new readers still found real faults after all earlier checks | Rule R8: four final checks |
| "Identical" was reported by a program that had stopped early | Step: read the end of the output, not only the result file |
| A green check does not mean that anybody reviewed anything | Step 13: the pull request says who did each review. Check: a reading that compares nothing fails |
| A check that asked "does every review have its fields" passed for an empty list of reviews | Check: `tests/rules.test.js` requires at least one review |
| The signed-in ARIA is for looking only. Use another browser for tests, one reader on ARIA at a time, and write findings down page by page | [COMPARE-WITH-ARIA.md](COMPARE-WITH-ARIA.md) |
| Spreadsheet and data files are refused (they may hold patient data). Every disease needs the file of made-up test doses, so that one file is let through | Rule R7. [ADD-A-DISEASE.md](ADD-A-DISEASE.md#saving-the-test-doses) |
| Naming the lead in `CODEOWNERS` made GitHub ask him to approve every change of a trusted publisher | Only trusted publishers are named there. Check: `tests_tools/test_work.py` |
| An expert's own AI agent can open a change that waits for the automatic checks to be allowed | The lead, or the lead's assistant when asked, allows the run on GitHub |
| Nothing is sent to an expert in the lead's name without the lead seeing it | Person |
| Opening pictures or very long output can end an AI session | Helpers open pictures; read long files in parts |
| Large batches of pictures ended helpers with an error of the service (302) | Step 7: helpers that look at pictures work in small batches and write notes after each |
| The person may not program | Plain words, one clear question at a time, say what is not done |
| A test that starts or closes the person's own browser opens windows and "download in progress" questions on their screen (a rule of the survivorship tool) | AGENTS.md: tests use Playwright's own browsers |
| A list of what changes for patients that used today's calculator for both versions could not show a change of the calculator alone (found by review, 28 December 2026) | Check: `scripts/clinical-effect.mjs` runs the approved version's own calculator; `tests/effect.test.js` |
| A check that could not make its comparison passed once somebody had explained in words (found by review) | Check: it now fails (`tests/effect.test.js`) |

## Found building a second disease

| Lesson | Applied by |
|---|---|
| A PDF with tracked-change balloons and comments is not a clean final copy, and its cover date differed from the file name | Step 0: ask for a clean PDF; compare the cover date with the file name |
| A Word file can hold tracked changes that nobody accepted. The usual reader loses the inserted words without a sign | Step 0: `pipeline/intake.py` counts them; `pipeline/word_text.py` reads them as accepted. Check: `tests_tools/test_pipeline.py` |
| A guideline figure that is not shown looked as if nothing were there | Step 5: the page says that the figure is in the guideline, and which |
| A plan "over 16 years" gave a young child doses without a question: only one age limit was guarded | Check: `tests/every-page.test.js`, every limit a plan states; `scripts/check-content.mjs` stops at an age it cannot read |
| The planned radiotherapy of an alternative regimen was missing from its radiotherapy card | Check: `scripts/check-content.mjs`; `pipeline/cycle_build.py` stops without it |
| A calendar said "no last day" for a drug whose order states a number of doses | Check: `tests/every-page.test.js` |
| Raw `**` marks showed on screen | Check: `tests/every-page.test.js` opens every kind of page |
| A whole page (background information) was missing and nothing noticed | Check: `scripts/check-content.mjs`: every kind of page is built or has its reason in `sources/<CODE>/pages.json` |
| A guideline can have Word styles of its own: no chapter was found | Step 0: `headings` in `layout.json` |
| Treatment written as sentences with conditions: a list of regimens would have lost them | `pipeline/words_build.py` stops at a sentence without its steps; the plan shows the guideline's sentences |
| A table whose first line spans its columns lost the columns below it | `guide_pages.py` takes the widest line; Step 7: a reader compares every table |
| "Next" led past a decision | Steps with a decision between them are steps of their own. Check: a test of the disease |
| A confirmation could switch off the age limit of doses for young infants | `ageCap`: past it there is no dose, whatever is confirmed |
| A repair of one cycle left its neighbours as they were | Step 13: a rule of the regimen is tested on every cycle, not on the one reported |
| A page said "the guideline gives no cycle length"; an appendix stated it | Check: `scripts/check-content.mjs`: every such statement needs `pipeline/absences.py`, a search of the whole guideline |
| The calendar showed one mark a day for drugs given twice daily | Check: `tests/every-page.test.js` |
| "Over" a number of months could be confirmed at exactly that age | Check: `tests/every-page.test.js` and `scripts/check-content.mjs`; rows that overlap there say "Under review" |
| A later course of infant doses was calculated for a child too young to have had the earlier ones | Check: `tests/every-page.test.js` |
| A rounding rule stood beside a dose that was not rounded | Check: `scripts/check-content.mjs` |
| The survival cut-offs could not be seen with the tree, and a shortened label lost a "no" | Check: `tests/every-page.test.js` |
| Seen on an existing website: dose bands that fall as children grow, a course of another regimen, a cycle length that differs between screens, words and calculator that differ | Check: `scripts/check-content.mjs` |
| Order pages or plans need the guideline's own reminders: when to check the response, when to start at once | Step 7: readers look for them |
| ARIA comparison: somebody was using Chrome, and tries were refused one after another | Step 12: ask once for a quiet window and carry on meanwhile |
| ARIA opens the last disease for an address it does not know | Step 12: check the title of the page before reading it |
| ARIA's drawn trees show ≥ and ≤ as underlined > and <; a text copy loses the line | Step 12: read limits from a picture or the guideline |
