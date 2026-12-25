# Where these pages differ from ARIA, and why

Rule R4: the look is ARIA's. Every difference stands here with its reason. Two reviewers of different companies checked each row against ARIA 6.3.0 on 24 December 2026; the director decided on 24 December 2026. A difference that is not in this list is a mistake.

**Kind:** *disease* = this disease needs it. *safety* = ARIA's way could mislead here. *reading* = contrast, keyboard or a small screen. *test* = only on the test site, not in ARIA.

## Differences

| # | ARIA 6.3.0 | Here | Kind | Why | Reviewers | Decision |
|---|---|---|---|---|---|---|
| 1 | A fixed drawing for each stratum and subtype | Tree drawn from the plan list, in ARIA's style | disease | ALL has 8 trees for children and 8 for infants; a drawing could differ from the list | keep / ask | keep |
| 3 | No choice of age group | "12 months or older" and "Under 12 months" | disease | Infants have plans and doses of their own | keep / ask | keep |
| 4 | Calculator asks height and weight, for some drugs also creatinine or bilirubin | Height, weight and age | disease | Intrathecal doses go by age, infant doses by weight and age | keep | keep |
| 5 | Conditions stand in the comments or behind an information sign | "Only if" and "Omit if" beside the drug | safety | ALL has hundreds of conditions (CNS 3, radiotherapy); one read too late means a wrong dose | keep | keep |
| 6 | One text for the start of a course | Start day and blood counts for this plan | safety | Plans share courses but start them on different days | keep | keep |
| 7 | Calendar only in print, with a note that always says "Cycle length is 28 days" | Calendar on the page, folded until it is wanted, with the length of the course; parts of a phase without a length of their own end with the last drug | safety | Courses last 28 to 84 days | keep / ask | keep |
| 9 | Alternative courses inside a plan | "Transfer" card that opens another plan, and links to the plan of the other backbone | disease | BFM high risk moves to COG where resources lack | keep / ask | keep |
| 10 | Staging page with a calculator | Risk tables of the guideline | disease | ARIA has no calculator for ALL yet | keep | keep |
| 11 | Some trees show the survival group "Unknown" | "Not assigned" for infants, with a note | disease | The guideline says its groups do not fit infants; "unknown" means something else there | keep | keep |
| 12 | | First sentence of infant plans in strata A and B: palliative treatment is recommended unless KMT2A-g is found | safety | Guideline pages 124 and 125; question 24 | keep, experts confirm the words | keep |
| 13 | Menu text in the dark panel is 60% white | `#dee2e6`; the open entry is also semibold | reading | Contrast 4.15 to 1; 4.5 is needed. The open entry can then be told apart without color | keep | keep |
| 14 | Link blue `#4871b7` | `#456db2`, a shade darker | reading | Contrast on grey 4.46 to 1 | keep / ask | keep |
| 15 | Green label `#71ab45` beside the title | `#4b7a2b` | reading | White text in ARIA: 2.8 to 1. The trees have ARIA's own colors | keep | keep |
| 17 | No standing line with source and review | Source, version and "not yet reviewed" at the end of each page | safety | Rules R2 and R3 | keep | keep |
| 18 | | "Under review" notes with a link to the question | test | The link is left out in ARIA. The notes would show there until the question is answered, on purpose | keep / ask | keep |
| 19 | | Previous and next course; "Related in the ARIA Guide"; the guideline's notes in a card of their own | disease | Up to 15 courses in a plan, and long footnotes that change treatment | ask | keep |
| 20 | The dose, with the reference dose in another column | Beside the dose: how it was calculated, the maximum, and that nothing is rounded to tablets or vials; starting dose and goal apart | safety | A reader can check it | keep | keep |
| 21 | No dashed borders in the trees | Dashed border: a second way to the same plan | disease | Favorable risk gets the plan without blinatumomab | keep | keep |
| 22 | Light blue when a course button is touched; pale rings for the keyboard; pale words for steps that are not available | Darker blue; 3 px line, white on the dark panel; darker grey | reading | Contrast under 3 or 4.5 to 1 | keep | keep |

A plan, a course or a topic has an address of its own here, so it can be sent as a link and survives a reload. ARIA switches inside one page.

Numbers 2, 8 and 16 are free. ARIA does the same as 2 and 8 (COG and SIOPEN for neuroblastoma; names on the course buttons). For 16 the director chose ARIA's way: Table View and the definition of the strata open in a window.

## In ARIA, not built here

Not a choice of look, but work for the ARIA team or for a next version.

| ARIA has | State |
|---|---|
| Kidney function (eGFR), and doses adjusted to creatinine or bilirubin | Not built. The page says that doses are not adjusted. The guideline's adjustments are in its section 13 |
| Information sign and linked drug name beside a drug, shortage link above the doses | ARIA's own drug data, matched by drug code, fills these once the content is in ARIA. The test site has no drug files |
| Status dot beside a drug | Only for drugs adjusted to creatinine or bilirubin, which is not built |
| Explanations behind headings (`TREATMENT_POPUPS`) | The document is there; the signs are not shown |
| Calendar sheet to fill in by hand (date planned, date given, initials) | Not built. Print shows the calendar and a line for the signature |
| Radiology sections that fold; selector with search | Radiology is shown open; the browser's own selector |
| St. Jude Sans | Comes with ARIA. The test site uses Open Sans |

## Only on the test site

Banner "Prototype for testing", team and question pages. The "Feedback" button sits where ARIA's does and opens a GitHub issue; on screens under 992 pixels wide it stands at the top of the footer, so that it covers no control. The footer names the partners instead of showing their logos. Account and Notifications lead to a page that says they are not part of the prototype.
