# Questions for experts

Written in `pipeline/questions_<CODE>.py`, shown at `#/review`.

- One decision for each question. Say what the pages do now, what is asked, what stays the same, and what each answer changes for a patient.
- Suggest an answer only if the guideline supports it. If it contradicts itself, suggest nothing and say why.
- Everyday words, no file names in the question itself. Codes go under "Technical detail".
- Numbers are permanent. New questions go to the end; an answered one keeps its number.
- At most 12 are marked "matters most".
- Until an answer is there, the page shows one version with "Under review" and a link to the question (`sources/<CODE>/review.json`).
- After an answer: change the source or the script, rebuild, take the point out of `review.json`, and record who answered and when.
A line.
