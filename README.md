# Zippto Night-Owl: Is Midnight Delivery Worth It?

**3-line summary**
1. Cleaned 16 weeks of Zippto grocery data (`340,249` raw rows to `316,981` delivered orders, fixing mixed UTC/IST timestamps, cross-system duplicates, city spellings, test orders, and lagged refunds) with `12/12` DuckDB SQL vs. pandas parity.
2. Found Night-Owl loses money under every refund rule (`−₹21.52` literal `cost_sheet.json` / `−₹24.36` refund-adjusted Opt B vs. `+₹97.17` / `+₹94.88` Day), driven by Gurugram and Hyderabad density gaps, while the `₹0` free-delivery lift decayed from `+36.6%` (W1) to `−0.03%` (W8, `p = 0.994`).
3. Built a live Streamlit dashboard and recommended a **Conditional Pivot**: stop `₹0` delivery, pause GUR/HYD, and close `02:00` to `04:00` IST where costs drop (keep BLR/MUM open until `04:00` if lease is flat) to help Day's `66.58%` SLA, plus a 28-day full-`₹25` BLR/MUM test with a Day-29 stop rule.

**Live dashboard:** [Zippto Night-Owl Dashboard (Streamlit)](https://zippto-night-owl-data-analysis-ltzqpc9hacgmfe5nobenj3.streamlit.app/)  ·  **Report:** [`reports/report.pdf`](reports/report.pdf)  ·  **CFO Memo:** [`reports/cfo_memo.pdf`](reports/cfo_memo.pdf)

---

## Key Answers at a Glance (`Q1–Q12`)

Full methodology footnotes and standalone DuckDB queries live in [`reports/answers.md`](reports/answers.md) and [`sql/`](sql/).

| # | Metric | Answer |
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

## Stack
Python 3.11+ · **DuckDB** (SQL directly on CSV/Parquet files) · pandas · PyArrow · SciPy / statsmodels · Plotly · **Streamlit** (dashboard). Exact pinned versions in [`requirements.txt`](requirements.txt).

## Repository Layout
| Path | Contents |
|---|---|
| `data/raw/` | Original CSVs, untouched (SHA-256 checksums in `data/raw/README.md`) |
| `data/clean/` | Cleaned Parquet outputs & `cleaning_log.csv` |
| `src/` | Reproducible scripts: `cleaning.py`, `economics.py`, `experiment.py`, `config.py` |
| `sql/` | One standalone DuckDB query per question (`q01.sql` to `q12.sql`) |
| `notebooks/` | Walkthrough notebooks (`00_eda` through `04_experiment`, plus post-clean audit `01b`) |
| `app/` | Memory-optimized Streamlit dashboard (`streamlit_app.py`, `0.65 GB` peak local RAM) |
| `reports/` | `report.pdf` (8 pages), `cfo_memo.pdf` & `.md` (1 page), `answers.md`, `experiment_readout.md`, `ai_judgment_log.md` |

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

To verify any business question directly in DuckDB, run the corresponding query file inside `sql/` (for example, `sql/q06.sql` or `sql/q12.sql`).
