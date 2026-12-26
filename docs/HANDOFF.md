# Engineering handoff: disease pages for the ARIA Guide

Start here if you review this code or put it into ARIA.

| | |
|---|---|
| **What it is** | A front-end module (Vue 3, plain JavaScript) that shows a disease section from ARIA-format JSON documents, and the pipeline that writes those documents from a guideline. First disease: acute lymphoblastic leukemia (ALL) |
| **State** | Working prototype, version 0.1.1. **Not approved for clinical use**; see [Release gates](#6-release-gates) |
| **Fits** | ARIA Guide 6.3.0: Vue 3.5.47, Vue Router 4.5.0, Pinia 3.0.4, Bootstrap 5.3.3, Font Awesome 5 |
| **Back end** | None needed. No database, no new service, no secrets |
| **Data stored** | None. Height, weight and age stay in the memory of the page |
| **New packages** | None at run time. `ajv` for the format test |
| **Download size** | 5 kB gzipped at start and 5 kB of CSS. About 160 kB more when ALL is opened, most of it documents |
| **Try it** | https://nbhakta82.github.io/aria-diseases/ |

**Read this first.** The connection points were worked out from ARIA's public production bundle in December 2026, not from its source code. Confirm each name before you rely on it: [section 7](#7-please-confirm).

## Documents

| Document | Use it for |
|---|---|
| This page | Scope, work packages, gates, known limits |
| [INTEGRATION.md](INTEGRATION.md) | The code to add, and every place that touches ARIA. Two ways: documents alone, or with the module |
| [SPECIFICATION.md](SPECIFICATION.md) | Interface, routes, data formats, dose rules, sizes |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Figures, how the code is divided, design decisions and why |
| [DIFFERENCES.md](DIFFERENCES.md) | Where the pages differ from ARIA's look or behavior, and why |
| [SECURITY.md](../SECURITY.md) | Data, threats and controls, checklist |
| [ACCESSIBILITY.md](ACCESSIBILITY.md) | Standard, results, what ARIA must supply |
| [TESTING.md](TESTING.md) | What is tested, how to run it, acceptance test |
| [ADD-A-DISEASE.md](ADD-A-DISEASE.md) | The next disease, or a new version of the guideline |
| [RULES.md](../RULES.md), [VERSION-CONTROL.md](VERSION-CONTROL.md) | What may not change without an override; branches, releases, going back |
| [CHANGELOG.md](../CHANGELOG.md), [THIRD-PARTY-NOTICES.md](../THIRD-PARTY-NOTICES.md) | Changes in each version; licenses |

## 1. See it run

Needs Node.js 22.22 or later.

```sh
git clone https://github.com/nbhakta82/aria-diseases.git
cd aria-diseases
npm ci
npm run dev          # the test site, on http://localhost:5173
npm run check        # documents, tests, site build, module build
```

## 2. What is in it

| Page | Route name | What the user does |
|---|---|---|
| Pre-evaluations | `disease-pre-evaluations` | Reads the work-up, with tables |
| Staging/Risk | `disease-risk` | Finds the risk group in the guideline's tables |
| Surgery, Radiotherapy | `disease-surgery`, `disease-radiotherapy` | Reads the guideline's advice |
| Treatment | `disease-treatment` | Chooses age group, stratum and backbone, then a plan in the decision tree or the table. Sees each course with days, calendar, conditions and calculated doses |

For ALL: 160 plans, 355 courses. Six of the plans are marked "not to be used" and are not in the tree (question 29).

## 3. How it works

```mermaid
flowchart LR
  W["Final guideline<br/>(Word and PDF)"] --> P["pipeline/<br/>reads tables, compares every number"]
  P --> D["content/ALL<br/>documents in ARIA's format"]
  D --> S["ARIA's document store"]
  D --> M["src/disease<br/>the module"]
  S --> M
  M --> U["Clinician"]
```

1. The **pipeline** reads the regimen tables and writes ARIA's documents, with fields added for what ARIA cannot express yet: conditions, doses for infants, days as numbers. It stops at a dose, condition or drug it cannot read.
2. The **module** draws the pages from the documents. It holds no name of a disease and no dose.
3. The calculator uses the dose in the document and the measurements typed by the user.

The pages say "Not yet reviewed" until `reviewed` in `disease.json` is true.

## 4. What to take and what to leave

| Path | Take? | Why |
|---|---|---|
| `src/disease/` | **Yes** | The module. It imports nothing from the test site |
| `content/` | **Yes** | The documents |
| `schemas/`, `scripts/check-content.mjs` | **Yes** | Find broken documents. Run them in ARIA's CI |
| `content/ALL/trees/`, `scripts/trees.mjs` | **Yes** | The decision trees as SVG files, drawn like ARIA's own, and the script that draws them again |
| `tests/clinical.test.js`, `tests/lessons.test.js`, `tests/engine.test.js`, `tests/schema.test.js` (needs `ajv`), `tests/answer-key.test.js`, `sources/ALL/answer-key.csv` | **Yes** | Protect the doses |
| `pipeline/`, `sources/` | Only if ARIA's team will update content | Writes the documents |
| `e2e/` | Adapt | Browser tests. They start in the test site |
| `src/host/`, `public/`, `index.html` | No | Imitates ARIA for the test site |
| `tools/`, `tests_tools/`, `.github/`, `AGENTS.md` | No | Lets several people and AI agents edit this repository safely |

## 5. Work packages

In order. Code and details: [INTEGRATION.md](INTEGRATION.md).

| # | Work | Done when | Needs |
|---|---|---|---|
| 1 | Copy the module and the documents, register the routes behind a feature flag | `/acute-lymphoblastic-leukemia/treatment-plan` opens in dev after sign-in; other diseases still open on ARIA's pages; ARIA's tests pass | |
| 2 | Put the documents into ARIA's store and pass `load` | The pages come from the store, and one missing document does not stop the site | 1 |
| 3 | Connect menu, header and the hospital's stratum | Choosing ALL in the menu opens it with the right tree | 1 |
| 4 | Connect the links to care tools, drug pages, library, survivorship | Each opens the right page, or is left out | 1 |
| 5 | Accessibility that belongs to ARIA's frame | The [list](ACCESSIBILITY.md#what-aria-must-supply) is done | 1 |
| 6 | Security and privacy | The [checklist](../SECURITY.md#checklist-before-production) is complete | 1 |
| 7 | Leave out `review` | No page links to the questions | Clinical sign-off |
| 8 | Acceptance test | [TESTING.md](TESTING.md#acceptance-test-in-aria) passes in staging | 1 to 7 |

**To undo it:** turn off the feature flag. The module changes no ARIA data, so there is nothing to restore.

**The next disease** needs none of this again: add its documents. If it needs new code, [ADD-A-DISEASE.md](ADD-A-DISEASE.md#does-the-disease-fit-the-standard-layout) says where.

## 6. Release gates

These are decisions, not programming. All but one are open.

| Gate | Owner |
|---|---|
| Clinical sign-off (`"reviewed": false` in `disease.json`), and questions 30 and 31 of the 31 questions | ALL experts, director |
| Doses of the answer key signed | Pharmacist |
| The [differences from ARIA](DIFFERENCES.md) | Decided, 24 December 2026 |
| All questions are answered before the pages go live (decided by the director, 24 December 2026) | Director |
| Three resources of the guideline that ARIA's list does not have: broad-spectrum antibiotics, broad-spectrum antifungals, intensive supportive care. New entries (question 16) | ARIA team |
| Drug files: leukemia lines by body surface area below 0.6 m² (question 15); intrathecal age bands, 8 mg from 12 months (question 12); an entry for the extra intrathecal doses in Down syndrome (question 6); `IMP25` is 0.8 mg/kg (question 11) | ARIA team |
| Guideline 1.4 corrected where the expert's answers differ from it (questions 2, 10, 11, 19, 20, 21, 22, 25, 27, 28, 29; `sources/ALL/decisions.json`) | Guideline authors |
| Whether medical device or decision support rules apply to the dose calculator | Regulatory affairs |
| License for this repository. There is none, so nobody outside the project may reuse the code | Director, St. Jude legal |

## 7. Please confirm

| Assumption, from the public bundle | Where it matters |
|---|---|
| ARIA's route for a disease is `/:cancer/...`, with the page names used here | `src/disease/index.js` |
| Routes are protected by `meta.requiresAuth` | same |
| The documents of a disease are read from one store, by the names in INTEGRATION.md | `load` |
| The stratum of the hospital comes from ARIA's resource map | `stratum` |
| ARIA is built with a bundler that knows `import.meta.glob` | `src/disease/content.js`. Otherwise use the module build |
| Page text is in English only | No translation layer |

## 8. Known limits

| Limit | Effect |
|---|---|
| Never run inside ARIA | Work package 1 is the first real test |
| One disease so far | Another disease may need code for a new kind of table |
| The calculator does not use ARIA's drug files | No rounding to vials or tablets. Compare with ARIA's calculator before release |
| No type definitions, no translation | The formats are in [SPECIFICATION.md](SPECIFICATION.md) |
| Tested in the browser engines of Chrome, Safari and Firefox, not on real phones | Part of the acceptance test |

## 9. After the handoff

- **Take a tagged release**, not `main`.
- **New guideline versions** come in here: [When the guideline changes](ADD-A-DISEASE.md#when-the-guideline-changes). To update ARIA, copy `content/` from the newer release and run the checks.
- **Code changes made in ARIA** should come back here as a pull request, or the next update overwrites them.
- **Plan and course IDs never change.** Links and records refer to them.

Questions: open an issue. A security problem or a wrong dose: see [SECURITY.md](../SECURITY.md).
