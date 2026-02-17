# SIMS — Sustainable In-Silico Molecular Screening

[![Target Journal](https://img.shields.io/badge/ACS-Sustainable%20Chem%20%26%20Eng-blue)](https://pubs.acs.org/journal/ascecg)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker)](docker-compose.yml)
[![ML Model](https://img.shields.io/badge/QSAR-Random%20Forest-green)]()

A compound-agnostic microservices pipeline for computational toxicology screening using **ML-based QSAR modeling**, GHS hazard data, Lipinski analysis, and surrogate LCA — designed for green chemistry research.

---

## 📂 Project Structure

```text
SIMS_ACS_Project/
│
├── input/                          ← 🟢 YOU EDIT HERE
│   ├── project.txt                 # Title, case study, journal target
│   ├── journal_rules.txt           # Journal formatting & validation rules
│   ├── compounds.csv               # List of compounds to screen
│   ├── references.bib              # BibTeX references for LaTeX
│   └── references/                 # PDF copies of cited papers
│
├── output/                         ← 🔴 PIPELINE GENERATES HERE
│   ├── screening_results.csv       # 19-column screening results
│   ├── screening_report.tex        # LaTeX article (ACS format)
│   └── figures/                    # Auto-generated publication charts
│       ├── property_heatmap.png
│       ├── scatter_logp_mw.png
│       ├── risk_distribution.png
│       ├── radar_comparison.png
│       └── sustainability_ranking.png
│
├── services/                       ← ⚙️ ENGINE (Docker)
│   ├── identification-service/     # PubChem API + GHS hazard data
│   └── toxicology-service/         # ML QSAR (Random Forest + RDKit)
│       └── app/core/
│           ├── qsar_modeling.py    # Prediction engine (ML + fallback)
│           ├── train_model.py      # Random Forest trainer
│           └── training_data.py    # 40 curated compounds (EPA/ECHA)
│
├── research/                       ← ⚙️ SCRIPTS
│   ├── bulk_screening.py           # Sends compounds to pipeline
│   ├── save_results.py             # Collects results to CSV (19 cols)
│   ├── plot_results.py             # Auto-generates 5 publication figures
│   └── export_latex.py             # Exports results to LaTeX
│
├── docker-compose.yml              # Microservices orchestration
├── requirements.txt                # Local dev dependencies
└── .cursorrules                    # AI Workflow Architect config
```

---

## 🚀 Step-by-Step Guide

### STEP 1: Prepare Your Input

Edit the files inside the `input/` folder:

**a) `input/project.txt`** — Define your project:

```text
Title: Your Article Title Here
Case Study: Material A vs Material B
Journal Target: ACS Sustainable Chemistry & Engineering
```

**b) `input/journal_rules.txt`** — Journal formatting rules (pre-configured for ACS). To switch journals, replace this file. The pipeline uses it to:

- Configure LaTeX document class and citation style
- Validate required sections (e.g., Results+Discussion combined)
- Print a checklist of article requirements

**c) `input/compounds.csv`** — List the compounds to analyze:

```csv
name,smiles,category
Di(2-ethylhexyl) phthalate,,Phthalate
Acetyl tributyl citrate,,Citrate
```

> **Note**: Only the `name` column is required. SMILES are fetched from PubChem automatically.

**d) `input/references.bib`** — Add your BibTeX references.

---

### STEP 2: Start the Services

```powershell
docker-compose up -d --build
```

> The ML model is **trained automatically** during Docker build. You'll see the cross-validation report in the build output.

Verify RabbitMQ at **<http://localhost:15672>** (Login: `sims_admin` / `sims_password`).

---

### STEP 3: Run the Pipeline

Open **two terminals** from the project root:

**Terminal 1** — Start the results collector:

```powershell
python research/save_results.py
```

**Terminal 2** — Send compounds for analysis:

```powershell
python research/bulk_screening.py
```

---

### STEP 4: Check Results

Results appear in `output/screening_results.csv` with **19 columns**:

| Group | Columns |
|-------|---------|
| Identity | Nome, SMILES |
| Core | LogP, MW (Da), TPSA |
| Lipinski | HBD, HBA, Rotatable Bonds, Violations |
| Risk | Risco Toxicológico, **ML Confidence**, **ML Method**, Domínio AD |
| GHS | Signal, Hazard Statements, Precautionary Statements |
| LCA | Aquatic Toxicity, Biodegradability, Sustainability Score |

---

### STEP 5: Generate Figures

```powershell
uv run --with pandas --with matplotlib --with seaborn python research/plot_results.py
```

Auto-generates 5 publication-ready charts (300 DPI) in `output/figures/`:

| Figure | Type | Purpose |
|--------|------|---------|
| `property_heatmap.png` | Heatmap | LogP, MW, TPSA + LCA metrics |
| `scatter_logp_mw.png` | Scatter | LogP vs MW with risk color-coding |
| `risk_distribution.png` | Bar | Risk level distribution with % |
| `radar_comparison.png` | Radar | 6-axis compound comparison |
| `sustainability_ranking.png` | H-Bar | Surrogate LCA sustainability ranking |

---

### STEP 6: Export to LaTeX

```powershell
uv run python research/export_latex.py
```

Generates `output/screening_report.tex` using ACS `achemso` class, with:

- Dynamic title/metadata from `input/project.txt`
- Table styling from `input/journal_rules.txt`
- Validation checklist printed in terminal

---

### STEP 7: Switch to a New Project

1. **Delete** everything inside `output/`
2. **Edit** `input/project.txt` — new title and case study
3. **Replace** `input/compounds.csv` — new compound list
4. **Update** `input/journal_rules.txt` — if changing target journal
5. **Repeat** from STEP 2

> The engine (`services/`, `research/`) stays untouched. You only work with `input/` and `output/`.

---

## 🧪 QSAR Methodology

1. **Data Curation**: SMILES retrieved via PubChem + GHS hazard data (PUG View API)
2. **Descriptors** (RDKit): LogP, MW, TPSA, HBD, HBA, Rotatable Bonds
3. **Risk Classification**: Random Forest (trained on 40 curated compounds)
   - Outputs class label + **probability confidence**
   - Fallback to threshold rules if model unavailable
4. **Lipinski Analysis**: Rule of Five violations (0-4)
5. **Surrogate LCA**: Aquatic toxicity, biodegradability, sustainability score (0-100)
6. **Applicability Domain**: MW ∈ [100, 600] Da

---

## 🏗️ Architecture

```text
 input/compounds.csv
        │
        ▼
 bulk_screening.py ──→ RabbitMQ (id.request.q)
                              │
                    Identification Service
                    (PubChem API + GHS Data)
                              │
                       RabbitMQ (tox.predict.q)
                              │
                    Toxicology Service
                    (ML Random Forest + RDKit)
                     ├─ Descriptors (6)
                     ├─ Lipinski (4 rules)
                     └─ Surrogate LCA (3 metrics)
                              │
                       RabbitMQ (results.q)
                              │
 save_results.py ←────────────┘
        │
        ▼
 output/screening_results.csv (19 cols)
        │
        ├── plot_results.py → output/figures/ (5 charts)
        └── export_latex.py → output/screening_report.tex
```
