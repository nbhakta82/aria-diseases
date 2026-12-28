# Accessibility

## Standard

The pages aim at **WCAG 2.2 level AA**. Which standard applies to ARIA is for St. Jude's legal or accessibility office to say; none was found in ARIA.

## Results, December 2026

`e2e/journey.mjs` and `e2e/security.mjs` check one page of each kind with axe-core, levels A and AA; the last run found no fault. 7 screen widths from 320 px are checked for pages wider than the screen. `e2e/diseases.mjs` does the same for every further disease a copy holds, with its printed pages. An automatic check finds only part of all problems.

ARIA's own colors do not all pass. The changes are small and listed in [DIFFERENCES.md](DIFFERENCES.md), rows 13 and 14. Changing them in ARIA's theme would correct every page of ARIA.

## What ARIA must supply

These belong to the page around the module. The test site has all four, ARIA 6.3.0 none. Each improves all of ARIA.

| # | What | Why | Example |
|---|---|---|---|
| 1 | Page language, `<html lang="en">` | Screen readers choose the pronunciation from it (3.1.1) | `index.html` |
| 2 | Skip link to the main part | Keyboard users otherwise pass the whole menu on every page (2.4.1) | `src/host/App.vue` |
| 3 | Page titles from `meta.title` | All tabs are called the same today (2.4.2) | `src/host/main.js` |
| 4 | Focus moves to the main part after a change of page | A screen reader does not notice a new page otherwise | `src/host/App.vue` |

## What the pages do

- Every control has a name, works with the keyboard and shows where the focus is.
- Conditions, status and survival groups are given in words as well as in color.
- Each plan in the decision tree is a link that says its whole path; the same plans are in the Table View. The calendar is a table with headings.
- Body surface area and messages are announced. Doses in the table are not.
- Wide tables and the tree scroll sideways inside their own frame; the page does not.

## Not done

- A test by people who use a screen reader, magnifier or voice control.
- High-contrast mode of Windows.
- A formal conformance report (VPAT).
