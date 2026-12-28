# ARIA disease pages

Working pages for the [ARIA Guide](https://aria.stjude.org), built from its guidelines so that ARIA's developers can take them over. First disease: acute lymphoblastic leukemia (ALL), from guideline version 1.4, June 2026.

**A prototype for testing. Not for clinical use, and not yet reviewed by clinicians.** Points where the guideline and the team's course list differ are marked "Under review".

- **Try it:** https://nbhakta82.github.io/aria-diseases/
- **Answer the questions for experts:** https://nbhakta82.github.io/aria-diseases/#/review
- **See who is working on what:** https://nbhakta82.github.io/aria-diseases/#/team
- **AI test builds (neuroblastoma, medulloblastoma):** https://nbhakta82.github.io/aria-diseases/test/ . Not for clinical use: built by AI from the guideline alone to test the method, published as built, and checked by no clinician or pharmacist. They are not part of the module and are not kept up to date.

## Add a new disease

Say this to your AI assistant, with the disease filled in:

> I want to build the ______ AMG into the ARIA Guide website. The project is https://github.com/nbhakta82/aria-diseases. Follow its AGENTS.md, and tell me first what you need from me.

It will ask for the **final guideline as a PDF, every Word file it was made from**, and Nickhill's yes to show it on a public site. Ask Nickhill to invite your GitHub account first. Only leukemia is published so far. The tools also read guidelines with one table for each kind of cycle, or with treatments written as sentences (tried on two private builds); any other layout needs new code, which the assistant writes. See [The next disease](docs/ADD-A-DISEASE.md).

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
