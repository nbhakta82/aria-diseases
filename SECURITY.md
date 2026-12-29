# Security and privacy

For the ARIA engineer, the security reviewer and the privacy office. Status: prototype 0.1.1. Automated tests and reviews by AI models, **no** penetration test and no formal security review by people.

## Report a problem

Do not open a public issue. Use **Report a vulnerability** on the [Security page](https://github.com/nbhakta82/aria-diseases/security) or write to the project lead. Never include patient information. **A wrong dose or a missing condition counts as a security problem.**

## In short

| Question | Answer |
|---|---|
| Does it send data anywhere? | No. The module asks only for its own files |
| Does it store patient data? | No. Height, weight and age stay in the memory of the page and are cleared with the plan. They are never in the address |
| Is there a field for a name? | No. Keep it so |
| Does it need secrets or handle sign-in? | No. Each route has `meta.requiresAuth`; ARIA does the rest |
| Does it change ARIA's data? | No. It tells ARIA which disease is open (`onDisease`) |

## What touches what

```mermaid
flowchart LR
  U["Clinician: height, weight, age"] -->|"memory of the page only"| M["Module in the browser"]
  L["Address: plan and course ID"] -->|"known IDs only"| M
  C["Documents, reviewed in Git"] -->|"shown as text, never as HTML"| M
  A["ARIA: stratum of the hospital"] --> M
  M -->|"code of the disease"| A
```

## Threats and what is done about them

| Threat | Control | Proof |
|---|---|---|
| A wrong or changed dose | Fixed rules, two blind readers, answer key, table of what changes for each plan, owner's approval | [TESTING.md](docs/TESTING.md) |
| The last patient's measurements used for the next | Cleared when the plan changes; never stored | `e2e/journey.mjs` |
| Script hidden in an address or a document | No `v-html`, `innerHTML` or `eval`; an unknown ID shows a message | `tests/rules.test.js`, `e2e/security.mjs` |
| Data sent out unnoticed | No network call in the module | `e2e/security.mjs` watches the network |
| Injected scripts, clickjacking | Works under a strict policy: `script-src 'self'; style-src 'self'; connect-src 'self'` | `e2e/security.mjs` |
| A harmful package | The module adds none. Exact versions, lock file, `npm ci` | `npm audit` |
| Accidental change by a colleague or an AI agent | [Fixed rules](RULES.md), check-outs, required checks | Pull request history |

## This repository

- Public. No patient data, no passwords, no confidential documents.
- The test site has no sign-in. It asks GitHub's public interface who is working on what, on the page "Who is working" only.
- The question form (test site only) keeps the expert's name, role and answers in that browser until they are deleted there, also after sending. It sends them only when the expert presses **Send**, through a small service on Cloudflare to a private inbox only the director can read. The module itself has no field for a name and stores nothing.
- Nobody can force-push to `main` or delete it. Everybody but Nickhill goes through a pull request and the required checks; he may commit straight to `main` (29 December 2026).
- **The limit:** an AI agent that works through the director's account could write an override, or commit straight to `main`. The rules forbid it; a separate account for agents would prevent it.

## Checklist before production

- [ ] `review` is not passed to `createDiseasePages`
- [ ] ARIA's own security policy was tested with the module
- [ ] Analytics record no input fields
- [ ] `npm audit --omit=dev` is clean on the day of release
- [ ] Regulatory affairs has decided whether medical device or decision support rules apply
- [ ] A person has reviewed `src/disease/engine/dose.js` and `src/disease/index.js`
