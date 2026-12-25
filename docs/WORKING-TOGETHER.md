# Working together

For everybody who takes part. You do not need to program. Project page: https://github.com/nbhakta82/aria-diseases

**Never include patient information**, also not in screenshots.

## Three ways to take part

| You want to | You need |
|---|---|
| Say what is wrong or missing | A free GitHub account (and an invitation, if the project is private) |
| Change something yourself | An account, an invitation, and an AI agent that can open files and run commands on your computer |
| Approve a change | An account and an invitation |

**To comment:** project page, **Issues**, **New issue**, then **Comment on the content** or **Comment on the design**. Say what is wrong, what you suggest, and the source.

## Once per computer

1. Make a free account at https://github.com/signup and send Nickhill your username. Accept the invitation in GitHub's email within 7 days.
2. Give your AI agent this:

> Set up my computer for the project https://github.com/nbhakta82/aria-diseases.
> Install git, Python 3 and the GitHub command line tool (gh) if they are missing, help me sign in with
> `gh auth login`, and download the project into my home folder (not into Documents, Desktop, OneDrive, iCloud or
> Dropbox). Then read AGENTS.md and tell me in plain English who is working on what.

## Each time

Copy a prompt, fill in the gaps, and paste it to your agent.

| You want to | Prompt |
|---|---|
| See what is going on | "Open the ARIA disease pages project, follow AGENTS.md, and tell me who is working on what." |
| Change something | "Follow AGENTS.md. I want to change ______. The change: ______. The source: ______. Check the area out in my name first. Show me the change before you save it." |
| Deal with a comment | "Follow AGENTS.md. Look at comment number ___ on the project page and propose a change." |
| Send it for approval | "Save, run the checks, and send it for approval. Give me the link." |
| Stop without finishing | "Release my check-out. Tell me what stays on my computer." |

## How it works

GitHub holds the one approved version, called `main`. Everybody works on a copy of their own.

| Step | What happens |
|---|---|
| **Start** | Your agent checks out one **area** in your name and makes a work folder from the newest approved version. Others see it and leave that area alone |
| **Save** | Your changes go to your own branch on GitHub. Nothing is live |
| **Sync** | Changes that others got approved come into your folder. If two people changed the same lines, the tool stops and says where |
| **Finish** | The checks run, and a **pull request** opens: a change waiting for approval |
| **Approve and merge** | The change becomes part of `main`, and the area is free again |

Some things do not change in passing: see [RULES.md](../RULES.md). If your change breaks a rule, GitHub says which. Only Nickhill can make an exception, in writing, for that one change.

## When somebody else has the area

1. **Ask them**, in a comment on their check-out. Your suggestion may fit into their change.
2. **Work elsewhere** in the meantime.
3. **Take over** only if they agree, or if nothing has happened for 48 hours. Their saved work is kept.

## Approving a change

1. Open the link, or the **Pull requests** tab. Read the description; the exact wording is under **Files changed**.
2. Choose **Review changes**, then **Approve** or **Request changes**, and write why.

## Going back

| You want | Say to your agent |
|---|---|
| Undo what I have not saved | "Put this file back to my last save." |
| Go back to an earlier save | "Show me my saves, and bring back the one from ___." |
| Take back something that is live | "Revert pull request number ___ and send it for approval." |

## OneDrive

A OneDrive folder may hold a copy to read. It is not where we work together: changes there reach nobody, and such services can damage the project's history. Do not share the project folder through OneDrive, iCloud or Dropbox. The tools refuse to work there.

## If something goes wrong

- **A red cross** means a check failed. Nothing is lost: "The checks failed on my pull request. Find out why and fix it."
- **"Two versions cannot be combined"** means somebody changed the same lines. Ask your agent to combine them, keeping what both meant.
- Anything else: comment on your check-out, or ask Nickhill.
