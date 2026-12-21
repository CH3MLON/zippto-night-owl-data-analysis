"""Paths and business constants from the problem statement. One home for each value."""
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"

# Night delivery launched at 00:00 IST on 28 Sep 2026; "since launch" = on or after this.
LAUNCH_IST = datetime(2026, 9, 28, 0, 0, 0)

# Night window: orders placed from 00:00 up to (not including) 04:00 IST.
NIGHT_START_HOUR = 0
NIGHT_END_HOUR = 4

# legacy_pos rows are UTC (ending in "Z"); IST = UTC + 5:30.
IST_OFFSET_MINUTES = 330
