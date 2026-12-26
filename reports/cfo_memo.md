# MEMORANDUM

**To:** Chief Financial Officer, Zippto  
**From:** Data Analytics  
**Date:** 26 December 2026  
**Subject:** Night-Owl Delivery (00:00 to 04:00 IST): **Pause Losing Cities and Fix Daytime Delivery First**  

---

## Decision: Conditional Pivot (Starting Monday, 28 December 2026)

Right now, Night-Owl loses money across the board while daytime orders are running late. Instead of keeping everything open or shutting all four cities at once, take three clear steps:

1. **Monday (Day 1): Cut the losses.** Turn off the ₹0 free-delivery promo everywhere. Pause Night-Owl in **Gurugram and Hyderabad**, and close **02:00 to 04:00 IST** where staffing or rent actually drops (if BLR/MUM's **₹2,300** lease is flat per night, keep them open until 04:00 during the test so those positive-margin orders help cover fixed rent). Move freed riders and budget back to **daytime operations** to fix our **66.58%** on-time rate.
2. **Days 1 to 28: Test Bengaluru and Mumbai.** Run a 4-week test from **22:00 to 02:00 IST** (or to 04:00 if rent is flat) at the full **₹25 delivery fee**.* Count real net profit, including rider pay on cancelled orders and actual dark-store rent savings.
3. **Day 29: Stop if it still loses money.** If Bengaluru and Mumbai are not at least breaking even (**₹0** after all costs) by Day 28, close them on Day 29 and move the remaining riders back to Day.

*Window note: In the dataset, **22:00 to 23:59** counts as Day and **00:00 to 01:59** is the core Night-Owl window we keep. **Q6 baseline:** under the literal `cost_sheet.json` formula, Night is **−₹21.52/order** and Day is **+₹97.17/order** (under M2 Opt B, deducting 22% of refunds: **−₹24.36** vs **+₹94.88**).*

---

## Three Pieces of Evidence (From Verified DuckDB SQL)

### 1. Day Needs the Riders More Than Night (`Q5`)
- **Day on-time delivery: `66.58%`** (`96,136 / 144,383` orders, **10-min SLA**) vs **Night: `80.31%`** (`23,566 / 29,343` orders, **15-min SLA**).
- Night only looks better because it gets 5 extra minutes per trip. One in three Day orders arrives late, putting our profitable core (**+₹97.17**/order literal) at risk.

### 2. Two Cities Cause Most of the Loss (`Q7`)
- **Hyderabad loses `−₹52.14`/night order** (`−₹54.67` Opt B) and **Gurugram loses `−₹50.65`** (`−₹53.49` Opt B), while **Mumbai is `−₹9.41`** (`−₹12.34` Opt B) and **Bengaluru is `−₹1.77`** (`−₹4.69` Opt B) *(literal `cost_sheet.json`, post-launch)*.
- Under the full ₹25 fee (Control), all four cities make almost the same before-rent margin (**`₹61–₹63`** literal; **`₹58–₹61`** Opt B). Fewer orders per store, not lower willingness to pay, explains why HYD and GUR lose so much.

### 3. Free Delivery Did Not Create Lasting Demand (`Q12`)
- The ₹0 promo lifted night orders from **`0.650129`** to **`0.746706`** per assigned user (**`+14.85%`** average over 8 weeks, `p = 1.66e-10`).
- Week by week, that lift dropped from **`+36.57%` in Week 1** to **`−0.03%` in Week 8** (`p = 0.994`, `95% CI [−7.5%, +7.5%]`, `MDE = 10.68%`). Waiving ₹25 cost **`−₹12.48/user`** literal (**`−₹12.73/user`** Opt B, `p = 7.31e-54`; **`−₹7.75/user`** total Opt B, `q = 0.025`). Because **83.26%** of Control users already reordered while paying ₹25 (**85.72%** overall, `Q8`), ending the promo saves cash right away.

---

## Key Risks & What We Will Do

| Risk | Why It Matters | What We Will Do |
|---|---|---|
| **Cancelled-order rider pay is missing** | `cost_sheet.json` does not charge rider pay on cancelled orders (**4.10%** night vs **2.49%** day), so actual night losses are slightly worse. | Add per-cancel rider pay to the BLR/MUM scorecard so the ₹0 target reflects real costs. |
| **Store rent may be fixed per night** | `02:00` to `03:59` carries **28.2%** of night orders. If the **₹2,300** lease is flat, closing at 2 AM drops BLR (~45/night) to ~32/night, below the 38.9 break-even line. | Check lease terms with Ops before Monday. Close 02:00 to 04:00 only where costs drop; otherwise keep BLR/MUM open until 04:00 during the test. |
| **Some users may leave when ₹0 ends** | Half of users only saw free night delivery during these 8 weeks, and we do not have 6 to 12 month churn data. | **83.26%** of Control users still reordered at ₹25, which gives us a solid baseline. Watch BLR/MUM repeat rate weekly. |
| **Shared riders & Week 8 precision** | Shared riders and stores affect both test groups (`SUTVA`), and Week 8's `MDE` (`10.68%`) cannot rule out small lifts under ~11%. | Split Day and Night rider shifts during the test. If BLR/MUM is still below ₹0 on Day 28, shut it down on Day 29. |

**Takeaway:** Monday's cut stops paying ₹25 subsidies to loyal shoppers who already reorder and puts riders back where profits are made today. The 4-week test in Bengaluru and Mumbai caps our risk and lets actual net profit decide what happens next.

*Data source: 16-week cleaned Zippto dataset (`316,981` delivered orders, `173,726` post-launch, `42,000` assigned users). Full methodology, SQL queries, and sensitivity tables are in `reports/report.pdf` and `reports/answers.md`.*
