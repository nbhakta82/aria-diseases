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
| 17 | No standing line with source and review | Source, version and "not yet reviewed" at the end of each page | safety | Rules R2 and R3 | keep | keep |
| 18 | | "Under review" notes with a link to the question | test | The link is left out in ARIA. The notes would show there until the question is answered, on purpose | keep / ask | keep |
| 19 | | Previous and next course; "Related in the ARIA Guide"; the guideline's notes in a card of their own | disease | Up to 15 courses in a plan, and long footnotes that change treatment | ask | keep |
| 20 | The dose, with the reference dose in another column | Beside the dose: how it was calculated, the maximum, and that nothing is rounded to tablets or vials; starting dose and goal apart | safety | A reader can check it | keep | keep |
| 21 | No dashed borders in the trees | Dashed border: a second way to the same plan | disease | Favorable risk gets the plan without blinatumomab | keep | keep |
| 22 | Light blue when a course button is touched; pale rings for the keyboard; pale words for steps that are not available | Darker blue; 3 px line, white on the dark panel; darker grey | reading | Contrast under 3 or 4.5 to 1 | keep | keep |
| 23 | The running number of a cycle above each course button | Where the name on the button has the number of the cycle, no second number stands above it | safety | A course during radiotherapy comes first, so the running number would be one higher than the guideline's | | open |
| 24 | Cards for changes of dose, monitoring and administration are not there | Such cards for the regimen on the screen, where the guideline gives them in appendices | disease | The drug tables point there | | open |
| 25 | "Use band dosing", without the bands | The dose of the band is calculated and named; the tables of all bands stand under Chemotherapy Administration | safety | A small child gets a dose that is not the dose per square metre | | open |
| 26 | Plans by age without a check of the age | A limit that the typed age does not meet is asked about, and no dose is shown until it is confirmed; a patient too young for a plan gets none | safety | A plan limited by age must not give doses without a question | | open |
| 27 | "The use of an alternative regimen is a complete, permanent change ..." | "The guideline offers these instead of the principal chemotherapy ... do not combine cycles of different regimens" | disease | A guideline may not say ARIA's sentence | | open |
| 28 | "Cycle n" of the plan's whole number | A regimen without a stated end says "block n of a sequence that may be repeated" | safety | "4 of 4" would look like the end | | open |
| 29 | One radiotherapy card for the plan | An alternative regimen with other radiotherapy has a radiotherapy card of its own | safety | What it plans must not stand only beside its cycles | | open |
| 30 | On a phone and a tablet not compared | Each drug is a block with its dose, dosage, route and days | reading | Side by side they do not fit, and a dose without its route is dangerous | | open |
| 31 | An arrow between all cards | "OR" where the next card is for other patients than the one before | safety | An arrow would make two groups of patients look like two steps | | open |
| 32 | No card for a transplant seen | "Autologous Stem Cell Transplant", with the look of the radiotherapy card | disease | Where a guideline plans a transplant | | open |
| 33 | The first card has a few words | Where a guideline writes treatments as sentences, those sentences: on the card if short, else first in its details | safety | The steps below are our reading of them | | open |
| 34 | | More than two open points of a plan show their subjects, and each opens on a click; on paper all are written out | test | They would push the treatment off the screen | | open |
| 35 | Trees without survival cut-offs beside them; a window explains the groups | The cut-offs also stand in a line under each tree and table | safety | They are needed where the tree is read | | open |
| 36 | Short words in the boxes of a tree | A box grows for a long finding; a shortened label with a negation gives way to the guideline's words | safety | "No" lost from a label turns the finding round | | open |
| 37 | The calendar marks a day | Beside the drug also how many times a day | safety | One mark would read as once a day | | open |

Rows 23 to 30 came with the general abilities for a second disease, rows 31 to 37 with what a further trial disease taught. All wait for the director.

**Open point for the director: metric units only (ARIA also offers US units).** The calculator takes kilograms and centimetres only.

A plan, a course or a topic has an address of its own here, so it can be sent as a link and survives a reload. ARIA switches inside one page.

Numbers 2, 8, 15 and 16 are free. ARIA does the same as 2 and 8. For 15 the label beside the title is now ARIA's "Beta". For 16 the director chose ARIA's way: Table View and the definition of the strata open in a window.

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

## Only on the test site

Banner "Prototype for testing", team and question pages. The "Feedback" button sits where ARIA's does and opens a GitHub issue; on screens under 992 pixels wide it stands at the top of the footer, so that it covers no control. The footer names the partners instead of showing their logos. Account and Notifications lead to a page that says they are not part of the prototype.
