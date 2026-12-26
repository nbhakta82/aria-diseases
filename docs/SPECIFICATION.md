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
| `guidelineText` | The guideline's own words |

`planCourses` in the bundle document says, for each plan, its courses in order with their start (`criteria`), length (`phaseDays`), footnotes and notes (`reviews`). `reviewPoints` (in the cycles document) and `planReviews` hold those notes: without a `heading` it is an open point, shown as "Under review"; with one it stays. `retiredPlans` names plans that are not to be used, with the reason and the plan instead; their branches are in `retiredTable` of the stratum document. They open by ID, say so, and give no doses.

### Settings: `disease.json`

| Key | Holds |
|---|---|
| `code`, `slug`, `name`, `head`, `guideline`, `reviewed` | What it is, the source, whether experts approved it |
| `strata`, `strataDefinition`, `subtypes`, `filters`, `tree` | How a plan is chosen |
| `counts`, `cards` | Blood counts to start a course; cards before and after chemotherapy; advice for a group |
| `ageDoses`, `infantRule`, `infantAsparaginase` | Dose tables by age |
| `backboneNote`, `related` | A note beside the choice; links to other parts of ARIA |

## 6. Dose rules

1. Body surface area by Mosteller: square root of (cm × kg / 3600), rounded to two decimals before the dose is calculated, as ARIA does.
2. The plan decides: plans for infants use the infant dose, and blinatumomab and imatinib by surface area, as the guideline says. If age and plan do not fit, there is no dose but a reason. From the first birthday an infant plan gives doses only if the user confirms that the course began before it; pegaspargase then stays the same, and intrathecal doses follow the age.
3. Intrathecal doses go by age, from the guideline's table.
4. The maximum applies to one dose or to the day, as the row says; then the division.
5. If a measurement is outside its limits, or height, weight and age do not fit each other, there is a message and no dose at all. These are checks for typing errors, not clinical judgement.
6. The number shown is rounded for reading, not to vials or tablets.

## 7. Sizes

| | gzipped |
|---|---|
| Start | 5 kB, and 5 kB of CSS |
| First page of ALL | about 160 kB, of it 130 kB documents |

## 8. Reading it by program

`sources/<CODE>/amg-tables.json` holds the guideline's tables word for word, `content/<CODE>/` the documents, `schemas/` the format, `sources/<CODE>/review.json` the open points and the notes that stay, `sources/<CODE>/decisions.json` where an expert's answer departs from the guideline, `src/host/review-form.json` the questions. `ids.json` lists the plan and course IDs that may never disappear.
