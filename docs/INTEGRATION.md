# Integration guide

For the ARIA development team. Start with the [handoff](HANDOFF.md). Read from the public production bundle of ARIA 6.3.0 in December 2026; ARIA's source code was not used, so check line numbers and names first. Line numbers (L...) are those of the formatted bundle.

You can take the work in two ways. Both use the same documents.

| | A. The documents alone | B. The documents and the module |
|---|---|---|
| What you do | Load `content/ALL/ALL_*.json` and make 7 small code changes | Copy `src/disease/`, register its routes |
| What users get | ARIA's present pages with ALL in them | The pages of the test site |
| Not in A | Trees drawn from data; doses for age (intrathecal) and infants; start day for each plan; conditions and "omit if" beside the drug; calendar with the right length; link between backbones | |

**We recommend B for ALL.** With A, conditions such as "CNS 3 only" stand only in the comments, and intrathecal doses cannot be shown, because ARIA has no field for age.

## The documents

`_id` and the list inside follow ARIA's naming. Fields that ARIA does not know (`cycleName`, `when`, `omitIf`, `dose`, `dayList`, `planCourses` and others) are extra; 6.3.0 ignores them.

**Plans that are not to be used** stay in the documents, because an ID is never removed. Their branches are in `retiredTable`, not `stratumTable`, so they are in no tree; `retiredPlans` of the bundle cards says why and which plan instead, and their first card says so in words. With way A, make sure that opening such a plan by its ID shows that card.

| Document | List inside |
|---|---|
| `ALL_TREATMENT_STRATUM` | `all_treatment_stratum_val` |
| `ALL_TREATMENT_BUNDLE_CARDS` | `all_treatment_bundle_cards_val` |
| `ALL_TREATMENT_CARDS_DETAIL` | `all_treatment_cards_detail_val` |
| `ALL_CHEMOTHERAPY_CYCLES` | `all_chemo_cycles_val` |
| `ALL_PREEVALUATIONS`, `ALL_RADIOTHERAPY`, `ALL_DISEASE_SURGERY`, `ALL_TREATMENT_POPUPS`, `ALL_DISEASE_STRATA_RESOURCE_MAP` | as for the other diseases |
| `ALL_RISK` | New, module only |
| `disease.json` | Settings, module only |

- **Release documents before code.** One missing document stops the loading of the whole site (`data_load_error_aria_en_us_prod`).
- Drug codes are those of the team's drug files. For way A check that each exists in `DRUGS`; the module does not look doses up there. In ARIA's own table the drug name links to the drug file and the ⓘ appears only for codes found there.
- `criteriatoStart` lists the plans where a shared course starts on different days. The module uses `planCourses` instead.

## Way A: code changes for ALL

| | Change | Where | Without it |
|---|---|---|---|
| 1 | Environment names `VITE_DOC_ALL_<TYPE>`, constants, loader and store entries for each document | L17676, L33085 | Nothing loads |
| 2 | `ALL` in the list that opens `treatment-plan` | HeaderBar, L32623 | Choosing ALL leads to a route that does not exist |
| 3 | `ALL` in the list that disables "Supportive Care" | PageMenu, L48671 | The tab leads nowhere |
| 4 | `ALL` in the subtype list, as NBL | TreatmentPlan, L60595 | Every list on the page is empty |
| 5 | `-E-` in the stratum look-up | TreatmentPlan, L60718 | Finding a stratum E plan by its ID breaks the page |
| 6 | Decision trees for each stratum, backbone and age group: use `content/ALL/trees/*.svg` | hand-drawn SVG today | No tree. The Table View works |
| 7 | Cycle length in the printed calendar | L58637 | It always says 28 days |

The SVG files are drawn with the measures and colors of ARIA's own trees: each plan box is a group with the plan ID, and the word "TCS" carries `data-modal`, so that they can be loaded like the trees of other diseases.

## Way B: the module

1. Copy `src/disease/`, `content/`, `schemas/`, `scripts/check-content.mjs`, `scripts/trees.mjs` and these tests: `clinical`, `lessons`, `engine` and `answer-key` (with `sources/ALL/answer-key.csv`). The other tests read the test site or this project's rules. Leave `src/host/` behind. Without Vite use `npm run build:lib` and import `dist-lib/disease-pages.js` and `.css`.
2. No new packages. Vue 3.5, Vue Router 4.5, Bootstrap 5.3 and Font Awesome 5 come from ARIA.
3. Register it behind a feature flag:

```js
import { createDiseasePages } from './disease'

const diseasePages = createDiseasePages({
  stratum: (code) => stratumOfSite(code),            // 'A' to 'E' of the user's hospital, or null
  onDisease: ({ code, name, slug }) => setDiagnosis(code), // the header follows
  load: (code) => documentsFromStore(code),          // { ALL_TREATMENT_STRATUM: {...}, ... }; leave out to use content/
  links: {
    care: (item) => null, library: (item) => null,   // an address, or null to leave the link out
    tool: (code) => (code === 'ALLCNS' ? '/care-tools/acute-leukemia-cns' : null),
    survivorship: (slug, plan) => `/${slug}/survivorship/${plan.id}`
  }
  // review: (number, code) => an address. Leave out in production, then no page links to the questions
})
const router = createRouter({ history, routes: [...diseasePages.routes, ...ariaRoutes] }) // before ARIA's /:cancer routes
app.use(router).use(diseasePages)
```

`stratumOfSite`, `setDiagnosis` and `documentsFromStore` stand for functions of ARIA. The routes match only the diseases in `content/`, so the other diseases stay on ARIA's pages. Every route has `meta.requiresAuth`.

4. Every style applies only inside `.ag-dis`, the element around these pages, and uses ARIA's colors. The font is ARIA's.
5. Run `npm run check:content` and `npm test` in ARIA's pipeline too.

## Before production

- [ ] The clinical questions are answered (`#/review`), and `review.json` is empty
- [ ] `reviewed` in `disease.json` is set, with a record of who reviewed it
- [ ] Resources of Table 26 without an entry in `RESOURCE_MASTER` are decided (question 16)
- [ ] Links to single care book and library pages: ARIA has no address for them yet
- [ ] The risk calculators that IS builds replace or stand beside the risk tables
- [ ] The answer key is signed by a pharmacist, and the [acceptance test](TESTING.md#acceptance-test-in-aria) is done
- [ ] After a new release ARIA's open pages still ask for old files: reload once on Vite's `vite:preloadError`, as `src/host/main.js` does
- [ ] Doses checked against ARIA's own calculator for the same patients. The module does not use the drug files. Way A does

## Security policy and accessibility

The module works under a strict policy (`script-src 'self'; style-src 'self'; connect-src 'self'`), see `e2e/server.mjs`. Page language, skip link, page titles and focus after a change of page belong to ARIA's frame; `src/host/App.vue` and `src/host/main.js` show them.

## Not tested

Inside ARIA itself, with its login and its stores; translations; other diseases on this module.
