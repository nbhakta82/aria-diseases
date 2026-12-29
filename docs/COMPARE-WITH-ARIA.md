# Compare a new disease with ARIA, page by page

**When:** the draft of a new disease is complete and the automatic checks pass (all but one: it asks for the record of this comparison, and fails until that is written), before anybody is asked to approve it. Also after adding a new kind of page or part.

**Why:** the first ALL draft passed its automatic checks and earlier reviews of the look, and still differed from ARIA in many visible places. Comparing page by page with the running ARIA Guide found them.

**What you do, if you do not program:** sign in to ARIA Guide in Chrome, leave the screen unlocked, and tell your assistant: "Compare the new disease with ARIA, page by page." At the end you are given the open points to decide.

## The rule for every difference

| The difference is | Then |
|---|---|
| Needed by this disease, safer, easier to read, or only on the test site | Keep it, with its reason, in [DIFFERENCES.md](DIFFERENCES.md) |
| Anything else | Make the page as ARIA's |
| Something that cannot be built here | List it under "In ARIA, not built here" |

**Never remove something a disease needs, to look more like ARIA.** When in doubt, keep it and ask the lead.

## Steps

1. **Reference.** The ARIA Guide in production, signed in, read-only: nothing is submitted or changed. Take at least three diseases that are open there, the ones closest in structure to the new one. If nobody can read it, compare with ARIA's public style sheet, and say so in the record and to the lead. Pictures of the signed-in ARIA never go into this repository or a pull request.
2. **Two surveys, written down.** One reader goes through ARIA and marks each pattern as the same in all diseases (house style) or as differing by disease. Another goes through the new pages. Neither copies ARIA's content or a user's name into the project.
3. **Compare page by page** (table below), at a computer's width and at a phone's width (390 pixels).
4. **Fix or keep**, by the rule above. Then run all checks again. When a part moves to a new screen or window, check that its warnings ("Under review"), source line and print view moved with it.
5. **Independent check.** The two reviewers of the look (rule R8 in [RULES.md](../RULES.md)) compare with ARIA themselves, without first reading the builder's notes. Fix what they find.
6. **Final check** of every edit made after the review, by a reviewer who did not make it.
7. **The lead decides** what is still open: a difference to keep, and an override if a fixed file changed.
8. **Write the record** `docs/aria-comparison/<CODE>.md`, with the same lines as [the one for ALL](aria-comparison/ALL.md). The checks fail without it. "Compared with:" names at least three diseases, separated by commas, or begins "public style sheet only". List what was not compared.

For AI agents: let helpers open the pictures, not the main conversation; in some tools opening a picture ends the session. Keep ARIA's screen unlocked while it is being read.

If Chrome is needed and somebody is using it, **ask once for a quiet window**, saying how long it takes, and carry on with other work meanwhile. Do not retry again and again.

**ARIA's drawn trees show ≥ and ≤ as underlined > and <.** A copy of the text loses the line, so "≥18 months" reads as ">18 months". Read the limits of a tree from a picture, or check them in the guideline.

## Pages to compare

| Page | Look at |
|---|---|
| Around every page | Header, disease menu, purple bar and which entry is underlined, title and label, five steps, breadcrumb, footer, Feedback |
| Treatment: choosing | Dark side panel, stratum and subtype, Plan ID field, heading and note, decision tree and legend |
| Windows | Stratum definition, column headings, survival groups, Table View: size, position, buttons, closing |
| Treatment summary | Step chips, cards, icons, arrows, course buttons, "View details" |
| Treatment order | Grey band, calculator, BMI and BSA box, headings, dose table, comments, printed page |
| Pre-evaluations, staging and risk | Side menu, tabs, cards |
| Surgery, radiotherapy | Accordion, no side panel, no steps |

## What the first ALL draft got wrong

Most of this is now part of the shared pages, so a new disease starts with it. Look again, above all at anything new.

- The dark side panel stopped short of the footer, and the page was narrower than ARIA's.
- Step chips, windows, the calculator and the BMI and BSA box were laid out differently.
- "View details" unfolded in the card; ARIA opens it as a step of its own.
- "Plan Overview" lost its underline on other steps; the legend of the tree used another word than ARIA.
- A box with nothing in it was drawn as an empty grey strip.
- On a phone, condition notes were squeezed into a narrow column, and a floating button lay over a control.
- A window stayed open after going to a plan and back; a mistyped address gave a blank page.
- A screen that was moved lost its "Under review" warning.

## A fault on a live ARIA page

**If a live ARIA page says something that could harm a child** (a drug, dose or condition that the guideline does not support, or a missing condition), tell the lead at once and privately, naming the page and the line. Do not leave it for the record. Do not report it in an issue or a pull request, which are public, and no picture of the signed-in ARIA goes there or into this repository (step 1).
