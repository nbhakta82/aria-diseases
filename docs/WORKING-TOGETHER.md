# Working together

For everybody who takes part. You do not need to program. Project page: https://github.com/nbhakta82/aria-diseases

**Never include patient information**, also not in screenshots.

## Your part

| You are | You do | You need |
|---|---|---|
| **A reviewer** (most people) | Answer the question form, or comment | A free GitHub account to send it; none if you download and email it |
| **An editor** | Tell your AI agent what to change | An account, an invitation, and an AI agent that can open files and run commands |
| **A trusted publisher** (named by Nickhill) | As an editor, but your changes publish without waiting, and you may approve others' | As an editor |
| **The lead** (Nickhill) | Approve colleagues' clinical changes, settle disagreements between experts, invite and trust people | |

**What waits for the lead:** [changes to approve](https://github.com/pulls/review-requested) and [answers assigned to him](https://github.com/issues/assigned).

## Reviewers

Choose your answers on the question form and press **Send through GitHub**, then **Submit new issue**. Within a few minutes GitHub replies under it: what arrived, what is still open, and anything that differs from what you said before. Answer in a comment there, on the website; a reply by email would publish your signature.

To say something else is wrong or missing: project page, **Issues**, **New issue**, then **Comment on the content** or **Comment on the design**. Say what is wrong, what you suggest, and the source.

## Editors

**Try it first:** https://nbhakta82.github.io/aria-diseases/ shows the pages as they are now.

### Once per computer

Make a free account at https://github.com/signup and send Nickhill your username. Accept the invitation in GitHub's email within 7 days. Then give your AI agent this:

> Set up my computer for the project https://github.com/nbhakta82/aria-diseases.
> Install git, Python 3, Node.js 22 and the GitHub command line tool (gh) if they are missing, help me sign in with
> `gh auth login`, and download the project into my home folder (not into Documents, Desktop, OneDrive, iCloud or
> Dropbox). Then read AGENTS.md and tell me in plain English who is working on what.

### Each time

Say what you want in your own words:

| You want to | Say |
|---|---|
| Change something | "Open the ARIA disease pages project and follow AGENTS.md. Change ______. The source is ______." |
| See it before it goes live | add: "Show me first." |
| Deal with a comment | "Look at comment number ___ and propose a change." |
| Know where things stand | "What is waiting for me, and who is working on what?" |
| Take back something that is live | "Revert pull request number ___." |
| Stop without finishing | "Release my check-out." |

## What happens after you ask

1. Your agent **checks out** the part, so that nobody else changes it at the same time. You do not have to do anything.
2. It makes the change in a copy of its own and **saves** it on GitHub. Nothing is live yet.
3. It **publishes**: GitHub runs the checks once (a few minutes).
4. Then:

| What changed | What happens |
|---|---|
| Look, layout, the test site, instructions | Live once the checks pass |
| Clinical content, questions for experts, the programs that write them, the checks and rules | Live once the checks pass **and Nickhill (or a trusted publisher) approves**. Their own changes need no second step |

Every earlier version is kept, and any change can be taken back in one sentence.

Some things do not change in passing: see [RULES.md](../RULES.md). Your agent tells you **before it starts** if what you ask would break one. Only Nickhill can make an exception.

## When somebody else has the part

Your agent says who. **Ask them** in a comment on their check-out, or work on something else meanwhile. If they agree, or after 48 quiet hours with no change sent, it can be taken over; their saved work is kept.

## Approving a change (the lead)

Open the link GitHub sends you (or [changes to approve](https://github.com/pulls/review-requested)). Read the summary and try the preview link. Choose **Review changes**, then **Approve**: it publishes itself. To refuse, choose **Request changes** and say why. Your Approve also covers a change of look.

## If something goes wrong

- **A red cross** means a check failed. Nothing is lost: "The checks failed on my change. Find out why and fix it."
- **"Two versions cannot be combined"** means somebody changed the same lines. Ask your agent to combine them, keeping what both meant.
- Do not keep the project in OneDrive, iCloud or Dropbox: it damages the history, and the tools refuse to work there.
- Anything else: comment on your check-out, or ask Nickhill.
