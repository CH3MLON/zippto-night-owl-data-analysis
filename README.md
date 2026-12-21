# Zippto Night-Owl — Is midnight delivery worth it?

**3-line summary** *(fill in before submission)*
1. TODO
2. TODO
3. TODO

**Live dashboard:** TODO (Streamlit Community Cloud)  ·  **Report:** [`reports/report.pdf`](reports/) *(TODO)*

---

## The question
Zippto opened 16 dark stores from 00:00 to 04:00 IST across 4 cities on 28 Sep 2026, and waived the delivery fee for a random 50% of users.
The CFO says night orders lose money. Growth says they build loyal customers.
This repo cleans 16 weeks of order data, builds a per-order margin waterfall, reads out the A/B test, and makes a Go / No-Go / Conditional call.

## Stack
Python 3.11+ · **DuckDB** (SQL directly on the CSV/Parquet files) · pandas · SciPy / statsmodels · Plotly · **Streamlit** (dashboard)

## Layout
| Path | What |
|---|---|
| `data/raw/` | The original CSVs, unchanged (checksums in `data/raw/README.md`) |
| `data/clean/` | Cleaned Parquet files that every other step reads |
| `src/` | Cleaning, unit economics and experiment code |
| `sql/` | One query per business question (`q01.sql` … `q12.sql`) |
| `notebooks/` | Walk-through notebooks, one per module |
| `app/` | Streamlit dashboard |
| `reports/` | Report, CFO memo, AI judgment log |

## Run it
```bash
pip install -r requirements.txt
# cleaning, analysis and dashboard commands are added here as they are built
streamlit run app/streamlit_app.py
```
