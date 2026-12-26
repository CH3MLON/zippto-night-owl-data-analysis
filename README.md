# Zippto Night-Owl Delivery: Is Midnight Delivery Worth It?

**3-line summary**
1. Cleaned 16 weeks of Zippto grocery data (`340,249` raw rows to `316,981` delivered orders, fixing mixed UTC/IST timestamps, cross-system duplicates, city spellings, test orders, and lagged refunds) with `12/12` DuckDB SQL vs. pandas parity.
2. Found Night-Owl loses money under every refund rule (`−₹21.52` literal `cost_sheet.json` / `−₹24.36` refund-adjusted Opt B vs. `+₹97.17` / `+₹94.88` Day), driven by Gurugram and Hyderabad density gaps, while the `₹0` free-delivery lift decayed from `+36.6%` (W1) to `−0.03%` (W8, `p = 0.994`).
3. Built a live Streamlit dashboard and recommended a **Conditional Pivot**: stop `₹0` delivery, pause GUR/HYD, and close `02:00` to `04:00` IST where costs drop (keep BLR/MUM open until `04:00` if lease is flat) to help Day's `66.58%` SLA, plus a 28-day full-`₹25` BLR/MUM test with a Day-29 stop rule.

**Live Dashboard:** [Zippto Night-Owl Dashboard (Streamlit)](https://zippto-night-owl-data-analysis-ltzqpc9hacgmfe5nobenj3.streamlit.app/)  ·  **Report:** [`reports/report.pdf`](reports/report.pdf) ([Drive mirror](https://drive.google.com/drive/folders/1ujziO6qQCnUHFG18cfQ41m_Wn42qFsWK?usp=sharing), 9 pages incl. full 1-page CFO memo)  ·  **Standalone CFO Memo:** [`reports/cfo_memo.pdf`](reports/cfo_memo.pdf) ([Drive mirror](https://drive.google.com/drive/folders/1pnCjOr3m4djfXv08nJNsv_eKQt8NX8tE?usp=sharing), 1 page)

---

## System Design (End-to-End Architecture)

Every output reads from one immutable raw layer and one deterministic Parquet layer. No hardcoded KPIs, and no duplicate business logic between SQL, notebooks, reports, and the live dashboard.

```mermaid
flowchart LR
    RAW["Raw CSVs (data/raw, SHA-256 verified)"] --> CLEAN["src/cleaning.py (UTC to IST, City, Dedupe, QA, Refund lag)"]
    CLEAN --> PARQ["Clean Parquet (orders_clean, refunds, cleaning_log)"]
    PARQ --> ECON["src/economics.py (Waterfall + 896 store-nights)"]
    ECON --> MARGIN["margin_by_order & store_nights Parquet"]
    PARQ --> SQL["sql/q01 to q12.sql (DuckDB standalone)"]
    MARGIN --> SQL
    MARGIN --> EXP["src/experiment.py (SRM, AA, W1-W8, HC3 OLS, HTE)"]
    MARGIN --> APP["app/streamlit_app.py (0.65 GB RAM, Streamlit Cloud)"]
    SQL --> ANS["reports/answers.md (12/12 parity)"]
    EXP --> EOUT["reports/experiment_readout.md"]
    ANS --> PDF["reports/report.pdf & cfo_memo.pdf"]
    EOUT --> PDF
```

**Production memory architecture (`app/streamlit_app.py`):**
- Uses `@st.cache_resource` so read-only data loads once and is shared across user sessions (zero pickle cloning).
- Loads only 24 used Parquet columns, casts `customer_id` to `int32`, stores repeated text as `category`, and keeps all money in `float64`.
- Result: peak local RAM dropped from **`~4.7 GB` to `0.65 GB` (`−86%`)**, eliminating Streamlit Cloud `503` OOM crashes.

---

## Analytical & Decision Walkthrough

```mermaid
flowchart TD
    S1["1. Data Trust (M1): 340,249 raw to 316,981 delivered (6 issues fixed)"] --> S2["2. Unit Economics (M2): Night loses under all 3 refund rules"]
    S2 --> S3["3. Density Split (Q7): HYD (-52.14) and GUR (-50.65) drive 83.8% of literal loss"]
    S3 --> S4["4. A/B Test (M4 / Q12): +14.85% avg lift faded to -0.03% by Week 8 (p = 0.994)"]
    S4 --> S5["5. Opportunity Cost (Q5): Day SLA is 66.58% (10m) vs Night 80.31% (15m)"]
    S5 --> D["6. Decision (M6): Conditional Pivot"]
    D --> D1["Monday: End 0 fee, pause GUR and HYD, close 02-04h where costs drop"]
    D --> D2["Days 1-28: Test BLR and MUM at full 25 fee (count cancel pay + real rent)"]
    D2 --> D3["Day 29: Stop BLR and MUM if still below 0"]
```

---

## Key Answers at a Glance (`Q1–Q12`)

Full methodology footnotes, DuckDB queries, and pandas cross-checks live in [`reports/answers.md`](reports/answers.md), [`sql/`](sql/), and [`notebooks/03_questions.ipynb`](notebooks/03_questions.ipynb) (`12/12` exact match).

| # | Metric | Exact Answer |
|---|---|---|
| **Q1** | Delivered orders (all 16 weeks) | **`316,981`** |
| **Q2** | Post-launch Net GMV by city | BLR `₹3.21 Cr` · MUM `₹2.92 Cr` · GUR `₹1.70 Cr` · HYD `₹1.68 Cr` |
| **Q3** | Night share (post-launch) | **`16.89%`** (`29,343 / 173,726`) |
| **Q4** | Average order value (post-launch) | Night `₹475.08` · Day `₹575.30` |
| **Q5** | On-time delivery % | Night `80.31%` (15m SLA) · Day **`66.58%`** (10m SLA) |
| **Q6** | Contribution margin / order | **Night `−₹21.52` · Day `+₹97.17`** *(literal `cost_sheet.json`)*<br>*M2 Opt B (22% refund):* Night `−₹24.36` · Day `+₹94.88` |
| **Q7** | Worst city per night order | **`Hyderabad`** (`−₹52.14` literal / `−₹54.67` Opt B) |
| **Q8** | Night repeat rate (`≥2` orders) | **`85.72%`** *(Control `₹25` alone: `83.26%`)* |
| **Q9** | Refund rate (parent order window) | Night `2.72%` · Day `1.81%` *(raw clock lag fixed)* |
| **Q10** | Duplicate order rows removed | **`3,702`** *(dedupe-first after UTC & city normalization)* |
| **Q11** | Raw rows with UTC timestamps | **`102,224`** |
| **Q12** | A/B night orders / user & lift | Free `0.746706` vs. Control `0.650129` (**`+14.85%`**, `W8: −0.03%`) |

---

## Key Engineering & Judgment Decisions

| Decision | Choice | Why |
|---|---|---|
| **SQL Engine** | DuckDB (not MySQL) | Runs in-process with zero server dependency; queries CSV/Parquet directly with `QUALIFY`, `generate_series`, and timezone shifts. |
| **Dashboard Tool** | Streamlit | Reuses the exact same Python/Parquet layer as the SQL checks; live public link hosted on Streamlit Community Cloud. |
| **Q10 Dedupe Rule** | Normalize UTC & city first (`3,702`) | Plain `drop_duplicates()` catches only `1,133` rows; `2,569` duplicates cross `legacy_pos` (UTC) and `app` (IST). |
| **Q6 Refund Rule** | Literal `cost_sheet.json` primary (`−₹21.52`) | Matches exact wording of Q6 & `cost_sheet.json`, while displaying M2 Opt B (`−₹24.36`) and Opt A (`−₹34.44`) alongside. |
| **02:00–04:00 Cutoff** | Conditional on lease terms | `02:00–03:59` carries `28.2%` of night orders; closing early on a flat `₹2,300` lease drops BLR (`~45` → `~32/night`) below `38.9` BE. |

---

## Reviewer Guide (Where to Check Each Module)

| Rubric Module | Primary File(s) |
|---|---|
| **M1** Data Quality & Cleaning | [`src/cleaning.py`](src/cleaning.py) · [`data/clean/cleaning_log.csv`](data/clean/cleaning_log.csv) · [`notebooks/01_cleaning.ipynb`](notebooks/01_cleaning.ipynb) · [`notebooks/01b_post_clean_eda.ipynb`](notebooks/01b_post_clean_eda.ipynb) |
| **M2** Unit Economics | [`src/economics.py`](src/economics.py) · [`notebooks/02_unit_economics.ipynb`](notebooks/02_unit_economics.ipynb) · [`reports/report.pdf`](reports/report.pdf) (Pages 3–4) |
| **M3** 12 Business Questions | [`sql/q01.sql`](sql/q01.sql)–[`q12.sql`](sql/q12.sql) · [`reports/answers.md`](reports/answers.md) · [`notebooks/03_questions.ipynb`](notebooks/03_questions.ipynb) |
| **M4** Experiment Readout | [`src/experiment.py`](src/experiment.py) · [`notebooks/04_experiment.ipynb`](notebooks/04_experiment.ipynb) · [`reports/experiment_readout.md`](reports/experiment_readout.md) |
| **M5** Live Dashboard | [`app/streamlit_app.py`](app/streamlit_app.py) · [Live Streamlit App](https://zippto-night-owl-data-analysis-ltzqpc9hacgmfe5nobenj3.streamlit.app/) |
| **M6** CFO Memo (1 Page) | [`reports/cfo_memo.pdf`](reports/cfo_memo.pdf) · [`reports/cfo_memo.md`](reports/cfo_memo.md) |
| **M7** AI Judgment Log | [`reports/ai_judgment_log.md`](reports/ai_judgment_log.md) |

---

## Repository Structure

```text
zippto-night-owl/
├── app/
│   └── streamlit_app.py          # Interactive dashboard (0.65 GB RAM, 4 tabs, Answer Key check)
├── data/
│   ├── raw/                      # Original CSVs, untouched (SHA-256 checksums in README.md)
│   └── clean/                    # Parquet outputs + cleaning_log.csv
├── notebooks/
│   ├── 00_eda.ipynb              # Raw data exploration (59 cells)
│   ├── 01_cleaning.ipynb         # Step-by-step cleaning walkthrough
│   ├── 01b_post_clean_eda.ipynb  # Post-cleaning disk & distribution audit
│   ├── 02_unit_economics.ipynb   # Waterfall, store-nights, break-even
│   ├── 03_questions.ipynb        # DuckDB SQL vs pandas 12/12 verification
│   └── 04_experiment.ipynb       # A/B test, novelty decay, HC3 OLS
├── reports/
│   ├── report.pdf                # 9-page analysis report (M1-M4, M6 full CFO memo on p.9, M7)
│   ├── cfo_memo.pdf / .md        # 1-page executive memo
│   ├── answers.md                # Exact Q1-Q12 answer table & footnotes
│   ├── experiment_readout.md     # Full statistical readout & robustness addendum
│   └── ai_judgment_log.md        # Dated AI workflow, verification & mistake log
├── sql/
│   └── q01.sql ... q12.sql       # Standalone DuckDB queries (one per question)
├── src/
│   ├── config.py                 # Shared paths, timezone & window constants
│   ├── cleaning.py               # Reproducible cleaning pipeline
│   ├── economics.py              # Unit economics & store-night calendar builder
│   └── experiment.py             # Statistical tests, novelty, OLS, HTE
├── requirements.txt              # Pinned runtime dependencies (exact ==)
└── requirements-dev.txt          # Notebook & chart dev dependencies
```

---

## Reproduce Locally

```bash
git clone https://github.com/CH3MLON/zippto-night-owl-data-analysis.git
cd zippto-night-owl-data-analysis
pip install -r requirements.txt

python -m src.cleaning               # Raw CSVs -> data/clean/*.parquet + cleaning_log.csv
python -m src.economics              # Unit economics -> margin_by_order.parquet + store_nights.parquet
python -m src.experiment             # SRM, A/A balance, core effects, W1-W8 novelty, HC3 OLS, HTE
streamlit run app/streamlit_app.py   # Launch interactive dashboard locally
```

To verify any business question directly in DuckDB, run its standalone query in `sql/` (for example, `sql/q06.sql`, `sql/q07.sql`, or `sql/q12.sql`). Exact package versions are pinned in [`requirements.txt`](requirements.txt) (`duckdb==2.0.1`, `pandas==3.1.2`, `pyarrow==26.0.1`, `scipy==1.18.1`, `statsmodels==0.15.0`, `plotly==7.2.0`, `streamlit==1.68.0`).
