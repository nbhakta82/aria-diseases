# ARIA disease pages

**New to working together on this? [Start here](https://nbhakta82.github.io/multiplayer-guide/):** a short video and plain answers. No programming needed.

Working pages for the [ARIA Guide](https://aria.stjude.org), built from its guidelines so that ARIA's developers can take them over. First disease: acute lymphoblastic leukemia (ALL), from guideline version 1.4, June 2026.

**A prototype for testing. Not for clinical use. Experts have given partial input; there is no full sign-off.** Points where the guideline and the team's course list differ are marked "Under review".

- **Try it (acute lymphoblastic leukemia, ALL):** https://nbhakta82.github.io/aria-diseases/
- **Test rebuild, neuroblastoma:** [open the pages](https://nbhakta82.github.io/aria-diseases/test/neuroblastoma/#/neuroblastoma/treatment-plan) (guideline version of 17 November 2026)
- **Test rebuild, medulloblastoma:** [open the pages](https://nbhakta82.github.io/aria-diseases/test/medulloblastoma/#/medulloblastoma/treatment-plan) (guideline version 1.4, Word file of 23 December 2026)
- **See who is working on what:** https://nbhakta82.github.io/aria-diseases/#/team

### Questions for clinical experts

Forms you fill in on the web page. Answer as many as you like.

- **[All three diseases in one form](https://nbhakta82.github.io/aria-diseases/expert-check/)** (needs a password; ask Nickhill)
- **[Leukemia (ALL) only](https://nbhakta82.github.io/aria-diseases/#/review)**
- **[Neuroblastoma only](https://nbhakta82.github.io/aria-diseases/test/neuroblastoma/#/review/NBL)**, 50 questions
- **[Medulloblastoma only](https://nbhakta82.github.io/aria-diseases/test/medulloblastoma/#/review/MB)**, 45 questions

**The test rebuilds are not for clinical use.** An AI built them to test the method, from the guideline alone and without seeing ARIA's pages for that disease; it did look at other diseases there to copy their layout. No clinician or pharmacist has checked the pages or their dose calculators. They are shown as built, are not part of the module and are not kept up to date; the leukemia pages inside them are an old copy. Found a mistake? [Write it down here](https://github.com/nbhakta82/aria-diseases/issues/new?title=Test%20rebuild%3A%20&labels=comment) with the plan code, what you saw and the guideline page. Do not include patient information.

## Add a new disease

Say this to your AI assistant, with the disease filled in:

> I want to build the ______ AMG into the ARIA Guide website. The project is https://github.com/nbhakta82/aria-diseases. Follow its AGENTS.md, and tell me first what you need from me.

It will ask for the **final guideline as a PDF, every Word file it was made from**, and Nickhill's yes to show it on a public site (a publisher he trusts does not need that yes). Ask Nickhill to invite your GitHub account first. Only leukemia is published so far. The tools also read guidelines with one table for each kind of cycle, or with treatments written as sentences (tried on two private builds); any other layout needs new code, which the assistant writes. See [The next disease](docs/ADD-A-DISEASE.md).

## For the ARIA software engineer

**Start with the [engineering handoff](docs/HANDOFF.md).** A front-end module for the existing Vue 3 app, and documents in ARIA's own format. No back end, no new packages, no stored data.

| Read | For |
|---|---|
| [Handoff](docs/HANDOFF.md) | Scope, work packages, release gates, known limits |
| [Integration guide](docs/INTEGRATION.md) | The code to add, and every place that touches ARIA |
| [Technical specification](docs/SPECIFICATION.md) | Interface, routes, data formats, dose rules, sizes |
| [Architecture](docs/ARCHITECTURE.md) | Figures and design decisions |
| [Security and privacy](SECURITY.md) | Data, threats and controls, checklist |
| [Accessibility](docs/ACCESSIBILITY.md) | Results, what ARIA must supply |
| [Testing](docs/TESTING.md) | What is tested, acceptance test |

## For clinicians, designers and their AI agents

| Read | For |
|---|---|
| [Working together](docs/WORKING-TOGETHER.md) | Comment, change something, approve. You do not need to program |
| [The next disease](docs/ADD-A-DISEASE.md) | What to hand over (**the final guideline as PDF, with its Word files**) and the steps from there |
| [Lessons](docs/LESSONS.md) | Every fault made so far, and what stops it next time |
| [Compare with ARIA](docs/COMPARE-WITH-ARIA.md) | Required for every new disease: page by page against the running ARIA Guide |
| [Differences from ARIA](docs/DIFFERENCES.md) | Where the pages look or behave differently, and why |
| [Questions for experts](docs/QUESTIONS.md) | How open points are asked and answered |
| [Fixed rules](RULES.md), [version control](docs/VERSION-CONTROL.md) | What does not change without Nickhill; going back, releases |
| [AGENTS.md](AGENTS.md) | Rules for AI agents |

## What is where

| Folder | What is in it |
|---|---|
| `content/<CODE>/` | The finished documents of a disease, in ARIA's own format. Written by the pipeline, never by hand |
| `sources/<CODE>/`, `corrections/` | What was read from the guideline and the team's workbook, open points, the second reading |
| `pipeline/` | The scripts from guideline to documents, with the checks |
| `src/disease/` | The module that goes into ARIA |
| `schemas/` | The format of the documents, every field explained |
| `src/host/` | An imitation of ARIA around it, for this test site only |

```sh
npm ci && npm run dev      # look at it
npm run check              # content, tests, both builds
node e2e/journey.mjs       # the way a clinician goes, in a browser
python3 -m unittest discover -s tests_tools
```

Never put patient information, passwords or confidential documents here. No license has been chosen yet: ask before you reuse this elsewhere.
