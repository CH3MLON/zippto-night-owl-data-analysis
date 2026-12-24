# Stage 04 — Experiment Readout: Free Delivery vs. Control (M4 · Q12)

> **Executive headline:** Over 8 weeks (`2026-09-28 → 2026-11-22`), waiving the `₹25` night delivery fee lifted average night orders per assigned user by **`+14.85%`** (`0.6501` → `0.7467`, `p = 1.66e-10`) — **but the lift was temporary launch novelty that decayed from `+36.6%` (`W1`) to `−0.03%` (`W8`, `p = 0.994`, `95% CI [−7.5%, +7.5%]`, `MDE = 10.7%`)**, while **destroying `−₹12.73/user` in night variable profit (`−33.1%`, `p = 7.31e-54`) and `−₹7.75/user` in total variable profit (`p = 0.014`, `BH-FDR q = 0.025`).**

*Pre-specified significance threshold:* two-sided `α = 0.05`. Denominator for user metrics: **all `42,000` assigned users** (`free_delivery = 21,098`, `control = 20,902`), including the `1,598` users with zero cleaned orders.

---

## 1. Randomization & Pre-Launch A/A Checks (`3 Aug – 27 Sep 2026`)

| Check | Result | `p`-value | Verdict |
|---|---|---|---|
| **SRM** (`21,098` vs `20,902`) | `χ² = 0.9147` (`50.23% / 49.77%`) | `0.3389` | ✅ Pass |
| **City mix** (`group × city`) | `χ² = 2.4062` | `0.4925` | ✅ Pass |
| **Signup date** (Mann-Whitney U) | Median `2026-01-17` vs `2026-01-14` | `0.0089` | ⚠️ Slight imbalance (3 days) |
| **Pre-launch conversion** | `86.82%` vs `85.77%` (`+1.05 pp`) | `0.0017` | ⚠️ Slight imbalance — adjusted below |
| **Pre-launch orders / user** | `3.4076` vs `3.4141` (`−0.0065`) | `0.8257` | ✅ Pass |
| **Pre-launch GMV / user** | `₹1,961.78` vs `₹1,972.91` (`−₹11.13`) | `0.5337` | ✅ Pass |
| **Pre-launch CM (Opt B) / user** | `₹323.37` vs `₹325.97` (`−₹2.60`) | `0.3934` | ✅ Pass |
| **Pre-launch AOV** (order-level) | `₹575.71` vs `₹577.87` (`−₹2.16`) | `0.1381` | ✅ Pass |
| **Pre-launch 22–23h orders / user** | `0.3430` vs `0.3483` (`−0.0053`) | `0.3940` | ✅ Pass |

---

## 2. Core Post-Launch Treatment Effects (`α = 0.05`)

| Scope | Metric | `control` (`₹25`) | `free_delivery` (`₹0`) | Diff (`T − C`) | 95% CI | Lift | `p`-value | Sig? |
|---|---|---:|---:|---:|---|---:|---:|:---:|
| Night | Conversion (`≥1` night order) | `21.18%` | `21.53%` | `+0.35 pp` | `[−0.43, +1.14 pp]` | `+1.67%` | `0.377` | No |
| **Night** | **Orders / assigned user (`Q12`)** | **`0.650129`** | **`0.746706`** | **`+0.0966`** | **`[+0.0670, +0.1262]`** | **`+14.85%`** | **`1.66e-10`** | **Yes** |
| Night | Repeat rate (`≥2`, adopters) | `83.26%` | `88.11%` | `+4.85 pp` | `[+3.41, +6.30 pp]` | `+5.83%` | `5.15e-11` | Yes |
| Night | AOV (order-level) | `₹474.54` | `₹475.54` | `+₹0.99` | `[−₹4.19, +₹6.18]` | `+0.21%` | `0.707` | No |
| Night | AOV (user-mean cluster check) | `₹474.34` | `₹473.89` | `−₹0.45` | `[−₹6.45, +₹5.56]` | `−0.09%` | `0.884` | No |
| **Night** | **Variable CM / user (Opt B, pre-rent)** | **`₹38.44`** | **`₹25.71`** | **`−₹12.73`** | **`[−₹14.35, −₹11.12]`** | **`−33.13%`** | **`7.31e-54`** | **Yes** |
| Night | Variable CM / user (Opt A, 100% ref) | `₹31.86` | `₹18.22` | `−₹13.64` | `[−₹15.38, −₹11.90]` | `−42.82%` | `3.45e-53` | Yes |
| Night | Loaded CM / user (Opt B, post-rent) | `−₹7.26` | `−₹26.69` | **`−₹19.43`** | `[−₹20.81, −₹18.05]` | *(neg. base)* | `5.10e-166` | Yes |
| Night | Loaded CM / user (Opt A, post-rent) | `−₹13.84` | `−₹34.18` | **`−₹20.34`** | `[−₹22.23, −₹18.45]` | *(neg. base)* | `4.10e-98` | Yes |
| Total | Conversion (any order) | `89.46%` | `89.50%` | `+0.04 pp` | `[−0.55, +0.63 pp]` | `+0.05%` | `0.891` | No |
| Total | Orders / assigned user | `4.0714` | `4.2006` | `+0.1292` | `[+0.0635, +0.1949]` | `+3.17%` | `1.15e-04` | Yes |
| Day | Orders / assigned user | `3.4213` | `3.4539` | `+0.0326` | `[−0.0260, +0.0912]` | `+0.95%` | `0.275` | No |
| Total | AOV (order-level) | `₹558.15` | `₹558.59` | `+₹0.44` | `[−₹2.08, +₹2.96]` | `+0.08%` | `0.732` | No |
| **Total** | **Variable CM / user (Opt B, pre-rent)** | **`₹362.12`** | **`₹354.37`** | **`−₹7.75`** | **`[−₹13.93, −₹1.57]`** | **`−2.14%`** | **`0.0140`** | **Yes** |
| Total | Loaded CM / user (Opt B, post-rent) | `₹316.41` | `₹301.97` | `−₹14.45` | `[−₹20.58, −₹8.31]` | `−4.57%` | `3.90e-06` | Yes |
| Total | Loaded CM / user (Opt A, post-rent) | `₹281.96` | `₹266.49` | `−₹15.47` | `[−₹21.77, −₹9.17]` | `−5.49%` | `1.49e-06` | Yes |

