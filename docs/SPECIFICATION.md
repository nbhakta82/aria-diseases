# Technical specification

Version 0.1.1. The code is the authority; `tests/instructions.test.js` checks names and numbers on this page.

## 1. Runtime

| | |
|---|---|
| Language | JavaScript (ES modules), Vue 3 single-file components. No TypeScript |
| Supplied by ARIA | `vue` 3.5.47, `vue-router` 4.5.0, `bootstrap` 5.3.3 (CSS), Font Awesome 5 |
| Added | None |
| Build | Vite 7. `import.meta.glob` and dynamic `import()` |
| Browsers | Current Chrome, Edge, Firefox and Safari |
| Server, environment variables | None in the module |
| Pipeline | Python 3.9 or later, on a computer of the team only |

## 2. Public interface

From `src/disease/index.js`, or `dist-lib/disease-pages.js` after `npm run build:lib`. Import `dist-lib/disease-pages.css` as well.

| Export | Signature | Purpose |
|---|---|---|
| `createDiseasePages` | `(options?) => { routes, context, install(app) }` | A Vue plugin and its routes. Options: [INTEGRATION.md](INTEGRATION.md#way-b-the-module) |
| `load(code)` | option, may return a Promise | `{ ALL_TREATMENT_STRATUM: {...}, ... }`. Without plans in it the page says that it could not be loaded |
| `review(number, code)` | option | Address of a question for experts of that disease |
| `DISEASES` | list of settings | The diseases in `content/` |
| `PAGES` | symbol | Key of the injected `context` |

## 3. Routes

`:cancer` matches only the diseases in `content/`. All have `meta.requiresAuth`, `meta.title`, `meta.step` and `meta.host = 'disease'`: render them inside ARIA's disease page.

| Name | Path |
|---|---|
| `disease-treatment` | `/:cancer/treatment-plan/:id?/:course?` |
| `disease-pre-evaluations` | `/:cancer/pre-evaluations` |
| `disease-risk` | `/:cancer/staging-risk` |
| `disease-surgery` | `/:cancer/surgery-details` |
| `disease-radiotherapy` | `/:cancer/radiotherapy-details` |

`:id` is a plan ID. An unknown one shows a message, never another plan. `?details=<card code>` on a plan opens "View details" of that card on its own, with its own step.

## 4. State

Nothing is stored: no cookies, no browser storage. Measurements are never in the address.

## 5. Documents

ARIA's format. The names are in [INTEGRATION.md](INTEGRATION.md#the-documents). `npm run check:content` checks references, and `tests/schema.test.js` checks the rows of plans, cards and courses against `schemas/treatment-documents.schema.json`, which explains every field of a row. The other documents have no schema yet.

The fields that matter for safety:

| Field of a drug row | Meaning |
|---|---|
| `dose` | `{ amount, unit, per, each }`. `per`: `m2`, `kg` or null. `each`: the guideline writes "/dose" |
| `infantDose` | Dose under 12 months, or the name of a table |
| `max` | Highest dose, for one dose or, with `perDay`, for the day |
| `start` | Starting dose; `dose` is then the goal, reached only if tolerated. With `if` only for some patients |
| `divideAbove` | Above this daily dose, give it in two parts |
| `when`, `omitIf`, `omit` | Given only if; not given if; never given in this plan |
| `limit` | Only in some cycles |
| `dayList` | Days as numbers, for the calendar |
| `bands` | Fixed doses for a small body surface area; above the last band `dose` applies, below the first there is no dose |
| `ages` | Fixed doses by age in months, instead of `dose` |
| `divide` | `dose` is for the whole day, given in this many parts |
| `later` | `dose` has two amounts: the first is given, the second only later and under this condition |
| `goesOn` | Only the first day is fixed. A number of doses stated in the order stands on the calendar |
| `byWeight` | Instead of `dose`: one dose up to a weight, another above it |
| `round` | A rounding rule that the guideline states for the drug (`to`, `unit`, `mode`): the calculated dose is rounded so |
| `guidelineText` | The guideline's own words |

`planCourses` in the bundle document says, for each plan, its courses in order with their name on the button (`label`), start (`criteria`), length (`phaseDays`), footnotes and notes (`reviews`). A course can stand there several times, once for each cycle. `ageCap` (below so many months), `notFor` (not for these infants) and `mayBeSkipped` say more about one course of one plan.

A card with `regimen` belongs to that regimen. A treatment given in steps names each step in `regimen`; `forRegimens` on a card about changes of dose or giving the drugs lists every step it holds for; `instead` says that a card is for other patients than the card before it ("OR" stands between them). Regimens of one plan are choices: the page shows one at a time (`?regimen=<name>`), and "Next" never leads from one into another. A radiotherapy card with `regimen` stands instead of the plan's own when that regimen is chosen; `alsoFor` names alternative regimens for which the plan's card holds too. A card with `noCourse` says, with its page, that the guideline names no regimen.

Age limits are read from what a plan states (its rows of the tree, eligibility, titles and course names) and from `ageLimits` of a branch: months of age on the day of first surgery, or at the moment named in `at`. A limit that the typed age does not meet is asked about, and no dose is shown until it is confirmed. A plan with a limit shows no dose before an age is typed. A strict limit (">", "over", "<", "under") leaves its boundary out: at exactly a strict lower limit nothing can be confirmed (`ageLimits.over` keeps the guideline's "over"). Where the guideline's own rows overlap at the boundary, the order says "Under review" instead.

A later course needs a child old enough to have had the courses before it, even if the first began at birth. Counted are only courses that cannot be left out: the same regimen line, not another branch of patients, not a step under a condition, not a course that may be skipped; and by its number ("Cycle 8" needs seven before it). Younger than that gives no dose; where only the days can tell, it is asked.

Leukemia alone keeps what was approved for it: doses before an age is typed, its first birthday left to its infant rule, and no rule on earlier courses or boundaries. `open` on a course: the guideline does not say where its regimen ends. `reviewPoints` (in the cycles document) and `planReviews` hold those notes: without a `heading` it is an open point, shown as "Under review"; with one it stays. `retiredPlans` names plans that are not to be used, with the reason and the plan instead; their branches are in `retiredTable` of the stratum document. They open by ID, say so, and give no doses.

The calendar marks a day once, and says beside the drug how many times a day it is given. Under each tree stand the survival groups with their cut-offs. A shortened label of a tree (`words` of a column, or `marker` beside the full words in `histology`) that carries or drops a negation gives way to the guideline's own words.

### Settings: `disease.json`

| Key | Holds |
|---|---|
| `code`, `slug`, `name`, `head`, `guideline`, `reviewed` | What it is, the source, whether experts approved it |
| `strata`, `strataDefinition`, `subtypes`, `filters`, `tree` | How a plan is chosen |
| `guideline.plansIn`, `guideline.survivalIn` | Where the plans and survival groups stand in the guideline, for the source line |
| `counts`, `cards` | Blood counts to start a course; cards before and after chemotherapy; advice for a group |
| `ageDoses`, `infantRule`, `infantAsparaginase` | Dose tables by age |
| `notBuilt` in `sources/<CODE>/pages.json` | Kinds of page that are not built, each with its reason |
| `backboneNote`, `related` | A note beside the choice; links to other parts of ARIA |
| `ages` | `upTo`: the oldest age the guideline is for; `boundary`: an age at which rows overlap or leave a gap, with its words |

## 6. Dose rules

1. Body surface area by Mosteller: square root of (cm × kg / 3600), rounded to two decimals before the dose is calculated, as ARIA does.
2. The plan decides: plans for infants use the infant dose, and blinatumomab and imatinib by surface area, as the guideline says. If age and plan do not fit, there is no dose but a reason. From the first birthday an infant plan gives doses only if the user confirms that the course began before it; pegaspargase then stays the same, and intrathecal doses follow the age.
3. Intrathecal doses go by age, from the guideline's table.
4. The maximum applies to one dose or to the day, as the row says; then the division.
5. If a measurement is outside its limits, or height, weight and age are far from fitting each other (limits against typing errors only, wide for older children), there is a message and no dose at all. These are checks for typing errors, not clinical judgement.
6. Where the guideline states a rounding rule for a drug, each dose is rounded so, never above the maximum; where that would leave nothing, no dose is shown. "May be rounded to vial size" is no rule. Otherwise the number shown is rounded for reading, not to vials or tablets.

## 7. Sizes

| | gzipped |
|---|---|
| Start | 5 kB, and 5 kB of CSS |
| First page of ALL | about 160 kB, of it 130 kB documents |

## 8. Reading it by program

`sources/<CODE>/amg-tables.json` holds the guideline's tables word for word, `content/<CODE>/` the documents, `schemas/` the format, `sources/<CODE>/review.json` the open points and the notes that stay, `sources/<CODE>/decisions.json` where an expert's answer departs from the guideline, `src/host/review-form.json` the questions. `ids.json` lists the plan and course IDs that may never disappear.
