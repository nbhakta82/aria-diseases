# Fixed rules

These rules hold for everybody who changes ARIA disease pages: people, AI agents, and the project lead's own agent. They let many people work at the same time without the project drifting away from its sources.

**They are checked on every change. A change that breaks one waits until Nickhill overrides that rule for that change.**

One exception, decided by Nickhill on 29 December 2026: he may commit straight to `main` on GitHub, for his own edits. No check stops such a commit; the checks run afterwards and show what broke. AI agents never do this, although some work through his account. Force-pushing and deleting `main` stay blocked for everybody.

## The rules

### R1. The sources come first, in this order

Decided by the director of ARIA, 24 December 2026. When sources disagree, the first one that covers the point wins, and the page says "Under review" until an expert has answered.

| | For | Source |
|---|---|---|
| 1 | Drugs, doses, days, conditions, start of courses | The regimen tables of the published ARIA adapted management guideline (AMG), with their footnotes |
| 2 | Everything else clinical | The text of the same guideline |
| 3 | Plan codes, branches of the decision tree, treatment capacity scores, course codes | The team's workbook, checked by people |
| 4 | Look, words and behavior of controls | The live ARIA Guide |

If the guideline contradicts itself, nothing is chosen silently: it becomes a question for the experts.
The opinion of one person, drafts and wireframes are ideas, not sources.

### R2. Nothing without its source

Every number, dose, interval and recommendation names its source and page. What the guideline does not say is not filled in: the page says so, and it becomes a question. If a value changes, its source changes with it, or the change says why not.

### R3. Only the named experts approve content

Clinical content, the questions for experts, the programs that write them and the safeguards need the approval of Nickhill, or of a publisher he trusts (`.github/CODEOWNERS`; the trusted list is in `.github/team.json`). While there is a trusted publisher, `CODEOWNERS` names only them, so that GitHub does not ask Nickhill (his decision, 29 December 2026). `"reviewed": true` stands only beside a record of who reviewed it, in which role and when.
Everything else publishes once the checks pass.

### R4. The look is fixed

The look is that of the ARIA Guide: only the colors in `.github/aria-look.json`, only its text sizes and weights (`tests/design.test.js`). New pages reuse the parts that exist. A new kind of page or part is compared with ARIA's own style sheet by a reviewer who did not build it. Every difference on purpose stands in `docs/DIFFERENCES.md` with its reason and is put to the director.

### R5. Tests and checks are never weakened

No test is removed, loosened or switched off to make a change pass.

### R6. Identifiers are permanent

An `id` in the content is never renamed, reused or removed. Links and printed codes refer to it.

### R7. No patient data, no passwords

Nothing about a real person, in files, comments or screenshots, also not in a private repository. Spreadsheets and data files are refused, because they may hold such data.
One file is let through (decided by Nickhill, 29 December 2026): `sources/<CODE>/answer-key.csv`, the doses for made-up test children, with exactly the column headings that `pipeline/answer_key.py` writes. The check reads the headings, not the rows: nothing about a patient ever goes into it.

### R8. Two readers for everything clinical

- Every extraction from a guideline is read twice, by two people or agents who do not see each other's result.
- A script compares the two, field by field. Every difference is looked up on the page, and either repaired or explained in `sources/<CODE>/second-reading-settled.json`.
- The two readers are different AI models, one of them from another company, or a person. The lead chooses the models.
- A sample is enough only where the first reading was made by a script that stops at everything it does not understand. The sample covers every backbone, stratum, subtype and age group.
- **Before a version is shared, four different AI models, from at least two companies, check the finished build, each alone** (decided by the director, 24 December 2026): two check everything, content and pages; two check the look against ARIA and judge the differences in `docs/DIFFERENCES.md`. The director names the models each time, because better ones appear every few months. A finding of one is looked up at the source; a repair that changes content is checked again.
- A fault found this way becomes a test, so that it cannot come back.

### R9. The safeguards protect themselves

This page, the checks, the list of approvers and the list of who may override are themselves fixed.
At every save the instructions that the change could make wrong are read, and updated or said to be still right.

### R10. Say what changes for readers

A change of content says in words what a reader or patient would now be told differently, and for whom.

(The numbers match those of the ARIA survivorship tool, except R8, which is this project's own.)

## How to override a rule

Only Nickhill can. It is meant to be rare.

1. **Before the work starts**, his assistant says which rule the request would break and why, and asks once. A colleague's assistant says it needs Nickhill.
2. A yes is written as a **new comment on that pull request**, on a line of its own: `OVERRIDE R4: reason in a few words`, with the words of the yes. One line for each rule.
3. The check runs again by itself and records who overrode what, and why.

For a change of look (R4) by a colleague, Nickhill's **Approve** is enough: no line is needed.

An override counts for that pull request only, and only for the version that was there when it was written. If the files change afterwards, or the comment is edited, it must be written again.

**AI agents never write an override by themselves,** also not the lead's agent, although it may work through the lead's account. They show the rule, the reason and the consequence, and write the comment only after the lead has said yes to that override in their own words. The comment then quotes those words. Where the lead's agent has a GitHub account of its own, it does not write the comment at all: the lead does, in the browser.

To change a rule itself, change this page and `.github/rules.json` in a pull request of its own, with `OVERRIDE R9: ...`.

## What a computer checks, and what people check

| Rule | Checked by |
|---|---|
| R1, R2 | `tests/clinical.test.js`, `scripts/check-content.mjs`, `tests_tools/test_pipeline.py`, and people when they approve |
| R8 | `pipeline/second_reading.py`, run by `tests_tools/test_pipeline.py` |
| R3 to R7 | `tools/rules.py` with `.github/rules.json`, and `CODEOWNERS`. It sees file names and formats, not what a text or a picture says |
| R9, R10 | `tools/rules.py`, `tools/instructions.py`, and the rules for `main` on GitHub |

No check can tell whether a sentence is true, or whether a screenshot shows a patient. The checks stop accidents, not somebody who sets out to get round them: invite only people you trust.
