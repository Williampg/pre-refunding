"""When do Treasury futures gains arrive? Five-minute bars from IBKR, late 2024 onward.

Month-end index flows are expected late in the session, so a pre-announcement gain that arrives
late looks like month-end and one that arrives earlier does not. Each day uses the contract with
the most volume. With about nine events this is descriptive only.

    python -m src.analysis.intraday
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.analysis.analyse import pre_days
from src.config import RAW, REFERENCE, RESULTS

IBKR = RAW / "ibkr"
SYMBOLS = ["ZN", "ZB"]
WINDOWS = [("17:00 to 08:20", 17.0 - 24, 8 + 20 / 60), ("08:20 to 12:00", 8 + 20 / 60, 12.0), ("12:00 to 15:00", 12.0, 15.0), ("15:00 to 17:00", 15.0, 17.0)]
NEAR_MONTH_END = 2


def load_bars(symbol: str) -> pd.DataFrame:
    """Every downloaded bar for one symbol, in New York time, with its contract's expiry."""
    frames = []
    for path in sorted((IBKR / symbol).glob("*.csv")):
        d = pd.read_csv(path)
        d["expiry"] = path.stem.split("_")[0]
        frames.append(d)
    d = pd.concat(frames, ignore_index=True).drop_duplicates(["expiry", "date"])
    d["time"] = pd.to_datetime(d.date, utc=True).dt.tz_convert("America/New_York")
    # A futures session starts at 17:00 the evening before, so bars after that belong to the next day.
    d["session"] = (d.time + pd.Timedelta(hours=7)).dt.tz_localize(None).dt.normalize()
    d["hour"] = d.time.dt.hour + d.time.dt.minute / 60
    d.loc[d.hour >= 17, "hour"] -= 24
    return d


def most_active(bars: pd.DataFrame) -> pd.DataFrame:
    """Keep each session's contract with the most volume."""
    volume = bars.groupby(["session", "expiry"]).volume.sum().reset_index()
    best = volume.loc[volume.groupby("session").volume.idxmax(), ["session", "expiry"]]
    return bars.merge(best, on=["session", "expiry"]).sort_values("time")


def window_returns(bars: pd.DataFrame) -> pd.DataFrame:
    """Return in each window of each session, in basis points, from the bar closes."""
    rows = []
    for session, g in bars.groupby("session"):
        for name, start, end in WINDOWS:
            w = g[(g.hour >= start) & (g.hour < end)]
            if len(w) >= 6:
                rows.append({"session": session, "window": name, "ret_bp": 1e4 * np.log(w.close.iloc[-1] / w.open.iloc[0])})
    return pd.DataFrame(rows)


def main() -> None:
    """Compare pre-announcement days with other days near month-end, by time of day."""
    dates = pd.read_csv(REFERENCE / "refunding_dates.csv", parse_dates=["tra_date"])
    out = []
    for symbol in SYMBOLS:
        if not list((IBKR / symbol).glob("*.csv")):
            print("no bars yet for", symbol)
            continue
        bars = most_active(load_bars(symbol))
        rets = window_returns(bars)
        sessions = pd.DatetimeIndex(sorted(rets.session.unique()))
        pre = pre_days(dates[dates.tra_date >= sessions[0]].tra_date, sessions)
        left = pd.Series(sessions, index=sessions).groupby([sessions.year, sessions.month]).cumcount(ascending=False)
        near = left.index[left <= NEAR_MONTH_END]
        groups = {"Pre-announcement days": sessions.isin(pre), "Other days, last three of month": sessions.isin(near) & ~sessions.isin(pre), "All other days": ~sessions.isin(near) & ~sessions.isin(pre)}
        for name, mask in groups.items():
            chosen = rets[rets.session.isin(sessions[mask])]
            for window, g in chosen.groupby("window"):
                out.append({"symbol": symbol, "group": name, "window": window, "days": g.session.nunique(), "mean_bp": g.ret_bp.mean(), "se": g.ret_bp.std() / np.sqrt(len(g))})
    table = pd.DataFrame(out, columns=["symbol", "group", "window", "days", "mean_bp", "se"])
    table.round(3).to_csv(RESULTS / "intraday_timing.csv", index=False)
    print(table.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