*Pre-period adjusted OLS (HC3 robust SEs, controlling for `pre_orders`, `pre_conv`, and `city`):*
- **Night orders / user:** `coef = +0.0966` (`SE = 0.0151`, `p = 1.68e-10`)
- **Total orders / user:** `coef = +0.1332` (`SE = 0.0276`, `p = 1.36e-06`)
- **Total variable CM / user (Opt B):** `coef = −₹6.80` (`SE = ₹2.67`, `p = 0.0109`)

---

## 3. Week-by-Week Novelty Decay (`W1` → `W8`)

| Week | `control` | `free_delivery` | Diff | 95% CI | **% Lift** | `p`-value |
|---|---:|---:|---:|---|---:|---:|
| **W1** | `0.0794` | `0.1084` | `+0.0290` | `[+0.0222, +0.0358]` | **`+36.57%`** | `5.61e-17` |
| **W2** | `0.0789` | `0.1003` | `+0.0214` | `[+0.0149, +0.0280]` | **`+27.19%`** | `1.31e-10` |
| **W3** | `0.0851` | `0.0954` | `+0.0103` | `[+0.0037, +0.0169]` | `+12.05%` | `0.0023` |
| **W4** | `0.0790` | `0.0904` | `+0.0114` | `[+0.0051, +0.0177]` | `+14.42%` | `0.0004` |
| **W5** | `0.0801` | `0.0883` | `+0.0082` | `[+0.0019, +0.0145]` | `+10.19%` | `0.0112` |
| **W6** | `0.0815` | `0.0917` | `+0.0102` | `[+0.0038, +0.0166]` | `+12.51%` | `0.0017` |
| **W7** | `0.0819` | `0.0880` | `+0.0061` | `[−0.0003, +0.0125]` | **`+7.47%`** *(n.s.)* | `0.0620` |
| **W8** | `0.0843` | `0.0842` | `−0.0000` | `[−0.0063, +0.0063]` | **`−0.03%`** *(n.s.)* | **`0.9940`** |

The `free_delivery` boost decayed from **`+36.6%` in Week 1 to `−0.03%` in Week 8 (`p = 0.994`, `95% CI [−7.5%, +7.5%]`, `80% MDE = 10.68%`)**, while Control held steady (`0.079 → 0.084`). *Precision note:* Week 8 is statistically indistinguishable from zero and rules out any large steady-state lift above ~10.7%, failing to recover a `−₹25` fee subsidy.

---

## 4. Why Could This Result Be Misleading? (Threats to Validity)

1. **Novelty decay (proven above):** Treating the 8-week average **`+14.85%` (`Q12`)** as a permanent steady-state lift would severely overstate ongoing demand from free delivery.
2. **Pre-launch A/A imbalance:** `free_delivery` started with `+1.05 pp` higher pre-launch conversion (`p = 0.0017`) and slightly later signup dates (`p = 0.0089`). Pre-period adjusted HC3 OLS confirms every core directional finding holds (`+0.0966` night orders, `−₹6.80` total var CM/user).
3. **Cannibalization (`22:00–23:59`):** No aggregate user-level cannibalization (`post 22–23h`: `p = 0.555`; DiD delta: `p = 0.271`). Among night adopters specifically, Treatment had `+0.041` higher late-eve change (`p = 0.022`) — interpret cautiously because night adoption is a post-treatment subgroup (selection bias).
4. **Shared-rider & store interference (`SUTVA`):** Both arms share the same **`16` night stores and `240` riders**. Surge demand from `free_delivery` users can slow deliveries (`12.51` min night avg) and elevate cancellations (`4.10%` vs `2.49%` day) for Control users.
5. **8-week horizon & subsidy leakage:** 56 nights cannot observe 6–12 month LTV or churn if `₹25` returns. Also, **83% of night adopters (`83.26%` repeat!) reorder even when paying `₹25`** — meaning blanket `₹0` delivery mostly subsidizes **"sure things."**
6. **Fixed-store-cost dilution:** Loaded CM/user is reported alongside **variable CM/user** (pre-rent) because shared `₹2,300` store-nights shouldn't mask the direct cash impact of waiving `₹25`.

