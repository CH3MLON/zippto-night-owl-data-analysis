# AI Judgment Log (M7)

A running record, written as the work happens, not reconstructed at the end.
Each entry answers three questions: **what did AI do**, **how did I verify it**, and **was it right?**

| Date | Where AI helped | How I verified it | Verdict |
|---|---|---|---|
| 21 Dec | Claude Code read the brief and profiled `orders.csv` to list the planted data issues | Re-ran the counts myself in pandas: 340,249 raw rows; 1,133 exact-duplicate rows vs 3,702 duplicated `order_id`s; 102,224 rows ending in `Z` | ✅ Counts matched |
| 21 Dec | AI's first instinct for duplicates was a plain `drop_duplicates()` | Printed the rows sharing an `order_id`: the same order appears once from `legacy_pos` in UTC and once from `app` in IST, often with a different city spelling. A full-row dedupe catches only 1,133 rows | ❌ **Wrong**. The fix: normalise timezone and city first, then dedupe on `order_id` |
| 21 Dec | Tech stack recommendation (DuckDB + pandas + Streamlit) | Checked against the spec's allowed dashboard tools (Power BI, Looker Studio, Metabase, Tableau Public, Streamlit) and the live-link uptime rule | ✅ Accepted, my decision |
| 22 Dec | Checked raw-data checksums, Python environment versions, and pinned `requirements.txt` before starting EDA | Verified SHA-256 hashes against `data/raw/README.md`, checked installed library versions (`pandas 3.1.2`, `duckdb 2.0.1`), and installed `matplotlib`/`seaborn` in dev deps | ✅ Caught unpinned major versions before deployment |
| 22 Dec | Assisted with exploratory profiling in `notebooks/00_eda.ipynb` (timestamps, duplicates, city strings, fees, refunds, A/A balance) | Inspected outputs, cross-tabs, and charts across all 10 sections; confirmed UTC/IST alignment (`5.73 → 0.28 pp`), `20,665` trailing-space city rows, `+6.0h` refund lag, `₹25` control night fee, `₹75` promo cap, and `56` operational nights (not `57`) | ✅ Surfaced 6 non-obvious data issues before writing cleaning code |
| 23 Dec | Simplified `notebooks/00_eda.ipynb` into smaller, clearer cells using straightforward pandas (`pd.crosstab`, flat variables) | Re-ran end-to-end (`0` errors, `0` warnings) and verified identical counts across all key checks (`102,224` UTC, `3,702`/`3,685` dups, `316,981` delivered, `10,005` refunds) | ✅ Cleaner notebook, easier to audit and explain |
| 23 Dec | Assisted in building `notebooks/01_cleaning.ipynb` (`Q10` dedupe-first rule chosen explicitly after reviewing the `17`-row `C_TEST_QA` overlap) | Ran all 30 cells (`9/9` checks `True`), inspected `cleaning_log.csv`, verified `340,249 − 3,702 − 900 − 10,005 = 325,642` (`316,981` delivered) and parent-inherited refund dates ending `2026-11-22` | ✅ Verified; caught `1,357` true night refunds vs `2,946` under raw refund clock |
| 23 Dec | Built post-cleaning audit notebook `notebooks/01b_post_clean_eda.ipynb` to verify saved Parquet files before Stage 02 | Confirmed DuckDB/pandas readback dtypes, raw-vs-clean stability (`±0.01 pp` city & promo shares), and 16 complete weeks ending `2026-11-22` | ✅ Clean outputs; surfaced `4.10%` night cancel rate (vs `2.49%` day), `2.72%` true night refund rate (vs `3.71%` raw clock), `₹100` smaller night AOV, and `12.51` vs `9.12 min` delivery times |
| 23 Dec | Translated Stage 01 cleaning into rerunnable `src/cleaning.py`, and built `src/economics.py` + `notebooks/02_unit_economics.ipynb` | Ran both CLI scripts (`cleaning.py` & `economics.py`), confirmed exact parity with notebook outputs, reconciled `896` store-nights (`₹20,60,800.00`) and waterfall sums to `₹0.000000`, and cross-checked `Q7` (`Hyderabad`) across all 3 refund formulas | ✅ Verified `Q6` (`−₹24.36` night / `+₹94.88` day) & `Q7` (`Hyderabad −₹54.67`); surfaced `38.8` break-even orders/store-night at full `₹25` fee |

## Where I chose NOT to use AI
- **Policy & analytical judgment calls:** Choosing the `Q10` duplicate-counting rule (`3,702` dedupe-first vs `3,685` drop-test-first) after weighing the `17`-row `C_TEST_QA` overlap, selecting the primary refund-accounting treatment (`22% × refund_amount`, with `100%` and `0%` sensitivity checks shown side-by-side), and choosing the charting stack & dependency-pinning approach.
- **Scoping & validation gates:** Deciding when to stop and run a dedicated post-cleaning disk audit (`01b_post_clean_eda.ipynb`) before starting unit economics, and enforcing strict stage-by-stage verification before advancing.
- **Final business call & repo ownership *(upcoming)*:** Running `git` commits/pushes directly from Stage 02 onward, and making the final **Go / No-Go / Conditional Pivot** recommendation in the CFO memo.

## The one clear AI mistake (for the report)
*(Pick the strongest example once the analysis is done. The dedupe entry above is the current candidate.)*
