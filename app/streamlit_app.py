"""Zippto Night-Owl Delivery — Executive Interactive Dashboard (Stage 05 · M5).

Run locally from the repo root:
    streamlit run app/streamlit_app.py

Design principles:
- Reads ONLY pre-cleaned Parquet outputs in data/clean/ plus the read-only
  experiment assignment lookup (data/raw/experiment_assignment.csv) and
  customers.csv (city mapping for the 42,000-user denominator).
- Never recomputes Stage 01 cleaning or Stage 02 cost allocation inside the app.
- Optimized for a 10-second executive read: action titles, direct bar labels,
  consistent Indian units (₹ Cr / ₹ L), one color per meaning with a global
  color key, non-scrolling progressive-disclosure sidebar, zero bogus KPI arrows.
"""
from __future__ import annotations

import gc
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from scipy import stats

# ---------------------------------------------------------------------------
# Paths & Visual Palette (One Color = One Meaning Everywhere)
# ---------------------------------------------------------------------------
REPO_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = REPO_ROOT / "data" / "clean"
RAW_DIR = REPO_ROOT / "data" / "raw"

NIGHT_COLOR = "#3730A3"   # Deep Indigo — Night (00–03) & BLR/MUM higher-density night tier
DAY_COLOR = "#0D9488"     # Slate Teal — Day (06–23)
CTRL_COLOR = "#475569"    # Cool Slate — Control arm (₹25 night fee) & baseline
TRT_COLOR = "#D97706"     # Warm Amber — Free delivery arm (₹0 night fee)
GAIN_COLOR = "#047857"    # Deep Emerald — Gain / Profit / Positive lift
LOSS_COLOR = "#BE123C"    # Muted Rose Red — Loss / Refund / Negative impact
MUTED_COLOR = "#94A3B8"   # Reference hairline / muted slate
TEXT_DARK = "#0F172A"
TEXT_MUTED = "#475569"

CITY_ORDER = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
HIGH_DENSITY_CITIES = {"Bengaluru", "Mumbai"}
LOW_DENSITY_CITIES = {"Gurugram", "Hyderabad"}

HOUR_BAND_ORDER = [
    "00:00-00:59",
    "01:00-01:59",
    "02:00-02:59",
    "03:00-03:59",
    "06:00-11:59 (Morning)",
    "12:00-17:59 (Afternoon)",
    "18:00-21:59 (Evening)",
    "22:00-23:59 (Late Eve)",
]
NIGHT_BANDS = HOUR_BAND_ORDER[:4]
DAY_BANDS = HOUR_BAND_ORDER[4:]

# Short, flat horizontal labels (zero diagonal tilting)
SHORT_BAND_LABEL = {
    "00:00-00:59": "00–01",
    "01:00-01:59": "01–02",
    "02:00-02:59": "02–03",
    "03:00-03:59": "03–04",
    "06:00-11:59 (Morning)": "Morning<br>(06–11)",
    "12:00-17:59 (Afternoon)": "Afternoon<br>(12–17)",
    "18:00-21:59 (Evening)": "Evening<br>(18–21)",
    "22:00-23:59 (Late Eve)": "Late Eve<br>(22–23)",
}

# Accounting-rule selector maps directly to pre-computed columns in margin_by_order.parquet
# Default matches cost_sheet.json & Q6's literal wording (0% refund deducted);
# M2 refund-adjusted (22%) and stress-test (100%) are one click away.
REFUND_OPTIONS = {
    "Literal cost_sheet (0% refund: Q6 Primary)": {
        "short": "Q6 Literal · 0% refund",
        "net_rev": "net_revenue_no_refund",
        "cm": "cm_no_refund",
        "refund_deduction_mult": 0.00,
        "explain": (
            "Follows cost_sheet.json & Q6's literal wording: Net revenue = 22% × (GMV − discount) "
            "+ delivery fee (no refund deduction)."
        ),
    },
    "Option B: 22% margin hit (M2 Refund-Adjusted)": {
        "short": "Opt B · 22% refund",
        "net_rev": "net_revenue",
        "cm": "contribution_margin",
        "refund_deduction_mult": 0.22,
        "explain": (
            "M2 refund-adjusted view: suppliers absorb the grocery cost when an item is refunded, "
            "so Zippto loses its 22% margin on the refunded amount."
        ),
    },
    "Option A: 100% full refund (Stress Test)": {
        "short": "Opt A · 100% refund",
        "net_rev": "net_revenue_full_refund",
        "cm": "cm_full_refund",
        "refund_deduction_mult": 1.00,
        "explain": (
            "Conservative stress test: assumes Zippto eats 100% of every cash refund "
            "out of its own pocket."
        ),
    },
}

st.set_page_config(
    page_title="Zippto Night-Owl Dashboard",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="auto",
)