---

## 5. Reconciliation Check (`Q12`)
- **`reports/answers.md` `Q12`:** `free_delivery = 0.746706` · `control = 0.650129` · `lift = +14.85%`
- **`src/experiment.py` / `04_experiment.ipynb` `Q12`:** `free_delivery = 0.746706` · `control = 0.650129` · `lift = +14.85%` — **EXACT MATCH.**

---

## 6. Robustness Addendum: City HTE, Multiple Testing, Power & Cross-Engine Parity

### 6A. City-Level Treatment Effects (`group × city`)
No hidden city winner exists — `free_delivery` destroyed night variable profit in **all 4 cities** (`p < 5e-08`), and Week 8 lift was statistically flat in every city (`p > 0.15`).

| City | Users | Control `ord/u` | Free Del `ord/u` | Lift | Control Repeat | Night Var CM/u Diff | `p`-value (Var CM) | Control `₹25` Var CM/ord | W8 Lift (`p`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Bengaluru** | `14,374` | `0.6646` | `0.7359` | `+10.74%` | `83.00%` | **`−₹12.94`** | `3.82e-20` | `₹58.82` | `−8.84%` (`0.159`) |
| **Mumbai** | `12,641` | `0.6503` | `0.7681` | `+18.12%` | `84.07%` | **`−₹12.55`** | `4.55e-17` | `₹58.96` | `+4.66%` (`0.504`) |
| **Gurugram** | `7,527` | `0.6280` | `0.7654` | `+21.88%` | `83.72%` | **`−₹10.58`** | `4.61e-08` | `₹58.06` | `+6.22%` (`0.506`) |
| **Hyderabad** | `7,458` | `0.6449` | `0.7124` | `+10.47%` | `81.96%` | **`−₹14.85`** | `7.77e-14` | `₹61.10` | `+3.94%` (`0.672`) |

- **Interaction Wald tests (`treat × city`, HC3 OLS):** night orders/user **`p = 0.3233`** · night variable CM/user **`p = 0.4932`** (treatment effect is homogeneous across cities).
- **Density insight:** Under Control (`₹25`), per-order variable CM is nearly identical across all 4 cities (`₹58.06–₹61.10`), confirming that **order density** (not price sensitivity) separates Bengaluru/Mumbai from Gurugram/Hyderabad.
- **Geography & congestion checks:** `0` customers ordered in `>1` city or mismatched `customers.csv`. Night cancellation rate was `3.93%` (`556/14,145`) in Control vs `4.24%` (`697/16,451`) in Free Delivery (`+0.31 pp`).

### 6B. Multiple-Testing Correction (`30` Tests: Core `16` + Weekly `8` + A/A `6`)
- **Raw `p < 0.05`:** `17 / 30` · **Benjamini-Hochberg FDR (`q < 0.05`):** **`17 / 30`** (all findings hold; `Total var CM/user` `p = 0.0140 → q = 0.0246`; `Pre-launch conv` `p = 0.0017 → q = 0.0037`).
- **Strict Bonferroni (`p × 30 < 0.05`):** **`12 / 30`** survive (`Q12`, repeat rate, night & total loaded CM, night var CM, total orders, `W1`, `W2`, `W4`). Only `Total var CM/user` (`0.419`), `W3` (`0.070`), `W5` (`0.337`), `W6` (`0.052`), and `Pre-launch conv` (`0.052`) become borderline under ultra-conservative Bonferroni.

### 6C. Power / Minimum Detectable Effect (`80%` Power, Two-Sided `α = 0.05`)
- **Well-powered nulls:** Total conversion **`0.84 pp`** (`0.94%` rel.) · Night user-mean AOV **`₹8.58`** (`1.81%`) · Day orders/user **`0.084`** (`2.45%`) · Night conversion **`1.12 pp`** (`5.29%` rel.).
- **Single-week precision limit:** `W7` **`MDE = 11.21%`** · `W8` **`MDE = 10.68%`** (`95% CI` covers `±7.5%`).

### 6D. Independent DuckDB SQL Cross-Check (`experiment.py` vs. DuckDB)
- `Q12` (`orders/user`): max diff = **`0.000000`**
- `Night conversion`: max diff = **`0.000007`** · `Night repeat rate`: **`0.000036`**
- `Night var CM/user (Opt B)`: **`0.000040`** · `Total var CM/user (Opt B)`: **`0.000031`**
- `W1` (`0.079370` vs `0.108399`) and `W8` (`0.084250` vs `0.084226`): **exact match.**
