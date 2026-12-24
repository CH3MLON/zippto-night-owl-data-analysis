"""Stage 04 experiment readout for Zippto Night-Owl (M4, Q12).

Run from workspace root or repo root:
    python zippto-night-owl/src/experiment.py
    python src/experiment.py

Reads:
    - data/clean/margin_by_order.parquet
    - data/raw/experiment_assignment.csv
    - data/raw/customers.csv  (for city mix & signup-date balance check)

Computes:
    - SRM chi-square test (21,098 vs 20,902)
    - Pre-launch 8-week A/A balance tests (all 42,000 assigned users)
    - Core post-launch treatment effects with 95% CIs and two-sided p-values
    - Week-by-week novelty decay (post_week 1..8)
    - Pre-period adjusted OLS (HC3) & user-level cannibalization checks
    - Exact Q12 reconciliation against reports/answers.md
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats.proportion import proportion_effectsize, proportions_ztest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.config import CLEAN, RAW

ALPHA = 0.05


def _require_nonempty(path: Path) -> None:
    if not path.exists() or path.stat().st_size == 0:
        raise FileNotFoundError(f"Missing or empty required input: {path}")


def welch_diff(treat: pd.Series, ctrl: pd.Series, metric: str, scope: str) -> dict:
    """Two-sided Welch t-test with 95% CI on (treat - ctrl)."""
    t_vals = np.asarray(treat.dropna(), dtype=float)
    c_vals = np.asarray(ctrl.dropna(), dtype=float)
    mt, mc = t_vals.mean(), c_vals.mean()
    vt, vc = t_vals.var(ddof=1), c_vals.var(ddof=1)
    nt, nc = len(t_vals), len(c_vals)
    se = np.sqrt(vt / nt + vc / nc)
    diff = mt - mc
    # Welch-Satterthwaite degrees of freedom
    df = (vt / nt + vc / nc) ** 2 / ((vt / nt) ** 2 / (nt - 1) + (vc / nc) ** 2 / (nc - 1))
    t_crit = stats.t.ppf(1 - ALPHA / 2, df)
    ci_lo, ci_hi = diff - t_crit * se, diff + t_crit * se
    _, p_val = stats.ttest_ind(t_vals, c_vals, equal_var=False)
    lift_pct = (diff / mc * 100.0) if mc != 0 else np.nan
    return {
        "scope": scope,
        "metric": metric,
        "test": "Welch t-test",
        "control": mc,
        "free_delivery": mt,
        "abs_diff": diff,
        "ci_95_low": ci_lo,
        "ci_95_high": ci_hi,
        "lift_pct": lift_pct,
        "p_value": float(p_val),
        "sig_005": bool(p_val < ALPHA),
    }


def prop_diff(treat_bin: pd.Series, ctrl_bin: pd.Series, metric: str, scope: str) -> dict:
    """Two-sided two-proportion z-test with Wald 95% CI on (treat - ctrl)."""
    t_vals = np.asarray(treat_bin.dropna(), dtype=float)
    c_vals = np.asarray(ctrl_bin.dropna(), dtype=float)
    st, sc = t_vals.sum(), c_vals.sum()
    nt, nc = len(t_vals), len(c_vals)
    pt, pc = st / nt, sc / nc
    diff = pt - pc
    se = np.sqrt(pt * (1 - pt) / nt + pc * (1 - pc) / nc)
    z_crit = stats.norm.ppf(1 - ALPHA / 2)
    ci_lo, ci_hi = diff - z_crit * se, diff + z_crit * se
    _, p_val = proportions_ztest([st, sc], [nt, nc])
    lift_pct = (diff / pc * 100.0) if pc != 0 else np.nan
    return {
        "scope": scope,
        "metric": metric,
        "test": "Two-prop z-test",
        "control": pc,
        "free_delivery": pt,
        "abs_diff": diff,
        "ci_95_low": ci_lo,
        "ci_95_high": ci_hi,
        "lift_pct": lift_pct,
        "p_value": float(p_val),
        "sig_005": bool(p_val < ALPHA),
    }


def run_experiment() -> dict:
    margin_path = CLEAN / "margin_by_order.parquet"
    exp_path = RAW / "experiment_assignment.csv"
    cust_path = RAW / "customers.csv"
    for p in (margin_path, exp_path, cust_path):
        _require_nonempty(p)

    margin = pd.read_parquet(margin_path)
    exp = pd.read_csv(exp_path)
    cust = pd.read_csv(cust_path)

    # Variable contribution margin (before fixed night store rent)
    margin["var_cm_opt_b"] = margin["net_revenue"] - margin["rider_cost"] - margin["packaging_cost"]
    margin["var_cm_opt_a"] = (
        margin["net_revenue_full_refund"] - margin["rider_cost"] - margin["packaging_cost"]
    )
    margin["is_late_eve"] = margin["hour_ist"].between(22, 23)

    base = exp.merge(cust, on="customer_id", how="left")
    base["signup_days"] = (pd.to_datetime(base["signup_date"]) - pd.Timestamp("2025-06-30")).dt.days
    base["treat"] = (base["experiment_group"] == "free_delivery").astype(int)

    # --- 1. SRM check ---
    counts = base["experiment_group"].value_counts()
    n_t = int(counts["free_delivery"])
    n_c = int(counts["control"])
    chi2_srm, p_srm = stats.chisquare([n_t, n_c], f_exp=[len(base) / 2, len(base) / 2])

    # City mix chi-square
    city_ct = pd.crosstab(base["experiment_group"], base["city"])
    chi2_city, p_city, _, _ = stats.chi2_contingency(city_ct)

    # Signup date Mann-Whitney U
    u_signup, p_signup = stats.mannwhitneyu(
        base.loc[base["treat"] == 1, "signup_days"],
        base.loc[base["treat"] == 0, "signup_days"],
        alternative="two-sided",
    )

    # --- 2. Build user-level pre-launch & post-launch tables (ALL 42,000 users) ---
    pre = margin[~margin["is_post_launch"]]
    post = margin[margin["is_post_launch"]]
    post_night = post[post["is_night"]]
    post_day = post[~post["is_night"]]
    pre_late = pre[pre["is_late_eve"]]
    post_late = post[post["is_late_eve"]]

    def agg_user(df: pd.DataFrame, prefix: str) -> pd.DataFrame:
        return (
            df.groupby("customer_id", as_index=False)
            .agg(
                **{
                    f"{prefix}_orders": ("order_id", "count"),
                    f"{prefix}_gmv": ("gmv", "sum"),
                    f"{prefix}_cm_b": ("contribution_margin", "sum"),
                    f"{prefix}_cm_a": ("cm_full_refund", "sum"),
                    f"{prefix}_var_cm_b": ("var_cm_opt_b", "sum"),
                    f"{prefix}_var_cm_a": ("var_cm_opt_a", "sum"),
                }
            )
        )

    users = base.copy()
    for part, pfx in [
        (pre, "pre"),
        (post, "post"),
        (post_night, "pn"),
        (post_day, "pd"),
        (pre_late, "pre_le"),
        (post_late, "post_le"),
    ]:
        users = users.merge(agg_user(part, pfx), on="customer_id", how="left")

    num_cols = [c for c in users.columns if c.endswith(("_orders", "_gmv", "_cm_b", "_cm_a", "_var_cm_b", "_var_cm_a"))]
    users[num_cols] = users[num_cols].fillna(0.0)

    users["pre_conv"] = (users["pre_orders"] > 0).astype(int)
    users["post_conv"] = (users["post_orders"] > 0).astype(int)
    users["pn_conv"] = (users["pn_orders"] > 0).astype(int)
    users["pn_repeat"] = np.where(users["pn_orders"] > 0, (users["pn_orders"] >= 2).astype(float), np.nan)
    users["pre_user_aov"] = np.where(users["pre_orders"] > 0, users["pre_gmv"] / users["pre_orders"], np.nan)
    users["post_user_aov"] = np.where(users["post_orders"] > 0, users["post_gmv"] / users["post_orders"], np.nan)
    users["pn_user_aov"] = np.where(users["pn_orders"] > 0, users["pn_gmv"] / users["pn_orders"], np.nan)
    users["le_delta"] = users["post_le_orders"] - users["pre_le_orders"]

    # Order-level AOV frames (joined to experiment_group)
    pre_ord = pre.merge(exp, on="customer_id", how="left")
    post_ord = post.merge(exp, on="customer_id", how="left")
    pn_ord = post_night.merge(exp, on="customer_id", how="left")

    t_u = users[users["treat"] == 1]
    c_u = users[users["treat"] == 0]

    # --- 3. A/A Pre-launch balance table ---
    aa_rows = [
        prop_diff(t_u["pre_conv"], c_u["pre_conv"], "Pre-launch conversion", "A/A"),
        welch_diff(t_u["pre_orders"], c_u["pre_orders"], "Pre-launch orders / user", "A/A"),
        welch_diff(t_u["pre_gmv"], c_u["pre_gmv"], "Pre-launch GMV / user", "A/A"),
        welch_diff(t_u["pre_cm_b"], c_u["pre_cm_b"], "Pre-launch CM (Opt B) / user", "A/A"),
        welch_diff(
            pre_ord.loc[pre_ord["experiment_group"] == "free_delivery", "gmv"],
            pre_ord.loc[pre_ord["experiment_group"] == "control", "gmv"],
            "Pre-launch AOV (order-level)",
            "A/A",
        ),
        welch_diff(t_u["pre_le_orders"], c_u["pre_le_orders"], "Pre-launch 22-23h orders / user", "A/A"),
    ]
    aa_df = pd.DataFrame(aa_rows)

    # --- 4. Core Post-launch treatment effects ---
    eff_rows = [
        prop_diff(t_u["pn_conv"], c_u["pn_conv"], "Night conversion (>=1 order)", "Night"),
        welch_diff(t_u["pn_orders"], c_u["pn_orders"], "Night orders / assigned user (Q12)", "Night"),
        prop_diff(t_u["pn_repeat"], c_u["pn_repeat"], "Night repeat rate (>=2, adopters)", "Night"),
        welch_diff(
            pn_ord.loc[pn_ord["experiment_group"] == "free_delivery", "gmv"],
            pn_ord.loc[pn_ord["experiment_group"] == "control", "gmv"],
            "Night AOV (order-level)",
            "Night",
        ),
        welch_diff(t_u["pn_user_aov"], c_u["pn_user_aov"], "Night AOV (user-mean check)", "Night"),
        welch_diff(t_u["pn_var_cm_b"], c_u["pn_var_cm_b"], "Night variable CM / user (Opt B)", "Night"),
        welch_diff(t_u["pn_var_cm_a"], c_u["pn_var_cm_a"], "Night variable CM / user (Opt A)", "Night"),
        welch_diff(t_u["pn_cm_b"], c_u["pn_cm_b"], "Night loaded CM / user (Opt B)", "Night"),
        welch_diff(t_u["pn_cm_a"], c_u["pn_cm_a"], "Night loaded CM / user (Opt A)", "Night"),
        prop_diff(t_u["post_conv"], c_u["post_conv"], "Total conversion (any order)", "Total"),
        welch_diff(t_u["post_orders"], c_u["post_orders"], "Total orders / assigned user", "Total"),
        welch_diff(t_u["pd_orders"], c_u["pd_orders"], "Day orders / assigned user", "Day"),
        welch_diff(
            post_ord.loc[post_ord["experiment_group"] == "free_delivery", "gmv"],
            post_ord.loc[post_ord["experiment_group"] == "control", "gmv"],
            "Total AOV (order-level)",
            "Total",
        ),
        welch_diff(t_u["post_var_cm_b"], c_u["post_var_cm_b"], "Total variable CM / user (Opt B)", "Total"),
        welch_diff(t_u["post_cm_b"], c_u["post_cm_b"], "Total loaded CM / user (Opt B)", "Total"),
        welch_diff(t_u["post_cm_a"], c_u["post_cm_a"], "Total loaded CM / user (Opt A)", "Total"),
    ]
    eff_df = pd.DataFrame(eff_rows)

    # --- 5. Week-by-week novelty decay (post_week 1..8) ---
    pn_exp = post_night.merge(exp, on="customer_id", how="left")
    weekly_rows = []
    for wk in sorted(pn_exp["post_week"].dropna().unique().astype(int)):
        w_cnt = pn_exp[pn_exp["post_week"] == wk].groupby("customer_id").size().rename("w_orders").reset_index()
        wu = exp.merge(w_cnt, on="customer_id", how="left").fillna({"w_orders": 0})
        res = welch_diff(
            wu.loc[wu["experiment_group"] == "free_delivery", "w_orders"],
            wu.loc[wu["experiment_group"] == "control", "w_orders"],
            f"W{wk}",
            "Weekly",
        )
        res["post_week"] = wk
        weekly_rows.append(res)
    weekly_df = pd.DataFrame(weekly_rows)

    # --- 6. Pre-period adjusted OLS (HC3) for total & night orders ---
    m_pn = smf.ols("pn_orders ~ treat + pre_orders + pre_conv + C(city)", data=users).fit(cov_type="HC3")
    m_tot = smf.ols("post_orders ~ treat + pre_orders + pre_conv + C(city)", data=users).fit(cov_type="HC3")
    m_var = smf.ols("post_var_cm_b ~ treat + pre_var_cm_b + pre_conv + C(city)", data=users).fit(cov_type="HC3")

    # --- 7. User-level cannibalization check (22:00-23:59) ---
    cann_all = welch_diff(t_u["post_le_orders"], c_u["post_le_orders"], "Post 22-23h orders / user (all)", "Cannib")
    cann_did = welch_diff(t_u["le_delta"], c_u["le_delta"], "Delta 22-23h (post - pre) / user", "Cannib")
    adopters = users[users["pn_orders"] > 0]
    cann_ad = welch_diff(
        adopters.loc[adopters["treat"] == 1, "le_delta"],
        adopters.loc[adopters["treat"] == 0, "le_delta"],
        "Delta 22-23h (post - pre), night adopters",
        "Cannib",
    )
    non_ad = users[users["pn_orders"] == 0]
    cann_na = welch_diff(
        non_ad.loc[non_ad["treat"] == 1, "le_delta"],
        non_ad.loc[non_ad["treat"] == 0, "le_delta"],
        "Delta 22-23h (post - pre), non-adopters",
        "Cannib",
    )
    cann_df = pd.DataFrame([cann_all, cann_did, cann_ad, cann_na])

    # Print full readout summary
    print("=== 1. Randomization & SRM ===")
    print(f"free_delivery={n_t:,} | control={n_c:,} | SRM chi2={chi2_srm:.4f}, p={p_srm:.4f}")
    print(f"City mix chi2={chi2_city:.4f}, p={p_city:.4f}")
    print(f"Signup date Mann-Whitney U={u_signup:.1f}, p={p_signup:.4f}")

    print("\n=== 2. Pre-Launch A/A Balance (8 wks) ===")
    print(aa_df[["metric", "control", "free_delivery", "abs_diff", "p_value", "sig_005"]].to_string(index=False))

    print("\n=== 3. Post-Launch Treatment Effects ===")
    print(eff_df[["scope", "metric", "control", "free_delivery", "abs_diff", "ci_95_low", "ci_95_high", "lift_pct", "p_value", "sig_005"]].to_string(index=False))

    print("\n=== 4. Weekly Novelty Lift (W1-W8) ===")
    print(weekly_df[["metric", "control", "free_delivery", "abs_diff", "ci_95_low", "ci_95_high", "lift_pct", "p_value"]].to_string(index=False))

    print("\n=== 5. Pre-Period Adjusted OLS (HC3) ===")
    print(f"Night orders/user  : coef={m_pn.params['treat']:.6f}, SE={m_pn.bse['treat']:.6f}, p={m_pn.pvalues['treat']:.2e}")
    print(f"Total orders/user  : coef={m_tot.params['treat']:.6f}, SE={m_tot.bse['treat']:.6f}, p={m_tot.pvalues['treat']:.2e}")
    print(f"Total var CM/user  : coef={m_var.params['treat']:.4f}, SE={m_var.bse['treat']:.4f}, p={m_var.pvalues['treat']:.2e}")

    print("\n=== 6. Cannibalization Checks (22:00-23:59) ===")
    print(cann_df[["metric", "control", "free_delivery", "abs_diff", "ci_95_low", "ci_95_high", "p_value", "sig_005"]].to_string(index=False))

    # Extract Q12 for exact reconciliation
    q12_row = eff_df[eff_df["metric"] == "Night orders / assigned user (Q12)"].iloc[0]
    print(
        f"\n=== Q12 Check ===\n"
        f"free_delivery = {q12_row['free_delivery']:.6f} | control = {q12_row['control']:.6f} | lift = {q12_row['lift_pct']:.2f}%"
    )

    return {
        "srm": {"n_t": n_t, "n_c": n_c, "chi2": float(chi2_srm), "p": float(p_srm)},
        "city_mix": {"chi2": float(chi2_city), "p": float(p_city)},
        "signup": {"u": float(u_signup), "p": float(p_signup)},
        "aa": aa_df,
        "effects": eff_df,
        "weekly": weekly_df,
        "cannib": cann_df,
        "ols": {"pn": m_pn, "tot": m_tot, "var_cm": m_var},
        "users": users,
        "q12": {
            "free_delivery": round(float(q12_row["free_delivery"]), 6),
            "control": round(float(q12_row["control"]), 6),
            "lift_pct": round(float(q12_row["lift_pct"]), 2),
        },
    }


if __name__ == "__main__":
    run_experiment()
