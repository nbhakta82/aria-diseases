# Architecture

Three parts, kept apart:

- `pipeline/` turns a guideline into documents. It runs on a computer of the team, never on the website.
- `src/disease/` is **the module** for ARIA. It imports nothing from `src/host/`.
- `src/host/` is **a stand-in for ARIA** (header, menus, footer), so that the module can be tried. It is left behind.

## From the guideline to the page

```mermaid
flowchart TB
  W["Guideline, Word"] --> T["amg_tables.py<br/>every line, nothing interpreted"]
  F["Guideline, PDF"] -->|"each cell compared, page numbers"| T
  Z["plans.json: plan IDs, branches,<br/>survival groups"] --> B
  T --> L["plan_list.py<br/>which plans there are"]
  T --> I["interpret.py<br/>drug, dose, days, conditions"]
  I --> R["plans.py<br/>what applies to this plan"]
  L -.->|"compared, by a test"| Z
  R --> B["build.py"]
  S["disease.json, review.json:<br/>settings, open points"] --> B
  B --> D[("content/<br/>documents")]
  W --> K["risk_tables.py"] --> D
  G["Template of the team"] --> J["template.py"] --> D
  B -.->|"stops at a line it cannot read"| X["A person looks it up"]
```

Two other layouts have builders of their own: one table for each kind of cycle (`cycle_build.py`), and treatments written as sentences (`words_build.py`). See [ADD-A-DISEASE.md](ADD-A-DISEASE.md).

Each row keeps the words of the guideline (`guidelineText`) beside what was read from them.

## The checks around it

```mermaid
flowchart LR
  D[("Documents")] --> C1["Format and references"]
  D --> C2["Blind readers,<br/>with the guideline only"]
  D --> C3["Answer key: doses<br/>worked out by other code"]
  D --> C4["Clinical statements<br/>as tests"]
  D --> C5["Every plan opened<br/>in a browser"]
  C1 --> G["Four final reviewers:<br/>two on everything, two on the look"]
  C2 --> G
  C3 --> G
  C4 --> G
  C5 --> G
  G --> E["Experts answer questions,<br/>pharmacist signs doses"]
  E --> A["Director approves"]
```

## The module

```mermaid
flowchart TB
  subgraph ARIA["ARIA (or the stand-in, src/host)"]
    Q["Router, stores, header"]
  end
  subgraph M["src/disease"]
    I["index.js: createDiseasePages"]
    C["content.js: files of content/"]
    N["engine/: documents, dose, days, tree, text"]
    V["views/ and components/"]
  end
  Q -->|"load, stratum, links, onDisease"| I
  C -->|"used when load is not given"| I
  I --> N
  N --> V
```

| Folder or file | What it holds |
|---|---|
| `src/disease/engine/documents.js` | Turns ARIA's documents into plans, courses and pages |
| `src/disease/engine/dose.js` | Body surface area, dose by age, weight or surface, maximum, division; children below a weight or an age: the dose of the guideline's own table of reduced doses (`row.small`), never worked out from the dose per m²; a reduction of the doses that the guideline orders for severe acute malnutrition (`disease.malnutrition`, ticked by the reader; a dose that the calculator cannot reduce gives no number); a reduction by age of a drug given by dose band (`disease.ageReductions`: vincristine under 1 year, 50%; the age is asked for when it is not known); `dependsOnAge` says whether a dose reads the age, and the course page shows the Age box only where a dose does or the plan states an age limit (`statesAge` in `engine/ages.js`) |
| `src/disease/engine/days.js`, `src/disease/engine/tree.js` | Calendar; decision tree from the plan list |
| `src/disease/views/` | Treatment, risk and the guide pages |
| `src/disease/components/` | Tree, plan, course, text blocks |

## From a click to a dose

```mermaid
sequenceDiagram
  participant U as Clinician
  participant T as Treatment page
  participant E as Engine
  U->>T: age group, stratum, backbone, plan
  T->>E: courses of this plan, in order
  E-->>T: rows, start day, conditions, calendar
  U->>T: height, weight, age
  T->>E: dose of each row
  E-->>T: dose, or the reason why there is none
  U->>T: another plan
  T->>T: measurements are cleared
```

## Design decisions

| Decision | Why | Price |
|---|---|---|
| ARIA's own documents, with extra fields | ARIA 6.3.0 can load them unchanged | Some facts stand twice: once for ARIA, once as numbers |
| The tree is drawn from the plan list | A drawing by hand can differ from the plans | Plainer than a drawing |
| No name and no dose of a disease in the module | The next disease is content | Settings must be learned; `dose.js` knows two drugs that infants get by surface area, and `pipeline/plans.py` knows the sections of the ALL guideline |
| Start day, counts and footnotes belong to the plan, not to the course | Plans share courses but start them on different days | One more list, `planCourses` |
| The build stops instead of guessing | A misread line is a wrong dose | A new way of writing needs a person |
| A missing measurement gives a reason, never a zero | A zero looks like a dose | |
| Measurements are cleared with the plan | The next patient must not get the last one's weight | Typed again |
| Styles apply only inside `.ag-dis` | ARIA's pages keep their look | ARIA's global rules still apply inside |
