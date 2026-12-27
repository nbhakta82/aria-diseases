# Lessons, and what makes each one happen next time

Read this before building a disease, and add to it whenever something goes wrong. A new line needs its "applied by": a check where one is possible, otherwise a step in [ADD-A-DISEASE.md](ADD-A-DISEASE.md), or a person. All of these were learned building leukemia (ALL).

**Check** = runs by itself for every folder in `content/`. **Step** = the builder must do it. **Person** = only a human can.

## Before building

| Lesson | Applied by |
|---|---|
| Two kinds of file are needed: the published PDF (what was approved) and every Word file (where the table cells are). The treatment tables may be a Word file of their own | Step 0: `pipeline/intake.py` |
| A Word file can be an earlier draft than the PDF | Step 0: `pipeline/intake.py` compares the long paragraphs; step 2 compares every number in the tables |
| Nobody has to make a combined spreadsheet for us. If plan IDs already exist, ask for that list: an ID never changes | Step 0 |
| Mock-ups, drafts and notes are ideas, not sources | Rule R1 |
| Anything saved to this repository is public at once, also on a branch | Step 0: the lead says yes before the first save; step 2: the lead sees the list of files. Check: PDF and Word files are ignored, spreadsheets refused |
| The newest file is not always the final one: drafts, failed downloads and later revisions all turned up | Step 2: record version and date, the lead confirms; a new file is compared with `amg-tables.json` |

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
| The signed-in ARIA is for looking only. Use another browser for tests, one reader on ARIA at a time, and write findings down page by page | [COMPARE-WITH-ARIA.md](COMPARE-WITH-ARIA.md) |
| Spreadsheet and data files are refused (they may hold patient data), also the file of made-up test doses | Rule R7. [ADD-A-DISEASE.md](ADD-A-DISEASE.md#saving-the-test-doses) |
| An expert's own AI agent can open a change that waits for the automatic checks to be allowed | The lead, or the lead's assistant when asked, allows the run on GitHub |
| Nothing is sent to an expert in the lead's name without the lead seeing it | Person |
| Opening pictures or very long output can end an AI session | Helpers open pictures; read long files in parts |
| The person may not program | Plain words, one clear question at a time, say what is not done |
