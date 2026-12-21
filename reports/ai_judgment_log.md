# AI Judgment Log (M7)

A running record, written as the work happens, not reconstructed at the end.
Each entry answers three questions: **what did AI do**, **how did I verify it**, and **was it right?**

| Date | Where AI helped | How I verified it | Verdict |
|---|---|---|---|
| 21 Dec | Claude Code read the brief and profiled `orders.csv` to list the planted data issues | Re-ran the counts myself in pandas: 340,249 raw rows; 1,133 exact-duplicate rows vs 3,702 duplicated `order_id`s; 102,224 rows ending in `Z` | ✅ Counts matched |
| 21 Dec | AI's first instinct for duplicates was a plain `drop_duplicates()` | Printed the rows sharing an `order_id`: the same order appears once from `legacy_pos` in UTC and once from `app` in IST, often with a different city spelling. A full-row dedupe catches only 1,133 rows | ❌ **Wrong**. The fix: normalise timezone and city first, then dedupe on `order_id` |
| 21 Dec | Tech stack recommendation (DuckDB + pandas + Streamlit) | Checked against the spec's allowed dashboard tools (Power BI, Looker Studio, Metabase, Tableau Public, Streamlit) and the live-link uptime rule | ✅ Accepted, my decision |

## Where I chose NOT to use AI
- *(fill in: e.g. the final Go / No-Go call in the CFO memo)*

## The one clear AI mistake (for the report)
*(Pick the strongest example once the analysis is done. The dedupe entry above is the current candidate.)*
