# MEMORANDUM

**To:** Chief Financial Officer, Zippto  
**From:** Data Analytics  
**Date:** 26 December 2026  
**Subject:** Night-Owl Delivery (00:00 to 04:00 IST): **Conditional Pivot to Protect Daytime SLA**  

---

## Decision: Conditional Pivot (Effective Monday, 28 December 2026)

**Do not keep Night-Owl running as designed, and do not shut down the core cities blindly.** Stop the cash bleed immediately, redirect freed capacity to our daytime profit engine, and run one strict 4-week prove-it test:

1. **Monday (Day 1): Stop the bleed.** End the ₹0 free-delivery promo everywhere, pause Night-Owl in **Gurugram and Hyderabad**, and shut down the **02:00 to 04:00 IST** window across all 4 cities. Reallocate those freed riders and operating budget directly to **daytime operations** to rescue our **66.58%** on-time SLA.
2. **Days 1 to 28: Run a controlled test in Bengaluru and Mumbai.** Operate a **22:00 to 02:00 IST** late-evening block (note: in the dataset, **22:00 to 23:59** is daytime and **00:00 to 01:59** is the retained Night-Owl window) at the **full ₹25 delivery fee**. Measure fully loaded margin, explicitly adding cancellation rider costs and actual dark-store lease savings.
3. **Day 29: Hard gate.** If Bengaluru and Mumbai do not reach at least **₹0 contribution margin** (fully loaded) by Day 28, exit Night-Owl completely on Day 29 and move the remaining fleet back to Day.

*(Baseline context from Q6: literal `cost_sheet.json` margin is **−₹21.52/night order** vs **+₹97.17/day order**. Under M2 refund-adjusted Opt B at 22% of refund, it is **−₹24.36** vs **+₹94.88**. Every refund rule confirms Night loses money today.)*

---

## Three Pieces of Evidence (From Verified SQL Outputs)

### 1. Day Needs the Riders More Than Night (`Q5`)
- **Day on-time %: `66.58%`** (`96,136 / 144,383` orders, **10-min SLA**) vs **Night on-time %: `80.31%`** (`23,566 / 29,343` orders, **15-min SLA**).
- Night only looks "more reliable" because its SLA clock is 50% looser (15 min vs 10 min). One in three daytime orders misses its promise, putting our profitable core (`+₹97.17` literal / `+₹94.88` Opt B per order) at risk. Moving freed night riders back to Day protects real revenue immediately.

### 2. Two Cities Drive Almost All of the Loss (`Q7`)
- **Hyderabad: `−₹52.14`/night order** (`−₹54.67` Opt B) and **Gurugram: `−₹50.65`** (`−₹53.49` Opt B) versus **Mumbai: `−₹9.41`** (`−₹12.34` Opt B) and **Bengaluru: `−₹1.77`** (`−₹4.69` Opt B) *(literal `cost_sheet.json`, post-launch)*.
- Every city earns **`+₹61` to `+₹63`** literal (`+₹58` to `+₹61` Opt B) in variable margin per night order under the full ₹25 fee (Control arm). Order density, not willingness to pay, separates the tiers. Pausing HYD and GUR stops the deepest bleeding immediately while keeping Bengaluru (already near break-even despite half its users paying ₹0) and Mumbai alive for the 4-week test.

### 3. The Free-Delivery Lift Was Temporary Novelty (`Q12`)
- **`free_delivery`: `0.746706`** vs **`control`: `0.650129`** night orders per assigned user (**`+14.85%`** 8-week average lift, `p = 1.66e-10`).
- **Stage 04 decay check:** Lift fell from **`+36.57%` in Week 1** to **`−0.03%` in Week 8** (`p = 0.994`, `95% CI [−7.5%, +7.5%]`, `80% MDE = 10.68%`). Waiving ₹25 destroyed **`−₹12.48/user`** literal (**`−₹12.73/user` Opt B**, `p = 7.31e-54`) in night variable profit and **`−₹7.75/user`** Opt B in total variable profit (`p = 0.014`, `BH-FDR q = 0.025`; HC3 adjusted **`−₹6.80/user`**). Because **83.26%** of Control adopters already repeat at ₹25 (`85.72%` overall, `Q8`), ending ₹0 delivery saves cash without sacrificing durable organic demand.

---

## Key Risks & Mitigations

| Risk | Why It Matters | Concrete Mitigation |
|---|---|---|
| **Unpriced cancellation cost** | `cost_sheet.json` omits rider cost on cancelled orders (`4.10%` night cancel rate vs `2.49%` day), so true night loss is slightly worse than reported. | Add per-cancel rider payout to the Day 1 to 28 P&L scorecard so BLR/MUM must clear a true ₹0 bar. |
| **Sticky dark-store lease** | Closing at 02:00 IST cuts orders, but if the `₹2,300` store-night lease is flat, rent savings may be ₹0. | Confirm lease flexibility with Ops before Week 1; track **actual invoiced rent** during the 4-week test. |
| **Churn when ₹0 fee ends** | Half of users only experienced ₹0 night delivery over 8 weeks; no 6 to 12 month churn data exists. | Anchor on Control's **83.26%** repeat rate at ₹25; message transparently and monitor weekly repeat rate in BLR/MUM. |
| **Shared-rider & precision limits** | Shared riders/stores (`SUTVA`) and an 8-week horizon mean small steady-state effects (`<10.7%` MDE at W8) cannot be ruled out. | Separate Day and Night shift rosters during the test; enforce the hard **Day-29 auto-kill trigger** if margin stays below ₹0. |

**Bottom line:** Monday's cut stops subsidizing "sure things" and defends Zippto's `+₹97.17` daytime core. The 4-week Bengaluru/Mumbai gate lets data, not hope, decide Night-Owl's future.

*Data source: 16-week cleaned Zippto dataset (`316,981` delivered orders, `173,726` post-launch, `42,000` assigned users). Full methodology, SQL queries, and sensitivity tables are in `reports/report.pdf` and `reports/answers.md`.*
