"""Stage 01 cleaning pipeline for Zippto Night-Owl (M1, Q1, Q10, Q11).

Run from workspace root or repo root:
    python zippto-night-owl/src/cleaning.py
    python src/cleaning.py

Reads only data/raw/orders.csv and data/raw/stores.csv, logs row counts before
and after every step, and writes:
    - data/clean/orders_clean.parquet
    - data/clean/refunds.parquet
    - data/clean/cleaning_log.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

# Allow running directly as a script from either workspace root or repo root.
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.config import (
    CLEAN,
    IST_OFFSET_MINUTES,
    LAUNCH_IST,
    NIGHT_END_HOUR,
    NIGHT_START_HOUR,
    RAW,
)

CITY_MAP = {
    "Mumbai": "Mumbai",
    "mumbai": "Mumbai",
    "Bombay": "Mumbai",
    "Bengaluru": "Bengaluru",
    "bengaluru": "Bengaluru",
    "Bangalore": "Bengaluru",
    "BLR": "Bengaluru",
    "Gurugram": "Gurugram",
    "gurugram": "Gurugram",
    "Gurgaon": "Gurugram",
    "Hyderabad": "Hyderabad",
    "hyderabad": "Hyderabad",
    "Hyd": "Hyderabad",
}

PREFIX_MAP = {
    "SMUM": "Mumbai",
    "SBEN": "Bengaluru",
    "SGUR": "Gurugram",
    "SHYD": "Hyderabad",
}

DATA_START_IST = pd.Timestamp("2026-08-03")


def _require_nonempty(path: Path) -> None:
    if not path.exists() or path.stat().st_size == 0:
        raise FileNotFoundError(f"Missing or empty required input: {path}")


def run_cleaning() -> dict[str, int]:
    orders_path = RAW / "orders.csv"
    stores_path = RAW / "stores.csv"
    _require_nonempty(orders_path)
    _require_nonempty(stores_path)

    # Read everything as raw text so mixed UTC/IST timestamps and spaces stay visible.
    df = pd.read_csv(orders_path, dtype=str, keep_default_na=False)
    stores = pd.read_csv(stores_path, dtype=str, keep_default_na=False)

    log_rows: list[dict] = []

    def log_step(step: str, before: int, after: int, note: str = "") -> None:
        log_rows.append(
            {
                "step": step,
                "rows_before": int(before),
                "rows_after": int(after),
                "rows_delta": int(after - before),
                "note": note,
            }
        )

    raw_row_count = len(df)
    log_step("0. Load raw orders.csv", raw_row_count, raw_row_count, f"{df.shape[1]} columns")

    # 1. Count raw UTC rows (Q11) before any dedupe or test filtering.
    ends_z = df["created_at"].str.endswith("Z")
    q11_utc_raw = int(ends_z.sum())
    log_step(
        "1. Count raw UTC rows (Q11)",
        len(df),
        len(df),
        f"{q11_utc_raw:,} rows end in 'Z' (100% legacy_pos)",
    )

    # 2. Convert UTC -> IST (+330 min); parse non-Z rows as IST.
    created_ist = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
    created_ist.loc[ends_z] = (
        pd.to_datetime(df.loc[ends_z, "created_at"], format="%Y-%m-%dT%H:%M:%SZ")
        + pd.Timedelta(minutes=IST_OFFSET_MINUTES)
    )
    created_ist.loc[~ends_z] = pd.to_datetime(
        df.loc[~ends_z, "created_at"], format="%Y-%m-%d %H:%M:%S"
    )
    if created_ist.isna().any():
        raise ValueError(f"Timestamp parsing produced {int(created_ist.isna().sum())} NaT rows")

    df["created_at_ist"] = created_ist
    df["is_utc_raw"] = ends_z
    log_step("2. Convert UTC -> IST (+330 min)", len(df), len(df), f"{q11_utc_raw:,} converted; 0 NaT")

    # 3. Strip whitespace and map city spellings; validate against stores.csv and ID prefixes.
    raw_city_count = df["city"].nunique()
    df["city"] = df["city"].str.strip().map(CITY_MAP)
    if df["city"].isna().any():
        raise ValueError(f"Unmapped city values found: {int(df['city'].isna().sum())}")

    store_check = df[["store_id", "city"]].merge(
        stores[["store_id", "city"]], on="store_id", how="left", suffixes=("", "_store")
    )
    if (store_check["city"] != store_check["city_store"]).any():
        raise ValueError("City mismatch vs stores.csv after mapping")
    if (df["city"] != df["store_id"].str.slice(0, 4).map(PREFIX_MAP)).any():
        raise ValueError("City mismatch vs store_id prefix after mapping")

    log_step(
        "3. Normalize city (strip + dict)",
        len(df),
        len(df),
        f"{raw_city_count} -> {df['city'].nunique()} cities; 0 mismatches vs stores",
    )

    # 4. Dedupe on order_id FIRST (Option A -> Q10 = 3,702).
    # Tie-break keeps native IST 'app' copy over 'legacy_pos'.
    # Check that zero business columns conflict inside any pair after normalizing.
    dup_rows = df[df.duplicated("order_id", keep=False)]
    check_cols = [c for c in df.columns if c not in ["created_at", "source_system", "is_utc_raw"]]
    conflicts = dup_rows.groupby("order_id")[check_cols].nunique(dropna=False).gt(1).sum()
    if (conflicts > 0).any():
        raise ValueError(f"Conflicting values within duplicate pairs: {conflicts[conflicts > 0].to_dict()}")

    before = len(df)
    df["src_rank"] = df["source_system"].map({"app": 0, "legacy_pos": 1})
    df = df.sort_values(["order_id", "src_rank"]).drop_duplicates(subset=["order_id"], keep="first")
    df = df.drop(columns=["src_rank"]).reset_index(drop=True)
    after = len(df)
    q10_dups_removed = before - after

    log_step(
        "4. Dedupe on order_id (Q10, Option A)",
        before,
        after,
        "Kept app over legacy_pos; 3,685 real + 17 C_TEST_QA",
    )

    # 5. Drop QA test orders (is_test == True).
    before = len(df)
    df["is_test"] = df["is_test"].map({"True": True, "False": False})
    n_test_dropped = int(df["is_test"].sum())
    df = df[~df["is_test"]].copy().reset_index(drop=True)
    after = len(df)
    log_step(
        "5. Drop test orders (is_test=True)",
        before,
        after,
        f"{n_test_dropped} unique C_TEST_QA IDs dropped (917 raw rows before dedupe)",
    )

    # 6. Cast clean types and split refund (-R) rows.
    df["gmv"] = df["gmv"].astype(float)
    df["discount"] = df["discount"].astype(float)
    df["delivery_fee"] = df["delivery_fee"].astype(float)
    df["promised_minutes"] = df["promised_minutes"].astype(int)
    df["delivered_minutes"] = pd.to_numeric(df["delivered_minutes"], errors="coerce")
    df["promo_code"] = df["promo_code"].replace("", pd.NA)

    before = len(df)
    is_refund = df["status"] == "REFUNDED"
    if not df.loc[is_refund, "order_id"].str.endswith("-R").all():
        raise ValueError("Found REFUNDED row whose order_id does not end in '-R'")
    if df.loc[~is_refund, "order_id"].str.endswith("-R").any():
        raise ValueError("Found non-REFUNDED row whose order_id ends in '-R'")

    refunds = df[is_refund].copy().reset_index(drop=True)
    orders_clean = df[~is_refund].copy().reset_index(drop=True)
    refunds["parent_order_id"] = refunds["order_id"].str.replace(r"-R$", "", regex=True)

    log_step(
        "6. Split refund (-R) rows",
        before,
        len(orders_clean),
        f"{len(refunds):,} moved to refunds.parquet",
    )

    # 7. Add time columns on orders_clean; inherit parent timestamp & window onto refunds.
    launch_ts = pd.Timestamp(LAUNCH_IST)
    orders_clean["hour_ist"] = orders_clean["created_at_ist"].dt.hour
    orders_clean["order_date_ist"] = orders_clean["created_at_ist"].dt.normalize()
    orders_clean["is_night"] = orders_clean["hour_ist"].between(NIGHT_START_HOUR, NIGHT_END_HOUR - 1)
    orders_clean["is_post_launch"] = orders_clean["created_at_ist"] >= launch_ts
    orders_clean["week_start"] = orders_clean["order_date_ist"] - pd.to_timedelta(
        orders_clean["order_date_ist"].dt.day_of_week, unit="D"
    )
    orders_clean["week_num"] = ((orders_clean["order_date_ist"] - DATA_START_IST).dt.days // 7) + 1
    orders_clean["post_week"] = pd.Series(pd.NA, index=orders_clean.index, dtype="Int64")
    post_mask = orders_clean["is_post_launch"]
    orders_clean.loc[post_mask, "post_week"] = orders_clean.loc[post_mask, "week_num"] - 8
    orders_clean["week"] = orders_clean["week_num"]

    parent_cols = [
        "order_id",
        "status",
        "gmv",
        "created_at_ist",
        "hour_ist",
        "order_date_ist",
        "is_night",
        "is_post_launch",
        "week_start",
        "week_num",
        "post_week",
        "week",
    ]
    parent_lookup = orders_clean[parent_cols].rename(
        columns={
            "order_id": "parent_order_id",
            "status": "parent_status",
            "gmv": "parent_gmv",
            "created_at_ist": "parent_created_at_ist",
        }
    )

    refunds = refunds.rename(columns={"created_at_ist": "refunded_at_ist"})
    refunds = refunds.merge(parent_lookup, on="parent_order_id", how="left")
    if refunds["parent_created_at_ist"].isna().any():
        raise ValueError(f"Found {int(refunds['parent_created_at_ist'].isna().sum())} orphan refunds")
    refunds["refund_amount"] = -refunds["gmv"]
    refunds["lag_hours"] = (
        refunds["refunded_at_ist"] - refunds["parent_created_at_ist"]
    ).dt.total_seconds() / 3600.0

    # 8. Final assertions before writing Parquet files.
    store_flags = stores[["store_id", "night_enabled"]].copy()
    store_flags["night_enabled"] = store_flags["night_enabled"].map({"True": True, "False": False})
    chk = orders_clean[["store_id", "is_night", "is_post_launch"]].merge(
        store_flags, on="store_id", how="left"
    )

    assert orders_clean["order_id"].nunique() == len(orders_clean)
    assert refunds["order_id"].nunique() == len(refunds)
    assert orders_clean.loc[orders_clean["status"] == "DELIVERED", "delivered_minutes"].notna().all()
    assert int(((~orders_clean["is_post_launch"]) & orders_clean["is_night"]).sum()) == 0
    assert int((chk["is_night"] & (~chk["night_enabled"])).sum()) == 0
    assert len(orders_clean) == raw_row_count - q10_dups_removed - n_test_dropped - len(refunds)

    orders_clean_cols = [
        "order_id",
        "customer_id",
        "store_id",
        "rider_id",
        "city",
        "created_at_ist",
        "order_date_ist",
        "hour_ist",
        "is_night",
        "is_post_launch",
        "week_start",
        "week_num",
        "week",
        "post_week",
        "source_system",
        "is_utc_raw",
        "status",
        "gmv",
        "discount",
        "delivery_fee",
        "promo_code",
        "promised_minutes",
        "delivered_minutes",
    ]
    refund_cols = [
        "order_id",
        "parent_order_id",
        "customer_id",
        "store_id",
        "rider_id",
        "city",
        "refunded_at_ist",
        "parent_created_at_ist",
        "lag_hours",
        "order_date_ist",
        "hour_ist",
        "is_night",
        "is_post_launch",
        "week_start",
        "week_num",
        "week",
        "post_week",
        "parent_status",
        "parent_gmv",
        "gmv",
        "refund_amount",
        "source_system",
        "is_utc_raw",
    ]

    CLEAN.mkdir(parents=True, exist_ok=True)
    orders_clean[orders_clean_cols].to_parquet(CLEAN / "orders_clean.parquet", index=False)
    refunds[refund_cols].to_parquet(CLEAN / "refunds.parquet", index=False)
    cleaning_log = pd.DataFrame(log_rows)
    cleaning_log.to_csv(CLEAN / "cleaning_log.csv", index=False)

    q1_delivered = int((orders_clean["status"] == "DELIVERED").sum())
    print("\n=== Stage 01 Cleaning Log ===")
    print(cleaning_log.to_string(index=False))
    print("\n=== Key Counts ===")
    print(f"Q1  (DELIVERED, all 16 wks) : {q1_delivered:,}")
    print(f"Q10 (duplicates removed)    : {q10_dups_removed:,} (Option A: 3,685 non-test + 17 C_TEST_QA)")
    print(f"Q11 (raw UTC rows)          : {q11_utc_raw:,}")
    print(f"Night refunds (parent win)  : {int(refunds['is_night'].sum()):,}")
    print(f"Outputs written to          : {CLEAN}")

    return {"q1": q1_delivered, "q10": q10_dups_removed, "q11": q11_utc_raw}


if __name__ == "__main__":
    run_cleaning()
