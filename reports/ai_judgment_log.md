# AI Judgment Log (M7)

A running record, written as the work happens, not reconstructed at the end.
Each entry answers three questions: **what did AI do**, **how did I verify it**, and **was it right?**

| Date | Where AI helped | How I verified it | Verdict |
|---|---|---|---|
| 21 Dec | Claude Code read the brief and profiled `orders.csv` to list the planted data issues | Re-ran the counts myself in pandas: 340,249 raw rows; 1,133 exact-duplicate rows vs 3,702 duplicated `order_id`s; 102,224 rows ending in `Z` | ✅ Counts matched |
| 21 Dec | AI's first instinct for duplicates was a plain `drop_duplicates()` | Printed the rows sharing an `order_id`: the same order appears once from `legacy_pos` in UTC and once from `app` in IST, often with a different city spelling. A full-row dedupe catches only 1,133 rows | ❌ **Wrong**. The fix: normalise timezone and city first, then dedupe on `order_id` |
| 21 Dec | Tech stack recommendation (DuckDB + pandas + Streamlit) | Checked against the spec's allowed dashboard tools (Power BI, Looker Studio, Metabase, Tableau Public, Streamlit) and the live-link uptime rule | ✅ Accepted, my decision |
| 22 Dec | Full workspace, rules, environment, and reference-book skill audit before starting `00_eda.ipynb` | Verified SHA-256 checksums of all 7 files in `data/raw/` match `raw_data/` and `data/raw/README.md`, ran `_tools/links.py` (0 broken), confirmed `.venv` library versions and git commit date (`2026-12-21`) | ✅ Ready; flagged pandas 3.1.2 / unpinned `requirements.txt` and missing `matplotlib`/`seaborn`/`pytz` before coding |
| 22 Dec | Built and executed read-only 10-section `notebooks/00_eda.ipynb` (Matplotlib/Seaborn) and pinned exact versions in `requirements.txt` & `requirements-dev.txt` | Re-executed all 30 cells top-to-bottom (`0` errors, `6` embedded figures) and cross-checked every output line against findings table | ✅ Uncovered 6 non-obvious traps missed in initial notes: trailing spaces in `bengaluru `/`hyderabad ` (`20,665` rows), `C_TEST_QA` containing `17` duplicate pairs (`Q10`: `3,702` vs `3,685`), exact `+6.0h` refund lag creating a phantom `23 Nov` 57th night, `₹25` control night delivery fee, `₹75` promo cap, and a `+1.05 pp` pre-launch conversion gap to test in Stage 04 |
| 23 Dec | Refactored `notebooks/00_eda.ipynb` into 59 smaller, readable single-question cells (flat pandas, `pd.crosstab`, `ax.bar_label`, short observation notes) | Re-executed end-to-end (`59` cells, `0` errors, `0` warnings, `6` images) and spot-checked key numbers (`102,224` UTC, `20,665 → 0` spaces, `3,702`/`3,685`, `316,981` delivered, `10,005` refunds/`6.0h` lag, `56` nights/`0` empty) | ✅ Identical analytical results, dramatically easier to read and walk through live |

## Where I chose NOT to use AI
- *(fill in: e.g. the final Go / No-Go call in the CFO memo)*

## The one clear AI mistake (for the report)
*(Pick the strongest example once the analysis is done. The dedupe entry above is the current candidate.)*
