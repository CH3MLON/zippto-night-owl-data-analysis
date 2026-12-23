"""Stage 02 unit economics & margin waterfall for Zippto Night-Owl (M2, Q6, Q7).

Run from workspace root or repo root:
    python zippto-night-owl/src/economics.py
    python src/economics.py

Reads only cleaned Parquet tables plus cost/store reference files (never raw
orders.csv or experiment_assignment.csv):
    - data/clean/orders_clean.parquet
    - data/clean/refunds.parquet
    - data/raw/cost_rider_by_hour.csv
    - data/raw/cost_sheet.json
    - data/raw/stores.csv

Writes:
    - data/clean/store_nights.parquet
    - data/clean/margin_by_order.parquet

Accounting rule locked (Option B primary, with Option A & 0% sensitivity):
    net_revenue = gross_margin_rate * (gmv - discount - refund_amount) + delivery_fee
    contribution_margin = net_revenue - rider_cost - packaging_cost - night_store_cost
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.config import CLEAN, LAUNCH_IST, RAW


def _require_nonempty(path: Path) -> None:
    if not path.exists() or path.stat().st_size == 0:
        raise FileNotFoundError(f"Missing or empty required input: {path}")


def assign_hour_band(hour: pd.Series) -> pd.Series:
    """Group IST hours into readable business bands for slicing."""
    bins = [-1, 0, 1, 2, 3, 5, 11, 17, 21, 23]
    labels = [
        "00:00-00:59",
        "01:00-01:59",
        "02:00-02:59",
        "03:00-03:59",
        "04:00-05:59 (Closed)",
        "06:00-11:59 (Morning)",
        "12:00-17:59 (Afternoon)",
        "18:00-21:59 (Evening)",
        "22:00-23:59 (Late Eve)",
    ]
    return pd.cut(hour, bins=bins, labels=labels).astype(str)


def run_economics() -> dict:
    orders_path = CLEAN / "orders_clean.parquet"
    refunds_path = CLEAN / "refunds.parquet"
    rider_path = RAW / "cost_rider_by_hour.csv"
    cost_sheet_path = RAW / "cost_sheet.json"
    stores_path = RAW / "stores.csv"
    for p in (orders_path, refunds_path, rider_path, cost_sheet_path, stores_path):
        _require_nonempty(p)

    orders = pd.read_parquet(orders_path)
    refunds = pd.read_parquet(refunds_path)
    rider_cost_tbl = pd.read_csv(rider_path)
    stores = pd.read_csv(stores_path)
    with open(cost_sheet_path, encoding="utf-8") as f:
        cost_sheet = json.load(f)

    gm_rate = float(cost_sheet["gross_margin_on_goods"])
    pack_cost = float(cost_sheet["packaging_cost_per_order"])
    store_night_rate = float(cost_sheet["night_store_cost_per_store_per_night_inr"])

    # Analysis scope: cleaned DELIVERED orders across all 16 weeks.
    deliv = orders[orders["status"] == "DELIVERED"].copy().reset_index(drop=True)
    n_delivered = len(deliv)

    # Aggregate refunds to parent order level (100% link to DELIVERED parents).
    ref_by_order = (
        refunds.groupby("parent_order_id", as_index=False)["refund_amount"]
        .sum()
        .rename(columns={"parent_order_id": "order_id"})
    )
    deliv = deliv.merge(ref_by_order, on="order_id", how="left")
    deliv["refund_amount"] = deliv["refund_amount"].fillna(0.0)

    # Rider cost by IST hour.
    rider_map = rider_cost_tbl.rename(
        columns={"hour": "hour_ist", "rider_cost_per_order": "rider_cost"}
    )
    deliv = deliv.merge(rider_map, on="hour_ist", how="left")
    if deliv["rider_cost"].isna().any():
        raise ValueError("Missing rider cost for one or more IST hours")

    # Packaging cost per delivered order.
    deliv["packaging_cost"] = pack_cost

    # Full Cartesian store-night calendar: 16 night-enabled stores x every night since launch.
    # Calendar runs strictly through max DELIVERED order date (2026-11-22 -> 56 nights).
    # 2026-11-23 holds only +6h refund rows (0 delivered orders), confirmed in Stage 01.
    launch_date = pd.Timestamp(LAUNCH_IST).normalize()
    last_delivered_date = deliv["order_date_ist"].max().normalize()
    night_dates = pd.date_range(launch_date, last_delivered_date, freq="D")

    night_stores = stores.loc[stores["night_enabled"], ["store_id", "city"]].copy()
    grid = pd.MultiIndex.from_product(
        [night_stores["store_id"].tolist(), night_dates],
        names=["store_id", "order_date_ist"],
    ).to_frame(index=False)
    grid = grid.merge(night_stores, on="store_id", how="left")

    night_counts = (
        deliv[deliv["is_post_launch"] & deliv["is_night"]]
        .groupby(["store_id", "order_date_ist"], as_index=False)
        .size()
        .rename(columns={"size": "night_orders"})
    )
    store_nights = grid.merge(night_counts, on=["store_id", "order_date_ist"], how="left")
    store_nights["night_orders"] = store_nights["night_orders"].fillna(0).astype(int)
    store_nights["store_night_cost"] = store_night_rate
    store_nights["cost_per_order"] = np.where(
        store_nights["night_orders"] > 0,
        store_nights["store_night_cost"] / store_nights["night_orders"],
        np.nan,
    )
    store_nights["is_zero_order_night"] = store_nights["night_orders"] == 0

    zero_order_nights = store_nights[store_nights["is_zero_order_night"]]

    # Allocate store-night fixed cost across each store-night's delivered night orders.
    deliv = deliv.merge(
        store_nights[["store_id", "order_date_ist", "cost_per_order"]],
        on=["store_id", "order_date_ist"],
        how="left",
    )
    deliv["night_store_cost"] = np.where(
        deliv["is_post_launch"] & deliv["is_night"],
        deliv["cost_per_order"],
        0.0,
    )
    deliv = deliv.drop(columns=["cost_per_order"])

    # Margin waterfall: Option B (22% x refund) primary; Option A (100%) & 0% sensitivity.
    deliv["goods_margin"] = gm_rate * (deliv["gmv"] - deliv["discount"])
    deliv["net_revenue_no_refund"] = deliv["goods_margin"] + deliv["delivery_fee"]
    deliv["refund_margin_hit"] = gm_rate * deliv["refund_amount"]

    # Primary (Option B): 22% of (GMV - discount - refund_amount) + delivery_fee
    deliv["net_revenue"] = (
        gm_rate * (deliv["gmv"] - deliv["discount"] - deliv["refund_amount"])
        + deliv["delivery_fee"]
    )
    # Sensitivity (Option A): full cash refund deducted from net revenue
    deliv["net_revenue_full_refund"] = deliv["net_revenue_no_refund"] - deliv["refund_amount"]

    total_cost = deliv["rider_cost"] + deliv["packaging_cost"] + deliv["night_store_cost"]
    deliv["contribution_margin"] = deliv["net_revenue"] - total_cost
    deliv["cm_full_refund"] = deliv["net_revenue_full_refund"] - total_cost
    deliv["cm_no_refund"] = deliv["net_revenue_no_refund"] - total_cost

    # Convenience analytical columns for downstream SQL/dashboard slicing.
    deliv["hour_band"] = assign_hour_band(deliv["hour_ist"])
    deliv["on_time"] = deliv["delivered_minutes"] <= deliv["promised_minutes"]

    # Reconcile every book to the rupee (< Rs 0.01 rounding tolerance).
    assert len(deliv) == n_delivered, "Join fan-out detected in margin_by_order!"
    assert int(deliv["order_id"].nunique()) == n_delivered
    assert deliv["night_store_cost"].isna().sum() == 0
    assert (deliv.loc[~(deliv["is_post_launch"] & deliv["is_night"]), "night_store_cost"] == 0).all()

    expected_store_total = len(store_nights) * store_night_rate
    actual_store_total = float(store_nights["store_night_cost"].sum())
    allocated_store_total = float(deliv["night_store_cost"].sum())
    assert abs(actual_store_total - expected_store_total) < 0.01
    if len(zero_order_nights) == 0:
        assert abs(allocated_store_total - expected_store_total) < 0.01

    # Waterfall sum == total contribution margin (Option B & Option A)
    wf_total_b = float(
        deliv["net_revenue"].sum()
        - deliv["rider_cost"].sum()
        - deliv["packaging_cost"].sum()
        - deliv["night_store_cost"].sum()
    )
    wf_total_a = float(
        deliv["net_revenue_full_refund"].sum()
        - deliv["rider_cost"].sum()
        - deliv["packaging_cost"].sum()
        - deliv["night_store_cost"].sum()
    )
    assert abs(wf_total_b - float(deliv["contribution_margin"].sum())) < 0.01
    assert abs(wf_total_a - float(deliv["cm_full_refund"].sum())) < 0.01
    assert abs(float(deliv["refund_amount"].sum()) - float(refunds["refund_amount"].sum())) < 0.01

    # Save Parquet outputs.
    CLEAN.mkdir(parents=True, exist_ok=True)
    store_nights.to_parquet(CLEAN / "store_nights.parquet", index=False)
    deliv.to_parquet(CLEAN / "margin_by_order.parquet", index=False)

    # Print post-launch Q6 & Q7 summary.
    post = deliv[deliv["is_post_launch"]]
    win = post.groupby("is_night")[["contribution_margin", "cm_full_refund", "cm_no_refund"]].mean()
    city_night = (
        post[post["is_night"]]
        .groupby("city")[["night_store_cost", "contribution_margin", "cm_full_refund"]]
        .mean()
        .sort_values("contribution_margin")
    )
    q6_night = float(win.loc[True, "contribution_margin"])
    q6_day = float(win.loc[False, "contribution_margin"])
    q7_city = str(city_night.index[0])
    q7_val = float(city_night.iloc[0]["contribution_margin"])

    print("\n=== Store-Night Calendar Check ===")
    print(f"Dates            : {launch_date.date()} -> {last_delivered_date.date()} ({len(night_dates)} nights)")
    print(f"Store-nights     : {len(night_stores)} stores x {len(night_dates)} nights = {len(store_nights)}")
    print(f"Zero-order nights: {len(zero_order_nights)}")
    print(f"Fixed cost total : Rs {actual_store_total:,.2f} (allocated: Rs {allocated_store_total:,.2f})")
    print(f"Waterfall diff B : Rs {abs(wf_total_b - float(deliv['contribution_margin'].sum())):.6f}")
    print(f"Waterfall diff A : Rs {abs(wf_total_a - float(deliv['cm_full_refund'].sum())):.6f}")

    print("\n=== Q6 (Post-Launch CM per DELIVERED Order) ===")
    print(f"Option B PRIMARY (22% refund) : Night = Rs {q6_night:,.2f} | Day = Rs {q6_day:,.2f}")
    print(f"Option A SENSITIVITY (100%)   : Night = Rs {win.loc[True, 'cm_full_refund']:,.2f} | Day = Rs {win.loc[False, 'cm_full_refund']:,.2f}")
    print(f"No refund deducted (0%)       : Night = Rs {win.loc[True, 'cm_no_refund']:,.2f} | Day = Rs {win.loc[False, 'cm_no_refund']:,.2f}")

    print("\n=== Q7 (Most Negative City per Night Order) ===")
    print(city_night.round(2).to_string())
    print(f"Worst city: {q7_city} (Rs {q7_val:,.2f} Option B / Rs {city_night.iloc[0]['cm_full_refund']:,.2f} Option A)")
    print(f"Outputs written to: {CLEAN}")

    return {
        "store_nights": len(store_nights),
        "zero_order_nights": len(zero_order_nights),
        "q6_night": round(q6_night, 2),
        "q6_day": round(q6_day, 2),
        "q7_city": q7_city,
        "q7_val": round(q7_val, 2),
    }


if __name__ == "__main__":
    run_economics()