# Clean minimalist CSS — crisp contrast, compact header, zero clutter
st.markdown(
    """
    <style>
      .block-container { padding-top: 1.35rem; padding-bottom: 2.2rem; max-width: 1320px; }
      div[data-testid="stMetric"] {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 12px 14px;
      }
      div[data-testid="stMetricLabel"] p {
        font-size: 0.78rem;
        color: #475569;
        font-weight: 600;
        letter-spacing: 0.01em;
      }
      div[data-testid="stMetricValue"] {
        font-size: 1.45rem;
        color: #0F172A;
        font-weight: 700;
      }
      div[data-testid="stMetricDelta"] svg { display: none !important; }
      div[data-testid="stMetricDelta"] > div {
        white-space: normal !important;
        overflow-wrap: anywhere;
        line-height: 1.25;
      }
      div[data-testid="stRadio"] label p {
        color: #0F172A !important;
        font-weight: 500;
      }
      .pill-row { display: flex; flex-wrap: wrap; gap: 8px; margin: 4px 0 8px 0; }
      .pill {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        background: #F1F5F9;
        color: #334155;
        border: 1px solid #E2E8F0;
      }
      .pill-indigo { background: #EEF2FF; color: #3730A3; border-color: #C7D2FE; }
      .pill-teal { background: #F0FDFA; color: #0F766E; border-color: #99F6E4; }
      .color-key {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 14px;
        padding: 7px 12px;
        margin: 0 0 14px 0;
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        font-size: 0.78rem;
        color: #334155;
      }
      .ck-title { font-weight: 700; color: #0F172A; margin-right: 2px; }
      .ck-item { display: inline-flex; align-items: center; gap: 6px; white-space: nowrap; }
      .ck-dot {
        display: inline-block;
        width: 10px;
        height: 10px;
        border-radius: 3px;
      }
      .takeaway-box {
        background: #F8FAFC;
        border-left: 4px solid #3730A3;
        padding: 10px 14px;
        border-radius: 0 8px 8px 0;
        color: #1E293B;
        font-size: 0.92rem;
        margin: 8px 0 16px 0;
      }
      .guide-line {
        color: #475569;
        font-size: 0.84rem;
        margin-top: -6px;
        margin-bottom: 10px;
        line-height: 1.45;
      }
      .callout-soft {
        background: #FFFBEB;
        border-left: 4px solid #D97706;
        padding: 9px 13px;
        border-radius: 0 8px 8px 0;
        color: #1E293B;
        font-size: 0.86rem;
        margin: 4px 0 14px 0;
      }
      h3 { margin-top: 0.55rem !important; margin-bottom: 0.35rem !important; font-size: 1.06rem !important; color: #0F172A !important; }
      section[data-testid="stSidebar"] { border-right: 1px solid #E2E8F0; }
      section[data-testid="stSidebar"] .block-container { padding-top: 1.1rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Formatting & Chart Helpers
# ---------------------------------------------------------------------------
def fmt_inr(val: float, decimals: int = 2, signed: bool = False) -> str:
    """Format INR cleanly using true minus sign '−'."""
    if pd.isna(val):
        return "—"
    sign = "−" if val < 0 else ("+" if signed and val > 0 else "")
    return f"{sign}₹{abs(val):,.{decimals}f}"


def fmt_inr_compact(val: float, signed: bool = False) -> str:
    """Compact Indian scale formatting (Cr / L / K) for headlines and labels."""
    if pd.isna(val):
        return "—"
    sign = "−" if val < 0 else ("+" if signed and val > 0 else "")
    av = abs(val)
    if av >= 1e7:
        return f"{sign}₹{av / 1e7:.2f} Cr"
    if av >= 1e5:
        return f"{sign}₹{av / 1e5:.2f} L"
    if av >= 1e3:
        return f"{sign}₹{av / 1e3:.1f} K"
    return f"{sign}₹{av:,.0f}"


def fmt_count_compact(val: float) -> str:
    """Compact order count label for grouped bars."""
    if val >= 1000:
        return f"{val / 1000:.1f}k"
    return f"{val:,.0f}"


def indian_inr_ticks(max_val: float, n_ticks: int = 4) -> tuple[list[float], list[str]]:
    """Build clean consistent ₹ Cr / ₹ L axis ticks (never mixing M and Cr)."""
    if max_val <= 0 or pd.isna(max_val):
        return [0.0], ["₹0"]
    if max_val >= 1e7:
        step = max(1e7, round(max_val / n_ticks / 5e6) * 5e6)
        vals = list(np.arange(0, max_val + step * 0.5, step))
        labels = ["₹0" if v == 0 else f"₹{v / 1e7:g} Cr" for v in vals]
        return vals, labels
    if max_val >= 1e5:
        step = max(1e5, round(max_val / n_ticks / 1e5) * 1e5)
        vals = list(np.arange(0, max_val + step * 0.5, step))
        labels = ["₹0" if v == 0 else f"₹{v / 1e5:g} L" for v in vals]
        return vals, labels
    step = max(1e3, round(max_val / n_ticks / 1e3) * 1e3)
    vals = list(np.arange(0, max_val + step * 0.5, step))
    labels = ["₹0" if v == 0 else f"₹{v / 1e3:g} K" for v in vals]
    return vals, labels


def style_fig(
    fig: go.Figure,
    height: int = 340,
    y_title: str = "",
    x_title: str = "",
    show_legend: bool = True,
) -> go.Figure:
    """Apply consistent minimal light Plotly layout with flat horizontal x-labels."""
    fig.update_layout(
        height=height,
        template="plotly_white",
        margin=dict(l=12, r=18, t=36 if show_legend else 22, b=18),
        font=dict(family="sans-serif", size=12, color=TEXT_DARK),
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            title=None,
            font=dict(size=12, color=TEXT_DARK),
        ),
        xaxis=dict(
            title=dict(text=x_title, font=dict(size=12, color=TEXT_MUTED)),
            showgrid=False,
            linecolor="#CBD5E1",
            tickangle=0,
            tickfont=dict(size=11, color=TEXT_DARK),
        ),
        yaxis=dict(
            title=dict(text=y_title, font=dict(size=12, color=TEXT_MUTED)),
            gridcolor="#F1F5F9",
            zerolinecolor="#CBD5E1",
            tickfont=dict(size=11, color=TEXT_DARK),
        ),
        hoverlabel=dict(bgcolor="#FFFFFF", font_size=12, font_color=TEXT_DARK),
    )
    return fig


def calc_repeat_rate(df: pd.DataFrame) -> tuple[float, int, int]:
    """Share of unique customers in df with >= 2 orders."""
    if df.empty:
        return np.nan, 0, 0
    vc = df.groupby("customer_id", observed=True).size()
    n_cust = int(len(vc))
    n_rep = int((vc >= 2).sum())
    return (n_rep / n_cust * 100.0) if n_cust > 0 else np.nan, n_rep, n_cust


def welch_ci(treat_vals: np.ndarray, ctrl_vals: np.ndarray) -> tuple[float, float, float, float, float]:
    """Return (diff, ci_low, ci_high, p_value, se) via two-sided Welch t-test."""
    mt, mc = treat_vals.mean(), ctrl_vals.mean()
    vt, vc = treat_vals.var(ddof=1), ctrl_vals.var(ddof=1)
    nt, nc = len(treat_vals), len(ctrl_vals)
    se = float(np.sqrt(vt / nt + vc / nc))
    diff = float(mt - mc)
    if se == 0:
        return diff, diff, diff, 1.0, 0.0
    df_w = (vt / nt + vc / nc) ** 2 / ((vt / nt) ** 2 / (nt - 1) + (vc / nc) ** 2 / (nc - 1))
    crit = stats.t.ppf(0.975, df_w)
    _, p_val = stats.ttest_ind(treat_vals, ctrl_vals, equal_var=False)
    return diff, float(diff - crit * se), float(diff + crit * se), float(p_val), se


# ---------------------------------------------------------------------------
# Shared Read-Only Resource Loader (Zero pickle copying across reloads)
# ---------------------------------------------------------------------------
USED_ORDER_COLS = [
    "customer_id",
    "city",
    "order_date_ist",
    "hour_ist",
    "is_night",
    "is_post_launch",
    "week_num",
    "post_week",
    "gmv",
    "discount",
    "delivery_fee",
    "delivered_minutes",
    "refund_amount",
    "rider_cost",
    "packaging_cost",
    "night_store_cost",
    "net_revenue_no_refund",
    "net_revenue",
    "net_revenue_full_refund",
    "contribution_margin",
    "cm_full_refund",
    "cm_no_refund",
    "hour_band",
    "on_time",
]


@st.cache_resource(show_spinner="Loading verified Parquet tables…")
def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[int, tuple[str, str]], int, float, pd.DataFrame]:
    """Load lean read-only tables once per server process (low RAM for cloud hosting)."""
    margin_path = CLEAN_DIR / "margin_by_order.parquet"
    sn_path = CLEAN_DIR / "store_nights.parquet"
    exp_path = RAW_DIR / "experiment_assignment.csv"
    cust_path = RAW_DIR / "customers.csv"

    for p in (margin_path, sn_path, exp_path, cust_path):
        if not p.exists() or p.stat().st_size == 0:
            raise FileNotFoundError(f"Missing required dashboard input: {p}")

    # Integer-encode customer_id once so both tables stay compact (~41 MB total vs 113 MB raw)
    exp = pd.read_csv(exp_path, usecols=["customer_id", "experiment_group"])
    cust = pd.read_csv(cust_path, usecols=["customer_id", "city"])
    cid_codes, cid_uniques = pd.factorize(exp["customer_id"], sort=False)
    cid_map = pd.Series(cid_codes.astype("int32"), index=exp["customer_id"])

    users = pd.DataFrame(
        {
            "customer_id": cid_codes.astype("int32"),
            "experiment_group": exp["experiment_group"].astype("category"),
        }
    )
    cust_city_map = cust.set_index("customer_id")["city"]
    users["city"] = cid_uniques.map(cust_city_map).astype("category")
    exp_group_map = exp.set_index("customer_id")["experiment_group"]

    orders = pd.read_parquet(margin_path, columns=USED_ORDER_COLS)
    orders["experiment_group"] = orders["customer_id"].map(exp_group_map).astype("category")
    orders["customer_id"] = orders["customer_id"].map(cid_map).astype("int32")

    # Compact non-monetary dtypes; keep ALL monetary columns in float64 for exact paise parity
    orders["city"] = orders["city"].astype("category")
    orders["hour_band"] = orders["hour_band"].astype("category")
    orders["order_date_ist"] = pd.to_datetime(orders["order_date_ist"])
    orders["hour_ist"] = orders["hour_ist"].astype("int8")
    orders["week_num"] = orders["week_num"].astype("int8")
    orders["post_week"] = orders["post_week"].fillna(0).astype("int8")
    orders["delivered_minutes"] = orders["delivered_minutes"].astype("float32")

    store_nights = pd.read_parquet(sn_path)
    date_to_week = (
        orders[["order_date_ist", "week_num"]]
        .drop_duplicates()
        .assign(order_date_key=lambda d: d["order_date_ist"].dt.date)
        .drop(columns=["order_date_ist"])
    )
    store_nights["order_date_key"] = pd.to_datetime(store_nights["order_date_ist"]).dt.date
    store_nights = store_nights.merge(date_to_week, on="order_date_key", how="left")
    store_nights["city"] = store_nights["city"].astype("category")
    store_nights["week_num"] = store_nights["week_num"].astype("int8")
    store_nights["tier"] = np.where(
        store_nights["city"].isin(HIGH_DENSITY_CITIES),
        "BLR / MUM (Higher density)",
        "GUR / HYD (Lower density)",
    )

    # Pre-compute static week lookup, pinned badges, and Answer Key table once
    wk_df = (
        orders.groupby("week_num", observed=True)["order_date_ist"]
        .agg(start="min", end="max")
        .reset_index()
        .sort_values("week_num")
    )
    wk_map = {
        int(r.week_num): (r.start.strftime("%d %b"), r.end.strftime("%d %b"))
        for r in wk_df.itertuples()
    }
    q1_total = int(len(orders))
    p_all = orders[orders["is_post_launch"]]
    q3_share = float(p_all["is_night"].mean() * 100.0)
    p_n = p_all[p_all["is_night"]]
    p_d = p_all[~p_all["is_night"]]

    blr_mask = p_all["city"] == "Bengaluru"
    q2_blr = float((p_all.loc[blr_mask, "gmv"] - p_all.loc[blr_mask, "refund_amount"]).sum())
    q7_tbl = p_n.groupby("city", observed=True)["cm_no_refund"].mean().sort_values()
    q8_val, q8_rep, q8_tot = calc_repeat_rate(p_n)
    q9_n = float(p_n["refund_amount"].sum() / p_n["gmv"].sum() * 100.0)
    q9_d = float(p_d["refund_amount"].sum() / p_d["gmv"].sum() * 100.0)

    pn_counts = p_n.groupby("customer_id", observed=True).size().rename("pn_ord")
    u_pn = users["customer_id"].map(pn_counts).fillna(0.0)
    q12_t = float(u_pn[users["experiment_group"] == "free_delivery"].mean())
    q12_c = float(u_pn[users["experiment_group"] == "control"].mean())
    q12_lift = (q12_t - q12_c) / q12_c * 100.0

    # Computed live comparison against reports/answers.md (never hardcoded status ticks)
    def _match_status(ok: bool) -> str:
        return "✅ Match" if ok else "❌ Mismatch"

    q4_n = float(p_n["gmv"].mean())
    q4_d = float(p_d["gmv"].mean())
    q5_n = float(p_n["on_time"].mean() * 100.0)
    q5_d = float(p_d["on_time"].mean() * 100.0)
    q6_n = float(p_n["cm_no_refund"].mean())
    q6_d = float(p_d["cm_no_refund"].mean())
    q6_n_optb = float(p_n["contribution_margin"].mean())
    q6_d_optb = float(p_d["contribution_margin"].mean())
    q7_city = str(q7_tbl.index[0])
    q7_val = float(q7_tbl.iloc[0])

    rec_df = pd.DataFrame(
        [
            ("Q1", "Delivered orders (all 16 wks)", f"{q1_total:,}", "316,981", _match_status(q1_total == 316981)),
            ("Q2", "Top city Net GMV (Bengaluru, post-launch)", fmt_inr(q2_blr), "₹32,123,771.74", _match_status(abs(q2_blr - 32123771.74) < 0.01)),
            ("Q3", "Night share (post-launch)", f"{q3_share:.2f}%", "16.89%", _match_status(abs(q3_share - 16.89) < 0.01)),
            ("Q4", "AOV Night / Day (post-launch)", f"{fmt_inr(q4_n)} / {fmt_inr(q4_d)}", "₹475.08 / ₹575.30", _match_status(abs(q4_n - 475.08) < 0.01 and abs(q4_d - 575.30) < 0.01)),
            ("Q5", "On-time % Night / Day (post-launch)", f"{q5_n:.2f}% / {q5_d:.2f}%", "80.31% / 66.58%", _match_status(abs(q5_n - 80.31) < 0.01 and abs(q5_d - 66.58) < 0.01)),
            ("Q6", "CM/order Night / Day (literal cost_sheet)", f"{fmt_inr(q6_n, signed=True)} / {fmt_inr(q6_d, signed=True)}", "−₹21.52 / +₹97.17", _match_status(abs(q6_n - (-21.52)) < 0.01 and abs(q6_d - 97.17) < 0.01)),
            ("Q6b", "M2 refund-adjusted (Opt B, 22% refund)", f"{fmt_inr(q6_n_optb, signed=True)} / {fmt_inr(q6_d_optb, signed=True)}", "−₹24.36 / +₹94.88", _match_status(abs(q6_n_optb - (-24.36)) < 0.01 and abs(q6_d_optb - 94.88) < 0.01)),
            ("Q7", "Worst city per night order (literal)", f"{q7_city} ({fmt_inr(q7_val, signed=True)})", "Hyderabad (−₹52.14)", _match_status(q7_city == "Hyderabad" and abs(q7_val - (-52.14)) < 0.01)),
            ("Q8", "Night repeat rate (≥2 orders)", f"{q8_val:.2f}% ({q8_rep:,}/{q8_tot:,})", "85.72%", _match_status(abs(q8_val - 85.72) < 0.01)),
            ("Q9", "Refund rate Night / Day", f"{q9_n:.2f}% / {q9_d:.2f}%", "2.72% / 1.81%", _match_status(abs(q9_n - 2.72) < 0.01 and abs(q9_d - 1.81) < 0.01)),
            ("Q12", "Night orders/user (Free vs Ctrl, lift)", f"{q12_t:.4f} vs {q12_c:.4f} (+{q12_lift:.2f}%)", "0.7467 vs 0.6501 (+14.85%)", _match_status(abs(q12_t - 0.7467) < 0.0001 and abs(q12_c - 0.6501) < 0.0001 and abs(q12_lift - 14.85) < 0.01)),
        ],
        columns=["Q#", "Metric", "Live Dashboard", "answers.md", "Status"],
    )

    del exp, cust, cid_map, cust_city_map, exp_group_map, date_to_week, wk_df, p_all, p_n, p_d, pn_counts, u_pn
    gc.collect()
    return orders, store_nights, users, wk_map, q1_total, q3_share, rec_df


orders_all, store_nights_all, users_all, week_date_map, Q1_ALL_DELIVERED, Q3_NIGHT_SHARE_REF, ANSWER_KEY_DF = load_data()
week_label_map = {int(w): f"W{int(w)} ({week_date_map[int(w)][0]})" for w in week_date_map}


# ---------------------------------------------------------------------------
# Sidebar Filters (Compact 1-Screen Progressive Disclosure — Zero Chip Walls)
# ---------------------------------------------------------------------------
def reset_filters() -> None:
    st.session_state["period_sel"] = "Post-Launch (Since 28 Sep)"
    st.session_state["window_sel"] = "All hours"
    st.session_state["city_sel"] = []
    st.session_state["specific_bands"] = []
    st.session_state["exp_sel"] = "All"
    st.session_state["refund_sel"] = list(REFUND_OPTIONS.keys())[0]
    st.session_state["week_range_post"] = (9, 16)
    st.session_state["week_range_all"] = (1, 16)
    st.session_state["week_range_pre"] = (1, 8)
    st.session_state["wf_choice"] = "Night (00–03)"


with st.sidebar:
    st.markdown("### Filters")
    st.caption("KPIs & Overview follow all filters; fixed scopes in Tabs 2–3 protect break-even and A/B math (noted on each tab).")

    period_sel = st.radio(
        "Time period",
        options=[
            "Post-Launch (Since 28 Sep)",
            "All 16 Weeks",
            "Pre-Launch (3 Aug–27 Sep)",
        ],
        index=0,
        key="period_sel",
        help="Midnight delivery launched on 28 Sep 2026 (W9–W16). Pre-Launch is W1–W8 (day only).",
    )

    if period_sel == "Post-Launch (Since 28 Sep)":
        w_opts, w_key = list(range(9, 17)), "week_range_post"
    elif period_sel == "Pre-Launch (3 Aug–27 Sep)":
        w_opts, w_key = list(range(1, 9)), "week_range_pre"
    else:
        w_opts, w_key = list(range(1, 17)), "week_range_all"

    week_range = st.select_slider(
        "Weeks (with start date)",
        options=w_opts,
        value=(w_opts[0], w_opts[-1]),
        format_func=lambda w: week_label_map[w],
        key=w_key,
        help="Each week is a complete Monday–Sunday week (IST).",
    )
    w_start_txt = week_date_map[week_range[0]][0]
    w_end_txt = week_date_map[week_range[1]][1]

    city_picked = st.multiselect(
        "City",
        options=CITY_ORDER,
        default=[],
        placeholder="All 4 cities",
        key="city_sel",
        help="Leave blank to include all 4 cities, or pick one or more to zoom in.",
    )
    city_sel = city_picked if city_picked else CITY_ORDER.copy()

    window_sel = st.radio(
        "Time of day",
        options=["All hours", "Night (00–03)", "Day (06–23)"],
        index=0,
        horizontal=True,
        key="window_sel",
        help="Stores are closed 04:00–05:59 IST.",
    )

    with st.expander("Specific hour bands", expanded=False):
        specific_bands = st.multiselect(
            "Narrow to exact bands (optional)",
            options=HOUR_BAND_ORDER,
            default=[],
            placeholder="Use 'Time of day' above",
            format_func=lambda b: SHORT_BAND_LABEL[b].replace("<br>", " "),
            key="specific_bands",
            help="When picked, these exact bands override the 'Time of day' switch above.",
        )

    if specific_bands:
        band_sel = specific_bands.copy()
    elif window_sel == "Night (00–03)":
        band_sel = NIGHT_BANDS.copy()
    elif window_sel == "Day (06–23)":
        band_sel = DAY_BANDS.copy()
    else:
        band_sel = HOUR_BAND_ORDER.copy()

    exp_sel = st.radio(
        "Experiment group",
        options=["All", "control", "free_delivery"],
        format_func=lambda x: {
            "All": "All users (42,000)",
            "control": "Control (₹25 night fee)",
            "free_delivery": "Free delivery (₹0 fee)",
        }[x],
        index=0,
        key="exp_sel",
        help="Every customer was randomly assigned 50/50 on 28 Sep 2026.",
    )

    current_refund_short = REFUND_OPTIONS[st.session_state.get("refund_sel", list(REFUND_OPTIONS.keys())[0])]["short"]
    with st.expander(f"Advanced: Refund rule ({current_refund_short})", expanded=False):
        refund_sel = st.radio(
            "Refund accounting rule",
            options=list(REFUND_OPTIONS.keys()),
            index=0,
            key="refund_sel",
            help="Changes only how refunds affect Net Revenue and Contribution Margin.",
        )
        refund_cfg = REFUND_OPTIONS[refund_sel]
        st.caption(refund_cfg["explain"])

    if exp_sel != "All":
        st.info(
            "Single-group view: **dark-store rent** is shared across both groups. "
            "Use the *Free Delivery Test* tab for the fair before-rent comparison."
        )

    st.button("Reset all filters", on_click=reset_filters, width="stretch")


# ---------------------------------------------------------------------------
# Apply Filters
# ---------------------------------------------------------------------------
mask = (
    orders_all["week_num"].between(week_range[0], week_range[1])
    & orders_all["city"].isin(city_sel)
    & orders_all["hour_band"].isin(band_sel)
)
if period_sel == "Post-Launch (Since 28 Sep)":
    mask &= orders_all["is_post_launch"]
elif period_sel == "Pre-Launch (3 Aug–27 Sep)":
    mask &= ~orders_all["is_post_launch"]

if exp_sel != "All":
    mask &= orders_all["experiment_group"] == exp_sel

df = orders_all.loc[mask]
cm_col = refund_cfg["cm"]
nr_col = refund_cfg["net_rev"]

is_default_post = (
    period_sel == "Post-Launch (Since 28 Sep)"
    and week_range == (9, 16)
    and set(city_sel) == set(CITY_ORDER)
    and set(band_sel) == set(HOUR_BAND_ORDER)
    and exp_sel == "All"
)

# ---------------------------------------------------------------------------
# Header, Pinned Reconciliation Pills & Global Color Key
# ---------------------------------------------------------------------------
st.title("Zippto Night-Owl Delivery")
st.markdown(
    "Should Zippto keep **midnight-to-4 AM delivery** and **free night delivery**? "
    "Sixteen weeks of verified orders, distilled for a 10-second decision."
)

city_chip = "All 4 cities" if len(city_sel) == 4 else ", ".join(city_sel)
st.markdown(
    f"""
    <div class="pill-row">
      <span class="pill pill-indigo">Q1 · All 16 wks delivered: {Q1_ALL_DELIVERED:,}</span>
      <span class="pill pill-teal">Q3 · Post-launch night share: {Q3_NIGHT_SHARE_REF:.2f}%</span>
      <span class="pill">Active view: {len(df):,} orders · {w_start_txt}–{w_end_txt} · {city_chip} · {refund_cfg['short']}</span>
    </div>
    <div class="color-key">
      <span class="ck-title">Color Key:</span>
      <span class="ck-item"><span class="ck-dot" style="background:{NIGHT_COLOR}"></span>Night (00–03)</span>
      <span class="ck-item"><span class="ck-dot" style="background:{DAY_COLOR}"></span>Day (06–23)</span>
      <span class="ck-item"><span class="ck-dot" style="background:{LOSS_COLOR}"></span>Loss / Refund</span>
      <span class="ck-item"><span class="ck-dot" style="background:{GAIN_COLOR}"></span>Gain / Profit</span>
      <span class="ck-item"><span class="ck-dot" style="background:{CTRL_COLOR}"></span>Control (₹25 fee)</span>
      <span class="ck-item"><span class="ck-dot" style="background:{TRT_COLOR}"></span>Free delivery (₹0)</span>
    </div>
    """,
    unsafe_allow_html=True,
)

if df.empty:
    st.warning("No delivered orders match your current filters. Click **Reset all filters** in the sidebar.")
    st.stop()


# ---------------------------------------------------------------------------
# Top KPI Strip (All 6 M5 KPIs — delta_arrow="off" removes all bogus arrows!)
# ---------------------------------------------------------------------------
n_orders = len(df)
n_night = int(df["is_night"].sum())
n_day = n_orders - n_night
night_share = n_night / n_orders * 100.0 if n_orders > 0 else np.nan

gross_gmv = float(df["gmv"].sum())
net_gmv = float((df["gmv"] - df["refund_amount"]).sum())
aov_all = float(df["gmv"].mean())
aov_night = float(df.loc[df["is_night"], "gmv"].mean()) if n_night > 0 else np.nan
aov_day = float(df.loc[~df["is_night"], "gmv"].mean()) if n_day > 0 else np.nan

cm_all = float(df[cm_col].mean())
cm_night = float(df.loc[df["is_night"], cm_col].mean()) if n_night > 0 else np.nan
cm_day = float(df.loc[~df["is_night"], cm_col].mean()) if n_day > 0 else np.nan
var_cm_all = float((df[nr_col] - df["rider_cost"] - df["packaging_cost"]).mean())

rep_all, rep_n, rep_cust = calc_repeat_rate(df)
rep_night, rep_night_n, rep_night_cust = calc_repeat_rate(df[df["is_night"]])

ontime_all = float(df["on_time"].mean() * 100.0)
ontime_night = float(df.loc[df["is_night"], "on_time"].mean() * 100.0) if n_night > 0 else np.nan
ontime_day = float(df.loc[~df["is_night"], "on_time"].mean() * 100.0) if n_day > 0 else np.nan

r1c1, r1c2, r1c3 = st.columns(3)
with r1c1:
    st.metric(
        "Orders",
        f"{n_orders:,}",
        delta=f"Night share: {night_share:.2f}% ({n_night:,})",
        delta_color="off",
        delta_arrow="off",
        help="Count of cleaned, successfully delivered orders matching your filters. Q1 (all 16 weeks) = 316,981.",
    )
with r1c2:
    st.metric(
        "Gross GMV",
        fmt_inr_compact(gross_gmv),
        delta=f"Net after refunds: {fmt_inr_compact(net_gmv)}",
        delta_color="off",
        delta_arrow="off",
        help="GMV (Gross Merchandise Value) is total groceries sold before discounts and refunds. Net GMV subtracts refunded goods.",
    )
with r1c3:
    aov_sub = (
        f"Night {fmt_inr(aov_night)} · Day {fmt_inr(aov_day)}"
        if n_night > 0 and n_day > 0
        else ("Night-only view" if n_night > 0 else "Day-only view")
    )
    st.metric(
        "AOV (Average Order Value)",
        fmt_inr(aov_all),
        delta=aov_sub,
        delta_color="off",
        delta_arrow="off",
        help="Typical grocery basket size per delivered order before discounts. Smaller night baskets earn less 22% store margin.",
    )

r2c1, r2c2, r2c3 = st.columns(3)
with r2c1:
    cm_sub = (
        f"Night {fmt_inr(cm_night, signed=True)} · Day {fmt_inr(cm_day, signed=True)}"
        if n_night > 0 and n_day > 0
        else f"Before store rent: {fmt_inr(var_cm_all, signed=True)}"
    )
    st.metric(
        "Margin per Order",
        fmt_inr(cm_all),
        delta=cm_sub,
        delta_color="off",
        delta_arrow="off",
        help="Profit left per order after rider pay, packaging, and night dark-store rent. Negative means Zippto loses cash per order.",
    )
with r2c2:
    rep_label = "Repeat Rate (Night, ≥2)" if (n_night > 0 and n_day == 0) else "Repeat Rate (≥2 orders)"
    rep_sub = (
        f"Night adopters: {rep_night:.2f}% ({rep_night_n:,}/{rep_night_cust:,})"
        if n_night > 0 and n_day > 0
        else f"{rep_n:,} of {rep_cust:,} customers"
    )
    st.metric(
        rep_label,
        f"{rep_all:.2f}%" if pd.notna(rep_all) else "—",
        delta=rep_sub,
        delta_color="off",
        delta_arrow="off",
        help="Of customers who placed at least 1 order in this view, the % who came back for 2+ orders. Q8 measures post-launch night buyers (85.72%).",
    )
with r2c3:
    ot_sub = (
        f"Night {ontime_night:.2f}% (15m) · Day {ontime_day:.2f}% (10m)"
        if n_night > 0 and n_day > 0
        else ("15-min night SLA" if n_night > 0 else "10-min day SLA")
    )
    st.metric(
        "On-Time Delivery %",
        f"{ontime_all:.2f}%",
        delta=ot_sub,
        delta_color="off",
        delta_arrow="off",
        help="Share of orders delivered within the promised time. Note: night promises 15 min while day promises 10 min.",
    )

# Dynamic 1-sentence executive summary
if is_default_post and refund_sel.startswith("Literal cost_sheet"):
    takeaway = (
        "<strong>In plain English:</strong> Night orders represent <strong>16.89%</strong> of volume (dipping 10% across W9–W16) "
        "with loyal shoppers (<strong>85.72%</strong> reorder), <strong>but each night order loses ₹21.52</strong> "
        "(<em>−₹24.36 refund-adjusted M2</em>) while day earns <strong>+₹97.17</strong>. The free-delivery lift also faded to roughly zero by Week 8."
    )
elif n_night > 0 and n_day == 0:
    verdict_word = "loses" if cm_night < 0 else "earns"
    takeaway = (
        f"<strong>In plain English:</strong> This night-only slice covers <strong>{n_orders:,}</strong> orders "
        f"(avg basket <strong>{fmt_inr(aov_all)}</strong>). Each order <strong>{verdict_word} "
        f"{fmt_inr(abs(cm_night))}</strong> after riders, packaging, and store rent ({refund_cfg['short']})."
    )
elif n_night > 0:
    takeaway = (
        f"<strong>In plain English:</strong> In your selected view, night orders are <strong>{night_share:.2f}%</strong> "
        f"of volume and average <strong>{fmt_inr(cm_night)}</strong> per order vs <strong>{fmt_inr(cm_day)}</strong> during the day "
        f"({refund_cfg['short']})."
    )
else:
    takeaway = (
        f"<strong>In plain English:</strong> This day-only view covers <strong>{n_orders:,}</strong> orders "
        f"averaging <strong>{fmt_inr(aov_all)}</strong> per basket and <strong>{fmt_inr(cm_day)}</strong> profit per order "
        f"({refund_cfg['short']})."
    )
st.markdown(f'<div class="takeaway-box">{takeaway}</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# 4 Focused Executive Tabs
# ---------------------------------------------------------------------------
tab_overview, tab_econ, tab_exp, tab_ops = st.tabs(
    ["Overview", "Profit & Loss", "Free Delivery Test", "Ops & Data Trust"]
)


# ===========================================================================
# TAB 1: OVERVIEW & RECONCILIATION
# ===========================================================================
with tab_overview:
    col_l, col_r = st.columns([1.48, 1.0], gap="large")

    with col_l:
        wk = (
            df.groupby(["week_num", "is_night"], as_index=False, observed=True)
            .size()
            .rename(columns={"size": "orders"})
        )
        wk_piv = (
            wk.pivot(index="week_num", columns="is_night", values="orders")
            .fillna(0)
            .reindex(columns=[False, True], fill_value=0)
            .reset_index()
        )
        wk_piv.columns = ["week_num", "day_orders", "night_orders"]
        wk_piv["label"] = wk_piv["week_num"].apply(lambda w: f"W{int(w)}<br>{week_date_map[int(w)][0]}")
        show_wk_labels = len(wk_piv) <= 10

        night_active = wk_piv[wk_piv["night_orders"] > 0]
        if n_night > 0 and len(night_active) >= 2:
            n_first = float(night_active["night_orders"].iloc[0])
            n_last = float(night_active["night_orders"].iloc[-1])
            n_chg_pct = (n_last - n_first) / n_first * 100.0 if n_first > 0 else 0.0
            trend_word = "dipped" if n_chg_pct <= -3 else ("rose" if n_chg_pct >= 3 else "held near flat")
            if n_day > 0:
                wk_title = f"Night orders {trend_word} ({n_chg_pct:+.0f}%: {fmt_count_compact(n_first)} → {fmt_count_compact(n_last)}), shown beside Day"
            else:
                wk_title = f"Weekly Night Orders {trend_word} ({n_chg_pct:+.0f}%: {fmt_count_compact(n_first)} → {fmt_count_compact(n_last)})"
        elif n_night > 0:
            wk_title = "Weekly Night Orders (00–03 IST)"
        else:
            wk_title = "Weekly Day Orders (06–23 IST)"

        st.markdown(f"### {wk_title}")
        st.markdown(
            '<div class="guide-line">Side-by-side bars (not stacked) sit on the same zero baseline so you can compare Day and Night trends cleanly.</div>',
            unsafe_allow_html=True,
        )

        fig_wk = go.Figure()
        if n_day > 0:
            fig_wk.add_trace(
                go.Bar(
                    x=wk_piv["label"],
                    y=wk_piv["day_orders"],
                    name="Day (06–23)",
                    marker_color=DAY_COLOR,
                    text=[fmt_count_compact(v) if (show_wk_labels and v > 0) else "" for v in wk_piv["day_orders"]],
                    textposition="outside",
                    textfont=dict(size=10, color=TEXT_DARK),
                    hovertemplate="<b>%{x}</b><br>Day orders: %{y:,.0f}<extra></extra>",
                )
            )
        if n_night > 0:
            fig_wk.add_trace(
                go.Bar(
                    x=wk_piv["label"],
                    y=wk_piv["night_orders"],
                    name="Night (00–03)",
                    marker_color=NIGHT_COLOR,
                    text=[fmt_count_compact(v) if (show_wk_labels and v > 0) else "" for v in wk_piv["night_orders"]],
                    textposition="outside",
                    textfont=dict(size=10, color=NIGHT_COLOR),
                    hovertemplate="<b>%{x}</b><br>Night orders: %{y:,.0f}<extra></extra>",
                )
            )
        y_top_wk = float(max(wk_piv["day_orders"].max(), wk_piv["night_orders"].max(), 1))
        fig_wk.update_layout(
            barmode="group",
            bargap=0.26,
            bargroupgap=0.08,
            yaxis=dict(range=[0, y_top_wk * (1.20 if show_wk_labels else 1.12)]),
        )
        if 8 in wk_piv["week_num"].values and 9 in wk_piv["week_num"].values:
            idx_launch = list(wk_piv["week_num"]).index(9) - 0.5
            fig_wk.add_vline(
                x=idx_launch,
                line_dash="dash",
                line_color=LOSS_COLOR,
                line_width=1.6,
                annotation_text="Night Launch (28 Sep)",
                annotation_position="top",
                annotation_font=dict(size=11, color=LOSS_COLOR),
            )
        st.plotly_chart(style_fig(fig_wk, height=350, y_title="Delivered orders"), width="stretch")

    with col_r:
        city_gmv = (
            (df["gmv"] - df["refund_amount"])
            .groupby(df["city"], observed=True)
            .sum()
            .reset_index(name="net_gmv")
            .sort_values("net_gmv", ascending=True)
        )
        tot_net = float(city_gmv["net_gmv"].sum())
        bm_net = float(city_gmv.loc[city_gmv["city"].isin(HIGH_DENSITY_CITIES), "net_gmv"].sum())
        if len(city_sel) == 4 and tot_net > 0:
            gmv_title = f"Bengaluru & Mumbai drive {bm_net / tot_net * 100:.0f}% of Net GMV"
        else:
            top_city = city_gmv.iloc[-1]["city"]
            gmv_title = f"{top_city} leads Net GMV ({fmt_inr_compact(float(city_gmv.iloc[-1]['net_gmv']))})"

        st.markdown(f"### {gmv_title}")
        st.markdown(
            '<div class="guide-line">Sales after subtracting refunded goods, ranked highest to lowest. '
            'Axis and labels share the same ₹ Indian scale.</div>',
            unsafe_allow_html=True,
        )
        x_max_gmv = float(city_gmv["net_gmv"].max()) * 1.27
        t_vals, t_labels = indian_inr_ticks(x_max_gmv * 0.85, n_ticks=3)

        fig_city_gmv = go.Figure(
            go.Bar(
                x=city_gmv["net_gmv"],
                y=city_gmv["city"],
                orientation="h",
                marker_color=DAY_COLOR if n_day >= n_night else NIGHT_COLOR,
                text=[fmt_inr_compact(v) for v in city_gmv["net_gmv"]],
                textposition="outside",
                textfont=dict(size=11, color=TEXT_DARK),
                hovertemplate="<b>%{y}</b><br>Net GMV: ₹%{x:,.2f}<extra></extra>",
                showlegend=False,
            )
        )
        fig_city_gmv.update_layout(
            xaxis=dict(
                range=[0, x_max_gmv],
                tickmode="array",
                tickvals=t_vals,
                ticktext=t_labels,
            )
        )
        st.plotly_chart(
            style_fig(fig_city_gmv, height=350, x_title="Net GMV after refunds (₹)", show_legend=False),
            width="stretch",
        )

    # Live Answer-Key Reconciliation (pre-computed from unfiltered baseline once on load)
    with st.expander("Answer Key Check: verify against reports/answers.md (Q1–Q12)", expanded=False):
        st.caption(
            "Always evaluated on the **unfiltered baseline** (All 16 wks for Q1; Post-Launch since 28 Sep "
            "for Q2–Q9 & Q12; literal `cost_sheet.json` rule for Q6 + M2 Option B shown as Q6b) so parity holds regardless of sidebar filters."
        )
        st.dataframe(
            ANSWER_KEY_DF,
            hide_index=True,
            width="stretch",
        )
        st.caption("Q10 (`3,702` duplicate rows removed) and Q11 (`102,224` raw UTC rows) come from Stage 01 raw cleaning logs (`cleaning_log.csv`).")


# ===========================================================================
# TAB 2: PROFIT & LOSS (UNIT ECONOMICS + BREAK-EVEN HISTOGRAM)
# ===========================================================================
with tab_econ:
    wf_options = []
    if n_night > 0:
        wf_options.append("Night (00–03)")
    if n_day > 0:
        wf_options.append("Day (06–23)")

    wf_choice = st.radio(
        "Show per-order wallet waterfall for:",
        options=wf_options,
        horizontal=True,
        key="wf_choice",
    )
    wf_df = df[df["is_night"]] if wf_choice == "Night (00–03)" else df[~df["is_night"]]

    avg_goods_22 = float(0.22 * wf_df["gmv"].mean())
    avg_disc_22 = float(-0.22 * wf_df["discount"].mean())
    avg_ref_hit = float(-refund_cfg["refund_deduction_mult"] * wf_df["refund_amount"].mean())
    avg_fee = float(wf_df["delivery_fee"].mean())
    avg_rider = float(-wf_df["rider_cost"].mean())
    avg_pack = float(-wf_df["packaging_cost"].mean())
    avg_rent = float(-wf_df["night_store_cost"].mean())
    avg_cm = float(wf_df[cm_col].mean())

    wf_labels = [
        "22% of<br>GMV",
        "Promo<br>discount",
        "Refund<br>impact",
        "Delivery<br>fee",
        "Rider<br>pay",
        "Pack-<br>aging",
        "Night<br>store rent",
        "Profit /<br>order",
    ]
    wf_vals = [avg_goods_22, avg_disc_22, avg_ref_hit, avg_fee, avg_rider, avg_pack, avg_rent, avg_cm]
    wf_measures = ["relative"] * 7 + ["total"]

    # Compute running balance at every step so readers never guess where a bar floats
    running_bals: list[float] = []
    acc = 0.0
    for val, m in zip(wf_vals, wf_measures):
        if m == "total":
            running_bals.append(val)
        else:
            acc += val
            running_bals.append(acc)

    money_in = avg_goods_22 + avg_fee
    money_out = -(avg_disc_22 + avg_ref_hit + avg_rider + avg_pack + avg_rent)
    net_pill_color = LOSS_COLOR if avg_cm < 0 else GAIN_COLOR
    net_pill_bg = "#FFF1F2" if avg_cm < 0 else "#ECFDF5"
    net_pill_border = "#FECDD3" if avg_cm < 0 else "#A7F3D0"

    wf_verdict = "loses" if avg_cm < 0 else "earns"
    st.markdown(
        f"### Each {wf_choice.split()[0].lower()} order {wf_verdict} {fmt_inr(abs(avg_cm))} "
        f"({refund_cfg['short']})"
    )
    st.markdown(
        f"""
        <div class="pill-row" style="margin:2px 0 8px 0;">
          <span class="pill" style="background:{net_pill_bg};color:{TEXT_DARK};border-color:{net_pill_border};font-size:0.84rem;padding:5px 12px;">
            <strong style="color:{GAIN_COLOR};">Money in: {fmt_inr(money_in)}</strong>
            &nbsp;&minus;&nbsp;
            <strong style="color:{LOSS_COLOR};">Money out: {fmt_inr(money_out)}</strong>
            &nbsp;=&nbsp;
            <strong style="color:{net_pill_color};">{fmt_inr(avg_cm, signed=True)} / order</strong>
          </span>
        </div>
        <div class="guide-line">Follow left to right from the dashed <strong>₹0 break-even floor</strong>.
        Green bars add cash, red bars take cash away. Hover any step to see the exact running balance.
        The final bar is what Zippto keeps (green) or loses (red).</div>
        """,
        unsafe_allow_html=True,
    )

    final_color = LOSS_COLOR if avg_cm < 0 else GAIN_COLOR
    fig_wf = go.Figure(
        go.Waterfall(
            orientation="v",
            measure=wf_measures,
            x=wf_labels,
            y=wf_vals,
            text=[fmt_inr(v, signed=(m == "relative")) for v, m in zip(wf_vals, wf_measures)],
            textposition="outside",
            textfont=dict(size=11, color=TEXT_DARK),
            connector=dict(line=dict(color="#64748B", width=1.4, dash="dot")),
            increasing=dict(marker=dict(color=GAIN_COLOR)),
            decreasing=dict(marker=dict(color=LOSS_COLOR)),
            totals=dict(marker=dict(color=final_color)),
            customdata=running_bals,
            hovertemplate=(
                "<b>%{x}</b><br>Step: %{text}"
                "<br>Running balance: ₹%{customdata:,.2f}<extra></extra>"
            ),
        )
    )
    fig_wf.add_hline(
        y=0,
        line_color=TEXT_DARK,
        line_width=2.0,
        line_dash="dash",
    )
    fig_wf.add_annotation(
        x=1.01,
        xref="paper",
        y=0,
        yref="y",
        text="<b>₹0</b><br>break-even",
        showarrow=False,
        xanchor="left",
        yanchor="middle",
        align="left",
        font=dict(size=10.5, color=TEXT_DARK),
    )
    y_min_wf = min(min(running_bals), avg_cm, 0) - 24
    y_max_wf = max(max(running_bals), avg_goods_22 + avg_fee, 100) + 24
    fig_wf.update_layout(yaxis=dict(range=[y_min_wf, y_max_wf]))
    style_fig(fig_wf, height=370, y_title="₹ per delivered order", show_legend=False)
    fig_wf.update_layout(margin=dict(l=12, r=82, t=22, b=18))
    st.plotly_chart(
        fig_wf,
        width="stretch",
    )

    st.divider()

    # NEW #1: Two-Island Store-Night Histogram + Break-Even Lines
    sn_view = store_nights_all[
        store_nights_all["city"].isin(city_sel)
        & store_nights_all["week_num"].between(week_range[0], week_range[1])
    ]
    pn_mask_city = orders_all["is_post_launch"] & orders_all["is_night"] & orders_all["city"].isin(city_sel)
    var_cm_series = (
        orders_all.loc[pn_mask_city, nr_col]
        - orders_all.loc[pn_mask_city, "rider_cost"]
        - orders_all.loc[pn_mask_city, "packaging_cost"]
    )
    avg_var_blend = float(var_cm_series.mean()) if not var_cm_series.empty else np.nan
    ctrl_mask_city = pn_mask_city & (orders_all["experiment_group"] == "control")
    ctrl_var_25 = (
        float(
            (
                orders_all.loc[ctrl_mask_city, nr_col]
                - orders_all.loc[ctrl_mask_city, "rider_cost"]
                - orders_all.loc[ctrl_mask_city, "packaging_cost"]
            ).mean()
        )
        if ctrl_mask_city.any()
        else np.nan
    )
    be_blend = 2300.0 / avg_var_blend if (pd.notna(avg_var_blend) and avg_var_blend > 0) else np.nan
    be_25 = 2300.0 / ctrl_var_25 if (pd.notna(ctrl_var_25) and ctrl_var_25 > 0) else np.nan

    if not sn_view.empty and pd.notna(be_blend):
        pct_below_blend = float((sn_view["night_orders"] < be_blend).mean() * 100.0)
        n_below_blend = int((sn_view["night_orders"] < be_blend).sum())
        n_below_25 = int((sn_view["night_orders"] < be_25).sum()) if pd.notna(be_25) else 0
        pct_below_25 = float((sn_view["night_orders"] < be_25).mean() * 100.0) if pd.notna(be_25) else np.nan

        st.markdown(
            f"### {pct_below_blend:.1f}% of store-nights miss break-even "
            f"({n_below_blend:,} of {len(sn_view):,} below {be_blend:.1f} orders)"
        )
        st.markdown(
            '<div class="guide-line">Each bar counts how many dark-store nights landed at that order volume. '
            'Two separate islands appear: <strong>Gurugram/Hyderabad</strong> cluster far left (10–35 orders), '
            'while <strong>Bengaluru/Mumbai</strong> sit higher up near the ₹25 fee break-even line. '
            '<em>(Uses full post-launch night data for selected cities; ignores Time of day &amp; Experiment Group filters.)</em></div>',
            unsafe_allow_html=True,
        )

        fig_hist = go.Figure()
        sn_low = sn_view[sn_view["city"].isin(LOW_DENSITY_CITIES)]
        sn_high = sn_view[sn_view["city"].isin(HIGH_DENSITY_CITIES)]
        if not sn_low.empty:
            fig_hist.add_trace(
                go.Histogram(
                    x=sn_low["night_orders"],
                    name="GUR / HYD (lower density)",
                    marker_color=LOSS_COLOR,
                    opacity=0.82,
                    xbins=dict(start=8, end=70, size=2),
                    hovertemplate="Orders/night: %{x}<br>GUR/HYD store-nights: %{y}<extra></extra>",
                )
            )
        if not sn_high.empty:
            fig_hist.add_trace(
                go.Histogram(
                    x=sn_high["night_orders"],
                    name="BLR / MUM (higher density)",
                    marker_color=NIGHT_COLOR,
                    opacity=0.82,
                    xbins=dict(start=8, end=70, size=2),
                    hovertemplate="Orders/night: %{x}<br>BLR/MUM store-nights: %{y}<extra></extra>",
                )
            )
        fig_hist.update_layout(barmode="stack")
        if pd.notna(be_25):
            fig_hist.add_vline(
                x=be_25,
                line_dash="dash",
                line_color=CTRL_COLOR,
                line_width=2.0,
                annotation_text=f"Full ₹25 fee BE: {be_25:.1f}",
                annotation_position="top left",
                annotation_font=dict(size=11, color=CTRL_COLOR),
            )
        fig_hist.add_vline(
            x=be_blend,
            line_dash="dash",
            line_color=TEXT_DARK,
            line_width=2.0,
            annotation_text=f"Blended BE: {be_blend:.1f}",
            annotation_position="top right",
            annotation_font=dict(size=11, color=TEXT_DARK),
        )
        st.plotly_chart(
            style_fig(fig_hist, height=340, x_title="Night orders delivered in one store-night", y_title="Number of store-nights"),
            width="stretch",
        )
        st.caption(
            f"Under **{refund_cfg['short']}**: **{pct_below_25:.1f}%** ({n_below_25:,}/{len(sn_view):,}) fall below "
            f"full-₹25 break-even (**{be_25:.1f}** orders/night), and **{pct_below_blend:.1f}%** "
            f"({n_below_blend:,}/{len(sn_view):,}) fall below today's blended break-even (**{be_blend:.1f}**)."
        )

    st.divider()

    c_city, c_be = st.columns([1.1, 1.1], gap="large")
    with c_city:
        night_city_df = df[df["is_night"]]
        if night_city_df.empty:
            st.markdown("### Night Profit per Order by City (Q7)")
            st.info("No night orders in the current filter slice. Switch *Time of day* to `All hours` or `Night (00–03)`.")
        else:
            cn = (
                night_city_df.groupby("city", as_index=False, observed=True)
                .agg(
                    orders=("is_night", "size"),
                    cm_per_order=(cm_col, "mean"),
                    rent_per_order=("night_store_cost", "mean"),
                    total_cm=(cm_col, "sum"),
                )
                .sort_values("cm_per_order", ascending=True)
            )
            worst_city = cn.iloc[0]["city"]
            worst_val = float(cn.iloc[0]["cm_per_order"])
            st.markdown(f"### {worst_city} loses the most per night order ({fmt_inr(worst_val)}, Q7)")
            st.markdown(
                '<div class="guide-line">Bars left of ₹0 lose cash on every night order. '
                'Lower order volume spreads the fixed ₹2,300/night rent across fewer baskets.</div>',
                unsafe_allow_html=True,
            )
            bar_colors = [LOSS_COLOR if v < 0 else GAIN_COLOR for v in cn["cm_per_order"]]
            fig_cn = go.Figure(
                go.Bar(
                    x=cn["cm_per_order"],
                    y=cn["city"],
                    orientation="h",
                    marker_color=bar_colors,
                    text=[fmt_inr(v) for v in cn["cm_per_order"]],
                    textposition="outside",
                    textfont=dict(size=11, color=TEXT_DARK),
                    hovertemplate=(
                        "<b>%{y}</b><br>Profit/order: ₹%{x:,.2f}"
                        "<br>Store rent/order: ₹%{customdata[0]:,.2f}"
                        "<br>Total P&L: ₹%{customdata[1]:,.0f}<extra></extra>"
                    ),
                    customdata=np.stack([cn["rent_per_order"], cn["total_cm"]], axis=-1),
                    showlegend=False,
                )
            )
            fig_cn.add_vline(x=0, line_color=TEXT_DARK, line_width=1.8)
            x_pad_lo = min(cn["cm_per_order"].min() * 1.32, -15)
            x_pad_hi = max(cn["cm_per_order"].max() * 1.25, 10)
            fig_cn.update_layout(xaxis=dict(range=[x_pad_lo, x_pad_hi]))
            st.plotly_chart(
                style_fig(fig_cn, height=290, x_title=f"CM per night order (₹, {refund_cfg['short']})", show_legend=False),
                width="stretch",
            )

    with c_be:
        st.markdown("### City Break-Even Summary (Why Density Wins)")
        if sn_view.empty:
            st.info("Switch *Time period* to Post-Launch or All 16 Weeks to inspect store-nights (W9–W16).")
        else:
            be_tbl = (
                sn_view.groupby("city", as_index=False, observed=True)
                .agg(
                    avg_ord=("night_orders", "mean"),
                    min_ord=("night_orders", "min"),
                    max_ord=("night_orders", "max"),
                    below_blend=("night_orders", lambda s: float((s < be_blend).mean() * 100.0) if pd.notna(be_blend) else np.nan),
                )
                .sort_values("avg_ord", ascending=False)
            )
            be_tbl["Min–Max"] = be_tbl.apply(lambda r: f"{int(r.min_ord)}–{int(r.max_ord)}", axis=1)
            be_tbl["Avg / night"] = be_tbl["avg_ord"].round(1)
            be_tbl["% below blended BE"] = be_tbl["below_blend"].apply(lambda v: f"{v:.1f}%" if pd.notna(v) else "—")
            be_tbl["Clears full ₹25?"] = be_tbl["avg_ord"].apply(
                lambda x: "✅ Yes" if (pd.notna(be_25) and x >= be_25) else "❌ No"
            )
            clear_cities = be_tbl.loc[be_tbl["avg_ord"] >= be_25, "city"].astype(str).tolist() if pd.notna(be_25) else []
            if not clear_cities:
                be_lead = f"Under <strong>{refund_cfg['short']}</strong> (full-₹25 BE = <strong>{be_25:.1f}</strong>), <strong>no city averages enough orders</strong> to clear break-even."
            elif len(clear_cities) == len(be_tbl):
                be_lead = f"Under <strong>{refund_cfg['short']}</strong> (full-₹25 BE = <strong>{be_25:.1f}</strong>), <strong>all selected cities clear break-even</strong> on average."
            else:
                be_lead = f"Under <strong>{refund_cfg['short']}</strong> (full-₹25 BE = <strong>{be_25:.1f}</strong>), only <strong>{' &amp; '.join(clear_cities)}</strong> average enough orders to clear break-even."
            st.markdown(
                f'<div class="guide-line">Every open night store pays <strong>₹2,300/night</strong> fixed rent. {be_lead} '
                '<em>(Assumes demand holds steady if ₹25 applies to everyone.)</em></div>',
                unsafe_allow_html=True,
            )
            st.dataframe(
                be_tbl[["city", "Avg / night", "Min–Max", "% below blended BE", "Clears full ₹25?"]].rename(
                    columns={"city": "City"}
                ),
                hide_index=True,
                width="stretch",
            )
            st.caption(
                f"Before-rent margin per night order ({refund_cfg['short']}): "
                f"**{fmt_inr(avg_var_blend)}** blended (BE **{be_blend:.1f}**) · "
                f"**{fmt_inr(ctrl_var_25)}** at full ₹25 fee (BE **{be_25:.1f}**, assuming steady demand). "
                "Break-even ignores Time of day & Experiment Group filters."
            )

    with st.expander("Plain-English guide: Variable vs. Loaded margin & store-night rent", expanded=False):
        ctrl_pn_all = orders_all.loc[
            orders_all["is_post_launch"] & orders_all["is_night"] & (orders_all["experiment_group"] == "control")
        ]
        ctrl_city_vcm = (
            (ctrl_pn_all[nr_col] - ctrl_pn_all["rider_cost"] - ctrl_pn_all["packaging_cost"])
            .groupby(ctrl_pn_all["city"], observed=True)
            .mean()
        )
        ctrl_rng = f"₹{ctrl_city_vcm.min():.0f}–₹{ctrl_city_vcm.max():.0f}"
        if cm_col == "cm_no_refund":
            prof_line = "**1 of 16 stores is profitable today** at the blended mix (`₹25` + `₹0`): Bengaluru store `SBEN01` earns `+₹637` (`+₹0.25`/order) under the literal rule."
        else:
            prof_line = "**0 of 16 stores are profitable today** at the blended mix (`₹25` + `₹0`) once refunds are deducted."
        st.markdown(
            f"""
            - **Fixed night store rent (`₹2,300` per store, per night):** Staff, lights, and dark-store overhead happen every night (`16 stores × 56 nights = 896 store-nights = ₹20.61 L`). Zero nights were empty (`10` min, `31.0` median, `66` max).
            - **Loaded Margin (includes rent):** Answers *"should this city stay open at night?"*
            - **Variable Margin (before rent):** Answers *"should we waive the ₹25 delivery fee?"* Because rent does not change when one user gets free delivery, Variable Margin keeps the A/B test fair.
            - {prof_line} Control (`₹25`) variable margin ({refund_cfg['short']}) is nearly identical across all 4 cities (`{ctrl_rng}`), suggesting **order density**, not price sensitivity, drives city profitability.
            """
        )


# ===========================================================================
# TAB 3: FREE DELIVERY TEST (A/B EXPERIMENT + TWO-PANEL CI EFFECT PLOT)
# ===========================================================================
with tab_exp:
    u_scope = users_all.loc[users_all["city"].isin(city_sel)]
    pn_scope = orders_all.loc[
        orders_all["is_post_launch"] & orders_all["is_night"] & orders_all["city"].isin(city_sel),
        ["customer_id", "post_week", nr_col, "rider_cost", "packaging_cost"],
    ].copy()
    pn_scope["var_cm"] = pn_scope[nr_col] - pn_scope["rider_cost"] - pn_scope["packaging_cost"]

    pn_agg = (
        pn_scope.groupby("customer_id", as_index=False)
        .agg(pn_orders=("post_week", "size"), pn_var_cm=("var_cm", "sum"))
    )
    u_exp = u_scope.merge(pn_agg, on="customer_id", how="left").fillna({"pn_orders": 0.0, "pn_var_cm": 0.0})
    t_u = u_exp[u_exp["experiment_group"] == "free_delivery"]
    c_u = u_exp[u_exp["experiment_group"] == "control"]

    q12_t_ord = float(t_u["pn_orders"].mean())
    q12_c_ord = float(c_u["pn_orders"].mean())
    q12_pct = (q12_t_ord - q12_c_ord) / q12_c_ord * 100.0 if q12_c_ord > 0 else np.nan
    ord_diff, ord_lo, ord_hi, p_ord, _ = welch_ci(t_u["pn_orders"].to_numpy(float), c_u["pn_orders"].to_numpy(float))

    vcm_t = float(t_u["pn_var_cm"].mean())
    vcm_c = float(c_u["pn_var_cm"].mean())
    vcm_diff, vcm_lo, vcm_hi, p_vcm, _ = welch_ci(t_u["pn_var_cm"].to_numpy(float), c_u["pn_var_cm"].to_numpy(float))

    rep_t_pct = float((t_u.loc[t_u["pn_orders"] > 0, "pn_orders"] >= 2).mean() * 100.0) if (t_u["pn_orders"] > 0).any() else np.nan
    rep_c_pct = float((c_u.loc[c_u["pn_orders"] > 0, "pn_orders"] >= 2).mean() * 100.0) if (c_u["pn_orders"] > 0).any() else np.nan

    st.markdown(
        f"### Free delivery lifts orders {q12_pct:+.1f}%, but loses {fmt_inr(abs(vcm_diff))} per user in variable profit"
    )
    st.markdown(
        f'<div class="guide-line">On 28 Sep 2026, Zippto flipped a fair coin across <strong>{len(u_exp):,} assigned customers</strong> '
        f'(all users in selected cities, including non-orders): half paid <strong>₹0</strong> and half paid <strong>₹25</strong>. '
        f'<em>(Always uses full post-launch W9–W16 &amp; both arms to preserve A/B validity; ignores Week, Time of day &amp; Group filters.)</em></div>',
        unsafe_allow_html=True,
    )

    e1, e2, e3 = st.columns(3)
    with e1:
        st.metric(
            "Night Orders / User (Q12)",
            f"{q12_t_ord:.4f}",
            delta=f"{q12_pct:+.2f}% vs Control ({q12_c_ord:.4f})",
            delta_color="off",
            delta_arrow="off",
            help=f"Average night orders per assigned user ({len(u_exp):,} users). Welch p = {p_ord:.2e}.",
        )
    with e2:
        st.metric(
            "Night Var. Profit / User",
            fmt_inr(vcm_t),
            delta=f"{fmt_inr(vcm_diff, signed=True)} vs Control ({fmt_inr(vcm_c)})",
            delta_color="off",
            delta_arrow="off",
            help=f"Profit per assigned user BEFORE fixed store rent ({refund_cfg['short']}). Welch p = {p_vcm:.2e}.",
        )
    with e3:
        st.metric(
            "Repeat Rate (paying ₹25!)",
            f"{rep_c_pct:.2f}%",
            delta=f"Free delivery: {rep_t_pct:.2f}% ({rep_t_pct - rep_c_pct:+.2f} pp)",
            delta_color="off",
            delta_arrow="off",
            help="Most night buyers came back even when paying ₹25, meaning free delivery mostly paid for 'sure things' who would order anyway.",
        )

    # NEW #2: Two-Panel Effect Plot (Dot + 95% CI Error Bars — separate units!)
    ord_sig = bool(ord_lo > 0 or ord_hi < 0)
    cm_sig = bool(vcm_lo > 0 or vcm_hi < 0)
    if ord_sig and cm_sig:
        ci_note = "Neither bar touches the dashed <strong>0 (no effect)</strong> line."
    elif not ord_sig and cm_sig:
        ci_note = (
            f"Note: in this city slice, the <strong>orders</strong> bar crosses <strong>0</strong> "
            f"(95% CI [{ord_lo:+.3f}, {ord_hi:+.3f}]: not statistically clear), "
            "while <strong>profit</strong> stays clearly below <strong>0</strong>."
        )
    elif ord_sig and not cm_sig:
        ci_note = (
            f"Note: in this city slice, <strong>orders</strong> stays above <strong>0</strong>, "
            f"while <strong>profit</strong> crosses <strong>0</strong> (95% CI [{fmt_inr(vcm_lo, signed=True)}, {fmt_inr(vcm_hi, signed=True)}])."
        )
    else:
        ci_note = "Both bars cross the dashed <strong>0 (no effect)</strong> line in this slice."

    ord_dot_col = GAIN_COLOR if ord_sig else CTRL_COLOR

    st.markdown("### More orders ≠ more profit (95% confidence ranges)")
    st.markdown(
        '<div class="guide-line">Each dot shows the average change from waiving the ₹25 fee, with its 95% uncertainty bar. '
        'Separate panels are used because the left measures <strong>orders</strong> and the right measures <strong>rupees</strong>. '
        f'{ci_note}</div>',
        unsafe_allow_html=True,
    )
    ep_l, ep_r = st.columns(2, gap="large")
    with ep_l:
        fig_eff_ord = go.Figure()
        fig_eff_ord.add_vline(x=0, line_dash="dash", line_color=TEXT_DARK, line_width=1.8)
        fig_eff_ord.add_trace(
            go.Scatter(
                x=[ord_diff],
                y=["Night orders<br>per user"],
                mode="markers+text",
                marker=dict(size=14, color=ord_dot_col, line=dict(color="#FFFFFF", width=2)),
                error_x=dict(
                    type="data",
                    symmetric=False,
                    array=[ord_hi - ord_diff],
                    arrayminus=[ord_diff - ord_lo],
                    color=ord_dot_col,
                    thickness=3,
                    width=8,
                ),
                text=[f"{ord_diff:+.3f} ({q12_pct:+.1f}%)"],
                textposition="top center",
                textfont=dict(size=12, color=ord_dot_col),
                hovertemplate=(
                    "<b>Night orders / user (Free − Ctrl)</b><br>"
                    f"Diff: {ord_diff:+.4f}<br>95% CI: [{ord_lo:+.4f}, {ord_hi:+.4f}]<br>"
                    f"p = {p_ord:.2e}<extra></extra>"
                ),
                showlegend=False,
            )
        )
        ord_span = max(abs(ord_hi), abs(ord_lo), 0.05) * 1.38
        fig_eff_ord.update_layout(
            xaxis=dict(range=[-ord_span * 0.45, ord_span]),
            yaxis=dict(showgrid=False),
        )
        st.plotly_chart(
            style_fig(fig_eff_ord, height=190, x_title="Panel A: Change in orders / assigned user", show_legend=False),
            width="stretch",
        )

    with ep_r:
        fig_eff_cm = go.Figure()
        fig_eff_cm.add_vline(x=0, line_dash="dash", line_color=TEXT_DARK, line_width=1.8)
        cm_dot_col = LOSS_COLOR if vcm_diff < 0 else GAIN_COLOR
        fig_eff_cm.add_trace(
            go.Scatter(
                x=[vcm_diff],
                y=["Night var. profit<br>per user (₹)"],
                mode="markers+text",
                marker=dict(size=14, color=cm_dot_col, line=dict(color="#FFFFFF", width=2)),
                error_x=dict(
                    type="data",
                    symmetric=False,
                    array=[vcm_hi - vcm_diff],
                    arrayminus=[vcm_diff - vcm_lo],
                    color=cm_dot_col,
                    thickness=3,
                    width=8,
                ),
                text=[f"{fmt_inr(vcm_diff, signed=True)} / user"],
                textposition="top center",
                textfont=dict(size=12, color=cm_dot_col),
                hovertemplate=(
                    "<b>Night var. profit / user (Free − Ctrl)</b><br>"
                    f"Diff: {fmt_inr(vcm_diff, signed=True)}<br>95% CI: [{fmt_inr(vcm_lo, signed=True)}, {fmt_inr(vcm_hi, signed=True)}]<br>"
                    f"p = {p_vcm:.2e}<extra></extra>"
                ),
                showlegend=False,
            )
        )
        cm_span = max(abs(vcm_lo), abs(vcm_hi), 5.0) * 1.38
        fig_eff_cm.update_layout(
            xaxis=dict(range=[-cm_span, cm_span * 0.45]),
            yaxis=dict(showgrid=False),
        )
        st.plotly_chart(
            style_fig(fig_eff_cm, height=190, x_title="Panel B: Change in variable profit / assigned user (₹)", show_legend=False),
            width="stretch",
        )

    st.divider()

    ec1, ec2 = st.columns([1.3, 1.0], gap="large")
    with ec1:
        wk_rows = []
        for wk_i in range(1, 9):
            wc = (
                pn_scope[pn_scope["post_week"] == wk_i]
                .groupby("customer_id")
                .size()
                .rename("w_ord")
                .reset_index()
            )
            wu = u_scope.merge(wc, on="customer_id", how="left").fillna({"w_ord": 0.0})
            tv = wu.loc[wu["experiment_group"] == "free_delivery", "w_ord"].to_numpy(float)
            cv = wu.loc[wu["experiment_group"] == "control", "w_ord"].to_numpy(float)
            diff, lo, hi, pv, se = welch_ci(tv, cv)
            cm = cv.mean()
            mde_pct = float((stats.norm.ppf(0.975) + stats.norm.ppf(0.80)) * se / cm * 100.0) if cm > 0 else np.nan
            wk_rows.append(
                {
                    "week": f"W{wk_i}",
                    "lift_pct": diff / cm * 100.0 if cm > 0 else 0.0,
                    "ci_lo_pct": lo / cm * 100.0 if cm > 0 else 0.0,
                    "ci_hi_pct": hi / cm * 100.0 if cm > 0 else 0.0,
                    "err_plus": (hi - diff) / cm * 100.0 if cm > 0 else 0.0,
                    "err_minus": (diff - lo) / cm * 100.0 if cm > 0 else 0.0,
                    "p_val": pv,
                    "mde_pct": mde_pct,
                }
            )
        wk_nov = pd.DataFrame(wk_rows)
        w1_row, w8_row = wk_nov.iloc[0], wk_nov.iloc[-1]

        w1_lbl = f"{w1_row['lift_pct']:+.2f}%" if abs(w1_row["lift_pct"]) < 0.5 else f"{w1_row['lift_pct']:+.1f}%"
        w8_lbl = f"{w8_row['lift_pct']:+.2f}%" if abs(w8_row["lift_pct"]) < 0.5 else f"{w8_row['lift_pct']:+.1f}%"
        st.markdown(f"### Novelty faded: {w1_lbl} in W1 → {w8_lbl} in W8")
        st.markdown(
            '<div class="guide-line">Extra night orders % from free delivery each week, with 95% confidence bars. '
            'Once the bar crosses <strong>0%</strong>, we cannot tell the lift apart from zero.</div>',
            unsafe_allow_html=True,
        )
        fig_nov = go.Figure()
        fig_nov.add_hline(y=0, line_dash="dash", line_color=TEXT_DARK, line_width=1.4)
        fig_nov.add_trace(
            go.Scatter(
                x=wk_nov["week"],
                y=wk_nov["lift_pct"],
                name="Weekly % lift (with 95% CI)",
                mode="lines+markers+text",
                line=dict(color=TRT_COLOR, width=2.8),
                marker=dict(size=9, color=TRT_COLOR),
                text=[f"{v:+.2f}%" if abs(v) < 0.5 else f"{v:+.1f}%" for v in wk_nov["lift_pct"]],
                textposition="top center",
                textfont=dict(size=11, color=TEXT_DARK),
                error_y=dict(
                    type="data",
                    symmetric=False,
                    array=wk_nov["err_plus"],
                    arrayminus=wk_nov["err_minus"],
                    color="#94A3B8",
                    thickness=1.7,
                ),
                hovertemplate="<b>%{x}</b><br>Lift: %{y:+.2f}%<br>p-value: %{customdata:.4f}<extra></extra>",
                customdata=wk_nov["p_val"],
            )
        )
        y_lo_nov = min(-18, float(wk_nov["ci_lo_pct"].min()) - 6)
        y_hi_nov = max(56, float(wk_nov["ci_hi_pct"].max()) + 12)
        fig_nov.update_layout(yaxis=dict(range=[y_lo_nov, y_hi_nov]))
        st.plotly_chart(style_fig(fig_nov, height=340, y_title="% lift in night orders / user"), width="stretch")
        st.caption(
            f"Week 8 precision check: **{w8_row['lift_pct']:+.2f}%** "
            f"(p = **{w8_row['p_val']:.3f}**, 95% CI **[{w8_row['ci_lo_pct']:+.1f}%, {w8_row['ci_hi_pct']:+.1f}%]**, "
            f"80% MDE = **{w8_row['mde_pct']:.1f}%**)."
        )

    with ec2:
        st.markdown("### Free delivery lost profit in every city")
        st.markdown(
            '<div class="guide-line">Night <strong>variable profit / user</strong> (before store rent) by city. '
            'No hidden city winner exists: Control (₹25) beats Free (₹0) everywhere.</div>',
            unsafe_allow_html=True,
        )
        cv_rows = []
        for city in [c for c in CITY_ORDER if c in city_sel]:
            cu = u_exp[u_exp["city"] == city]
            c_val = float(cu.loc[cu["experiment_group"] == "control", "pn_var_cm"].mean())
            t_val = float(cu.loc[cu["experiment_group"] == "free_delivery", "pn_var_cm"].mean())
            cv_rows.append({"city": city, "control": c_val, "free_delivery": t_val})
        cv_df = pd.DataFrame(cv_rows)
        fig_cv = go.Figure()
        fig_cv.add_trace(
            go.Bar(
                x=cv_df["city"],
                y=cv_df["control"],
                name="Control (₹25 fee)",
                marker_color=CTRL_COLOR,
                text=[f"₹{v:.0f}" for v in cv_df["control"]],
                textposition="outside",
                textfont=dict(size=11, color=TEXT_DARK),
                hovertemplate="<b>%{x}: Control (₹25)</b><br>₹%{y:,.2f} / user<extra></extra>",
            )
        )
        fig_cv.add_trace(
            go.Bar(
                x=cv_df["city"],
                y=cv_df["free_delivery"],
                name="Free delivery (₹0)",
                marker_color=TRT_COLOR,
                text=[f"₹{v:.0f}" for v in cv_df["free_delivery"]],
                textposition="outside",
                textfont=dict(size=11, color=TEXT_DARK),
                hovertemplate="<b>%{x}: Free delivery (₹0)</b><br>₹%{y:,.2f} / user<extra></extra>",
            )
        )
        fig_cv.update_layout(barmode="group", yaxis=dict(range=[0, max(cv_df["control"].max(), 45) * 1.26]))
        st.plotly_chart(style_fig(fig_cv, height=340, y_title="Night var. profit / user (₹)"), width="stretch")

    with st.expander("Plain-English guide: Why could the A/B test still be misleading?", expanded=False):
        st.markdown(
            f"""
            - **Novelty decay (biggest catch):** The headline **`+14.85%`** (`Q12`) is an 8-week average pulled up by Week 1 excitement (`+36.6%`). In this view, Week 8 was **`{w8_row['lift_pct']:+.2f}%`** (`95% CI [{w8_row['ci_lo_pct']:+.1f}%, {w8_row['ci_hi_pct']:+.1f}%]`, `80% MDE = {w8_row['mde_pct']:.1f}%`): this rules out any steady lift big enough to pay back waiving `₹25`.
            - **Subsidizing "sure things":** **`{rep_c_pct:.1f}%`** of Control night shoppers in this view reordered even while paying `₹25`, so blanket `₹0` delivery mostly gave free money to customers who would order anyway.
            - **Randomization check passed (with one small note):** `21,098` vs `20,902` (`SRM p = 0.34`). Pre-launch conversion was slightly higher in Free Delivery (`+1.05 pp`, `p = 0.0017`), so we ran regression controls and every conclusion held (`−₹6.80` total var CM/user, `p = 0.011`).
            - **Shared riders & stores (`SUTVA`):** Both arms share 16 dark stores and 240 riders: extra free-delivery demand can slightly slow Control deliveries (`3.93%` vs `4.24%` night cancel rate).
            - **8-week limit:** 56 nights cannot observe 6–12 month retention or churn if `₹25` returns.
            - **Multiple testing:** Across 30 tests, all **17** significant findings survive **Benjamini-Hochberg FDR (`q < 0.05`)**.
            """
        )


# ===========================================================================
# TAB 4: OPS & DATA TRUST (EXPLICIT LEGENDS + FLAT LABELS + 00h→03h NOTE)
# ===========================================================================
with tab_ops:
    # Dynamic midnight drop callout (computed live from the active slice)
    if n_night > 0:
        hr_cnt = (
            df[df["is_night"]]
            .groupby("hour_ist", observed=True)
            .size()
            .to_dict()
        )
        c00 = hr_cnt.get(0, 0)
        c03 = hr_cnt.get(3, 0)
        if c00 > 0 and 3 in hr_cnt:
            drop_pct = (1.0 - c03 / c00) * 100.0
            st.markdown(
                f'<div class="callout-soft"><strong>Late-night volume drop-off:</strong> '
                f'Orders fall <strong>{drop_pct:.0f}%</strong> from midnight to 3 AM '
                f'(<strong>00h: {c00:,}</strong> → <strong>01h: {hr_cnt.get(1, 0):,}</strong> → '
                f'<strong>02h: {hr_cnt.get(2, 0):,}</strong> → <strong>03h: {c03:,}</strong>), '
                f'yet stores still pay full fixed rent for all 4 hours.</div>',
                unsafe_allow_html=True,
            )

    hb_present = [b for b in HOUR_BAND_ORDER if b in df["hour_band"].unique()]
    oc1, oc2 = st.columns(2, gap="large")

    with oc1:
        st.markdown("### Night looks more on-time only due to a looser 15-min SLA")
        st.markdown(
            '<div class="guide-line">Night promises <strong>15 min</strong> while Day promises <strong>10 min</strong>: '
            'actual night trips average ~12.5 min vs ~9.1 min by day. Bar labels show <strong>on-time % (avg min)</strong>.</div>',
            unsafe_allow_html=True,
        )
        hb = (
            df.groupby("hour_band", as_index=False, observed=True)
            .agg(
                orders=("is_night", "size"),
                on_time_pct=("on_time", lambda s: float(s.mean() * 100.0)),
                avg_min=("delivered_minutes", "mean"),
                is_night=("is_night", "first"),
            )
        )
        hb["hour_band"] = pd.Categorical(hb["hour_band"].astype(str), categories=hb_present, ordered=True)
        hb = hb.sort_values("hour_band")
        hb["short_lbl"] = hb["hour_band"].astype(str).map(SHORT_BAND_LABEL)

        fig_ot = go.Figure()
        hb_n = hb[hb["is_night"]]
        hb_d = hb[~hb["is_night"]]
        if not hb_n.empty:
            fig_ot.add_trace(
                go.Bar(
                    x=hb_n["short_lbl"],
                    y=hb_n["on_time_pct"],
                    name="Night (15-min SLA)",
                    marker_color=NIGHT_COLOR,
                    text=[f"{v:.0f}%<br>({m:.1f}m)" for v, m in zip(hb_n["on_time_pct"], hb_n["avg_min"])],
                    textposition="outside",
                    textfont=dict(size=10, color=TEXT_DARK),
                    hovertemplate="<b>%{x}</b><br>On-time: %{y:.2f}%<br>Avg trip: %{customdata:.2f} min<extra></extra>",
                    customdata=hb_n["avg_min"],
                )
            )
        if not hb_d.empty:
            fig_ot.add_trace(
                go.Bar(
                    x=hb_d["short_lbl"],
                    y=hb_d["on_time_pct"],
                    name="Day (10-min SLA)",
                    marker_color=DAY_COLOR,
                    text=[f"{v:.0f}%<br>({m:.1f}m)" for v, m in zip(hb_d["on_time_pct"], hb_d["avg_min"])],
                    textposition="outside",
                    textfont=dict(size=10, color=TEXT_DARK),
                    hovertemplate="<b>%{x}</b><br>On-time: %{y:.2f}%<br>Avg trip: %{customdata:.2f} min<extra></extra>",
                    customdata=hb_d["avg_min"],
                )
            )
        fig_ot.update_layout(
            xaxis=dict(categoryorder="array", categoryarray=[SHORT_BAND_LABEL[b] for b in hb_present]),
            yaxis=dict(range=[0, 114]),
        )
        st.plotly_chart(style_fig(fig_ot, height=355, y_title="On-time % (bar = avg min)"), width="stretch")

    with oc2:
        if n_night > 0 and n_day > 0:
            n_gmv_tot = float(df.loc[df["is_night"], "gmv"].sum())
            d_gmv_tot = float(df.loc[~df["is_night"], "gmv"].sum())
            n_rr = float(df.loc[df["is_night"], "refund_amount"].sum() / n_gmv_tot * 100.0) if n_gmv_tot > 0 else 0.0
            d_rr = float(df.loc[~df["is_night"], "refund_amount"].sum() / d_gmv_tot * 100.0) if d_gmv_tot > 0 else 0.0
            rel_rr = (n_rr / d_rr - 1.0) * 100.0 if d_rr > 0 else 0.0
            rf_title = f"True night refund rate is {rel_rr:.0f}% higher than day ({n_rr:.2f}% vs {d_rr:.2f}%, Q9)" if rel_rr >= 0 else f"True night refund rate is {abs(rel_rr):.0f}% lower than day ({n_rr:.2f}% vs {d_rr:.2f}%, Q9)"
        elif n_night > 0:
            n_gmv_tot = float(df["gmv"].sum())
            n_rr = float(df["refund_amount"].sum() / n_gmv_tot * 100.0) if n_gmv_tot > 0 else 0.0
            rf_title = f"True night refund rate: {n_rr:.2f}% by hour band (Q9)"
        else:
            d_gmv_tot = float(df["gmv"].sum())
            d_rr = float(df["refund_amount"].sum() / d_gmv_tot * 100.0) if d_gmv_tot > 0 else 0.0
            rf_title = f"Day refund rate: {d_rr:.2f}% by hour band (Q9)"

        st.markdown(f"### {rf_title}")
        st.markdown(
            '<div class="guide-line">Share of grocery GMV refunded, linked back to the <strong>original order time</strong>. '
            'Fixing a +6 hr refund-clock lag prevented blaming night for daytime refunds (raw clock showed 3.71% vs true 2.72%).</div>',
            unsafe_allow_html=True,
        )
        rf = (
            df.groupby("hour_band", as_index=False, observed=True)
            .agg(
                gmv=("gmv", "sum"),
                ref=("refund_amount", "sum"),
                is_night=("is_night", "first"),
            )
        )
        rf["ref_rate"] = rf["ref"] / rf["gmv"] * 100.0
        rf["hour_band"] = pd.Categorical(rf["hour_band"].astype(str), categories=hb_present, ordered=True)
        rf = rf.sort_values("hour_band")
        rf["short_lbl"] = rf["hour_band"].astype(str).map(SHORT_BAND_LABEL)

        fig_rf = go.Figure()
        rf_n = rf[rf["is_night"]]
        rf_d = rf[~rf["is_night"]]
        if not rf_n.empty:
            fig_rf.add_trace(
                go.Bar(
                    x=rf_n["short_lbl"],
                    y=rf_n["ref_rate"],
                    name="Night (higher refund)",
                    marker_color=LOSS_COLOR,
                    text=[f"{v:.2f}%" for v in rf_n["ref_rate"]],
                    textposition="outside",
                    textfont=dict(size=10, color=TEXT_DARK),
                    hovertemplate="<b>%{x}</b><br>Refund rate: %{y:.2f}%<extra></extra>",
                )
            )
        if not rf_d.empty:
            fig_rf.add_trace(
                go.Bar(
                    x=rf_d["short_lbl"],
                    y=rf_d["ref_rate"],
                    name="Day (baseline)",
                    marker_color=CTRL_COLOR,
                    text=[f"{v:.2f}%" for v in rf_d["ref_rate"]],
                    textposition="outside",
                    textfont=dict(size=10, color=TEXT_DARK),
                    hovertemplate="<b>%{x}</b><br>Refund rate: %{y:.2f}%<extra></extra>",
                )
            )
        fig_rf.update_layout(
            xaxis=dict(categoryorder="array", categoryarray=[SHORT_BAND_LABEL[b] for b in hb_present]),
            yaxis=dict(range=[0, max(rf["ref_rate"].max() * 1.28, 3.6)]),
        )
        st.plotly_chart(style_fig(fig_rf, height=355, y_title="Refunded GMV (% of GMV)"), width="stretch")

    st.divider()
    tc1, tc2 = st.columns(2, gap="large")
    with tc1:
        st.markdown("### Why You Can Trust These Numbers")
        st.markdown(
            """
            - **Raw files untouched:** SHA-256 checksums match all 7 source files (`data/raw/README.md`).
            - **6 data traps fixed before analysis:** `102,224` UTC rows shifted `+5:30` to IST, `20,665` trailing-space city spellings fixed, `3,702` duplicate `order_id`s removed (`Q10`), `900` `C_TEST_QA` test orders dropped, `10,005` `+6h`-lagged refunds linked to parent orders (`56` true nights, not `57`).
            - **Exact double-entry math:** Night store rent (`896 × ₹2,300 = ₹20,60,800.00`) and profit waterfalls reconcile to **`₹0.000000`**.
            - **Two-engine cross-checks:** `12/12` DuckDB SQL answers match pandas, and Stage 04 metrics match DuckDB to `0.00004`.
            """
        )
    with tc2:
        st.markdown("### Plain-English Glossary (6 Key Terms)")
        st.markdown(
            """
            - **GMV:** Total grocery bill value sold (before discounts and refunds).
            - **AOV:** Average Order Value (typical basket size per order).
            - **Contribution Margin (CM):** Cash left per order after rider pay, packaging, and store rent.
            - **SLA (On-Time %):** Promised delivery clock (`10 min` day, `15 min` night).
            - **SRM:** Sample Ratio Mismatch (checks whether the 50/50 split was fair).
            - **Novelty Decay:** Early launch excitement that fades once customers get used to a perk.
            """
        )


# ---------------------------------------------------------------------------
# Quiet Footer
# ---------------------------------------------------------------------------
st.divider()
st.caption(
    "Source: Zippto Night-Owl cleaned Parquet tables (`3 Aug – 22 Nov 2026`, 16 complete weeks) · "
    "Read-only dashboard: no cleaning is recomputed inside this app · "
    f"Active refund rule: {refund_cfg['short']}."
)
