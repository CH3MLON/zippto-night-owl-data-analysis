# Zippto Night-Owl — Exact Answers to Q1–Q12 (M3)

Every answer below is produced by its standalone **DuckDB** query (`sql/qNN.sql`) against the cleaned Parquet outputs and independently recomputed in **pandas** inside [`notebooks/03_questions.ipynb`](../notebooks/03_questions.ipynb) — **`12 / 12` exact match**.

*Definitions:* **"Since launch"** = `is_post_launch = TRUE` (`>= 2026-09-28 00:00:00 IST`). Unless noted otherwise, metrics cover cleaned `DELIVERED` orders (`2026-08-03` → `2026-11-22`, 16 full Monday–Sunday weeks).

| # | Question | Exact Answer | Query File |
|---|---|---|---|
| **Q1** | How many delivered orders are there after cleaning (all 16 weeks)? | **`316,981`** | [`sql/q01.sql`](../sql/q01.sql) |
| **Q2** | Net GMV (GMV minus refunds) by city since launch, ranked. | 1. **Bengaluru:** `₹32,123,771.74` (`₹3.21 Cr`)<br>2. **Mumbai:** `₹29,164,027.49` (`₹2.92 Cr`)<br>3. **Gurugram:** `₹17,017,372.66` (`₹1.70 Cr`)<br>4. **Hyderabad:** `₹16,815,852.52` (`₹1.68 Cr`) | [`sql/q02.sql`](../sql/q02.sql) |
| **Q3** | Share of orders since launch that are night orders (%). | **`16.89%`** (`16.8904%`; `29,343 / 173,726`) | [`sql/q03.sql`](../sql/q03.sql) |
| **Q4** | Average order value (GMV) of night and day orders since launch. | **Night:** `₹475.08` *(med `₹429.37`)*<br>**Day:** `₹575.30` *(med `₹519.79`)* | [`sql/q04.sql`](../sql/q04.sql) |
| **Q5** | On-time % (delivered within promised minutes) for night and day since launch. | **Night:** **`80.31%`** *(`23,566 / 29,343`, 15m SLA)*<br>**Day:** **`66.58%`** *(`96,136 / 144,383`, 10m SLA)* | [`sql/q05.sql`](../sql/q05.sql) |
| **Q6** | Contribution margin per order for night and day since launch *(incl. all 896 store-nights, 0 empty)*. | **Night:** **`−₹21.52`** · **Day:** **`+₹97.17`** *(literal `cost_sheet.json`)*<br>*Refund-adjusted M2 (`22% × refund`):* Night `−₹24.36` · Day `+₹94.88` | [`sql/q06.sql`](../sql/q06.sql) |
| **Q7** | Which city has the most negative contribution margin per night order? | **`Hyderabad`** (**`−₹52.14`** literal / **`−₹54.67`** M2 Opt B / **`−₹63.64`** Opt A) | [`sql/q07.sql`](../sql/q07.sql) |
| **Q8** | Night repeat rate: of customers with a night order since launch, what % placed 2 or more? | **`85.72%`** (`7,687 / 8,968` night customers) | [`sql/q08.sql`](../sql/q08.sql) |
| **Q9** | Refund rate (refunded GMV as % of GMV) for night and day since launch. | **Night:** **`2.72%`** (`2.7188%`; `₹378,998.28 / ₹13,940,154.26`)<br>**Day:** **`1.81%`** (`1.8104%`; `₹1,503,782.75 / ₹83,063,651.18`) | [`sql/q09.sql`](../sql/q09.sql) |
| **Q10** | How many duplicate order rows did you remove? | **`3,702`** *(Option A: dedupe-first)* | [`sql/q10.sql`](../sql/q10.sql) |
| **Q11** | How many raw rows have timestamps in UTC? | **`102,224`** | [`sql/q11.sql`](../sql/q11.sql) |
| **Q12** | Experiment: night orders per assigned user (`free_delivery` vs `control`) since launch, and % lift. | **`free_delivery`:** **`0.746706`** (`15,754 / 21,098`)<br>**`control`:** **`0.650129`** (`13,589 / 20,902`)<br>**Lift:** **`+14.85%`** | [`sql/q12.sql`](../sql/q12.sql) |

---

## Methodology Footnotes
- **Q6 refund accounting rule & sensitivity:** Primary leads with the **literal `cost_sheet.json` and `Q6` formula** (`Net Revenue = 22% × (GMV − discount) + delivery_fee`, no refund deduction), giving Night = **`−₹21.52`**, Day = **`+₹97.17`**. For **M2 refund-adjusted unit economics** (`Option B: 22% × refund_amount` deducted, reflecting supplier COGS recovery), Night = **`−₹24.36`**, Day = **`+₹94.88`**. Under conservative **Option A** (`100% × refund_amount` absorbed by Zippto), Night = **`−₹34.44`**, Day = **`+₹86.76`**. Night loses money under every rule. Store-night calendar covers `16` night-enabled stores × `56` operational nights (`2026-09-28` → `2026-11-22` = `896` store-nights, `0` empty; `2026-11-23` contains only `36` `+6h` refund rows).
- **Q7 full city ranking (literal `0%` / M2 Opt B `22%` / Opt A `100%`):** Hyderabad `−₹52.14` / `−₹54.67` / `−₹63.64` · Gurugram `−₹50.65` / `−₹53.49` / `−₹63.53` · Mumbai `−₹9.41` / `−₹12.34` / `−₹22.73` · Bengaluru `−₹1.77` / `−₹4.69` / `−₹15.06`.
- **Q9 timestamp rule:** Refunds inherit their **parent order's** IST window (`+6.0h` posting lag corrected in Stage 01). Using the raw refund clock would falsely inflate night refund rate to `3.71%`.
- **Q10 order-of-operations:** Primary reports **`3,702`** (dedupe `order_id` after UTC/city normalization, then drop `900` unique `C_TEST_QA` IDs — matches `1.1000%` of `336,547` unique IDs). Dropping `917` test rows first reports **`3,685`** (`17` duplicate pairs live inside `C_TEST_QA`); final cleaned dataset is **`335,647`** rows (`316,981` `DELIVERED`) either way.
- **Q12 denominator:** All **`42,000` assigned users** (incl. `1,598` customers with zero cleaned orders). Statistical significance, CIs, SRM, A/A balance, novelty decay, and threats to validity are evaluated in Stage 04.
