"""Approximate daily bond returns from Treasury par yields.

Each day we hold a new par bond at yesterday's yield and reprice it at today's
yield, plus one day of carry. Roll-down is ignored, so these approximate the CRSP
fixed-term returns used by Wang and Zhao rather than reproducing them.
"""
from __future__ import annotations

from glob import glob
from pathlib import Path

import numpy as np
import pandas as pd

TENORS = {"1 Yr": 1, "2 Yr": 2, "5 Yr": 5, "7 Yr": 7, "10 Yr": 10, "20 Yr": 20, "30 Yr": 30}


def load_yields(raw_dir: Path) -> pd.DataFrame:
    """Join the yearly Treasury yield CSVs into one table of the maturities studied, by date."""
    frames = [pd.read_csv(f) for f in sorted(glob(str(raw_dir / "par_yields_*.csv")))]
    df = pd.concat(frames, ignore_index=True)
    df["Date"] = pd.to_datetime(df["Date"], format="%m/%d/%Y")
    df = df.drop_duplicates("Date").set_index("Date").sort_index()
    return df[list(TENORS)].apply(pd.to_numeric, errors="coerce")


def par_bond_price(coupon: np.ndarray, yld: np.ndarray, years: float) -> np.ndarray:
    """Price per 1 of a semiannual bond. Yields and coupons are decimals."""
    n = 2 * years
    discount = (1 + yld / 2) ** (-n)
    return coupon / yld * (1 - discount) + discount


def daily_returns(yields: pd.DataFrame) -> pd.DataFrame:
    """Returns in basis points. A return is blank when either day's yield is missing."""
    days = yields.index.to_series().diff().dt.days
    out = {}
    for name, years in TENORS.items():
        prev = yields[name].shift(1) / 100
        now = yields[name] / 100
        price_change = par_bond_price(prev.values, now.values, years) - 1
        carry = prev * days / 365
        # Treat a gap of more than a week as missing rather than one day's return.
        out[name] = (price_change + carry).where(days <= 7) * 1e4
    return pd.DataFrame(out, index=yields.index)
