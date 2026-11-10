"""Replicate the pre-refunding return from Wang and Zhao, then test it after their sample.

Their announcement date is Treasury's Monday 3pm borrowing estimate, so the
pre-announcement day is the last trading day before it, usually a Friday.

    python -m src.data.download_yields
    python -m src.data.download_futures
    python -m src.analysis.analyse
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from src.analysis.returns import TENORS, daily_returns, load_yields
from src.config import RAW, REFERENCE, RESULTS

PAPER_MEANS = {"1 Yr": 0.66, "2 Yr": 2.66, "5 Yr": 8.25, "7 Yr": 10.27,
               "10 Yr": 12.62, "20 Yr": 19.88, "30 Yr": 24.33}
PAPER_END = pd.Timestamp("2023-12-31")
SEED = 20261102
# A round trip is assumed to cross one tick each way. The commission is an assumption too.
COMMISSION_USD = 5.0
FUTURES = {"ZT=F": {"label": "2-year (ZT)", "notional": 200000, "tick_usd": 7.8125},
           "ZF=F": {"label": "5-year (ZF)", "notional": 100000, "tick_usd": 7.8125},
           "ZN=F": {"label": "10-year (ZN)", "notional": 100000, "tick_usd": 15.625},
           "ZB=F": {"label": "30-year (ZB)", "notional": 100000, "tick_usd": 31.25},
           "UB=F": {"label": "Ultra bond (UB)", "notional": 100000, "tick_usd": 31.25}}
N_DRAWS = 20000


def pre_days(tra_dates: pd.Series, index: pd.DatetimeIndex, offset: int = -1) -> pd.DatetimeIndex:
    """Trading day at `offset` from each announcement. Offset 0 is the announcement day."""
    positions = index.searchsorted(tra_dates.values)
    keep = (positions + offset >= 0) & (positions + offset < len(index))
    return index[positions[keep] + offset]


def summarise(rets: pd.DataFrame, days: pd.DatetimeIndex) -> pd.DataFrame:
    """Mean, t-stat, 95% interval and hit rate per maturity on the given days, plus the mean on all other days."""
    other = rets.drop(index=days, errors="ignore")
    event = rets.reindex(days)
    rows = []
    for t in rets.columns:
        x = event[t].dropna()
        rows.append({"tenor": t, "n": len(x), "mean_bp": x.mean(), "sd_bp": x.std(),
                     "t_stat": x.mean() / (x.std() / np.sqrt(len(x))) if len(x) > 1 else np.nan,
                     "ci95_low": x.mean() - stats.t.ppf(0.975, len(x) - 1) * x.std() / np.sqrt(len(x)),
                     "ci95_high": x.mean() + stats.t.ppf(0.975, len(x) - 1) * x.std() / np.sqrt(len(x)),
                     "hit_rate": (x > 0).mean(), "other_days_mean_bp": other[t].mean()})
    return pd.DataFrame(rows).set_index("tenor")


def same_weekday_pvalue(series: pd.Series, days: pd.DatetimeIndex, rng: np.random.Generator) -> float:
    """Share of random same-weekday day sets with a mean at least as high as the real one."""
    x = series.dropna()
    days = days[days.isin(x.index)]
    non_event = x.drop(index=days)
    pools = {w: non_event[non_event.index.weekday == w].values for w in range(5)}
    counts = pd.Series(days.weekday).value_counts()
    draws = np.zeros(N_DRAWS)
    for weekday, count in counts.items():
        draws += rng.choice(pools[weekday], size=(N_DRAWS, count), replace=True).sum(axis=1)
    draws /= len(days)
    return float((draws >= x.loc[days].mean()).mean())


def main() -> None:
    """Produce every results file: the replication, the later events, sub-periods, the event window, FOMC timing and futures."""
    dates = pd.read_csv(REFERENCE / "refunding_dates.csv", parse_dates=["tra_date"])
    rets = daily_returns(load_yields(RAW))
    rng = np.random.default_rng(SEED)
    results = RESULTS
    results.mkdir(exist_ok=True)

    in_sample = dates[dates.tra_date <= PAPER_END]
    after = dates[dates.tra_date > PAPER_END]
    pre_in = pre_days(in_sample.tra_date, rets.index)
    pre_after = pre_days(after.tra_date, rets.index)

    table = summarise(rets, pre_in)
    table["paper_mean_bp"] = pd.Series(PAPER_MEANS)
    table["same_weekday_p"] = [same_weekday_pvalue(rets[t], pre_in, rng) for t in TENORS]
    table.round(3).to_csv(results / "replication_1991_2023.csv")
    print("REPLICATION 1991-2023\n", table.round(2).to_string(), "\n")

    post = summarise(rets, pre_after)
    post["same_weekday_p"] = [same_weekday_pvalue(rets[t], pre_after, rng) for t in TENORS]
    post["paper_mean_bp"] = pd.Series(PAPER_MEANS)
    # Can the later events rule out the size the paper found?
    post["t_vs_paper"] = (post.mean_bp - post.paper_mean_bp) / (post.sd_bp / np.sqrt(post.n))
    post.round(3).to_csv(results / "after_sample_2024_2026.csv")
    print("AFTER THE PAPER'S SAMPLE 2024-2026\n", post.round(2).to_string(), "\n")

    print("BY PERIOD, 10Y AND 30Y")
    rows = []
    for label, lo, hi in [("1991-2005", "1991", "2005"), ("2006-2015", "2006", "2015"),
                          ("2016-2023", "2016", "2023"), ("2024-2026", "2024", "2026")]:
        sub = dates[(dates.tra_date >= lo) & (dates.tra_date <= f"{hi}-12-31")]
        s = summarise(rets, pre_days(sub.tra_date, rets.index))
        for t in ["10 Yr", "30 Yr"]:
            rows.append({"period": label, "tenor": t, **s.loc[t].round(2).to_dict()})
    periods = pd.DataFrame(rows)
    periods.to_csv(results / "by_period.csv", index=False)
    print(periods.to_string(index=False), "\n")

    print("EVENT WINDOW, MEAN BP (0 = MONDAY ESTIMATE, +2 = USUALLY WEDNESDAY STATEMENT)")
    rows = []
    for offset in range(-3, 4):
        d_in = pre_days(in_sample.tra_date, rets.index, offset)
        d_after = pre_days(after.tra_date, rets.index, offset)
        rows.append({"offset": offset, "10y_1991_2023": rets["10 Yr"].reindex(d_in).mean(),
                     "30y_1991_2023": rets["30 Yr"].reindex(d_in).mean(),
                     "10y_2024_2026": rets["10 Yr"].reindex(d_after).mean(),
                     "30y_2024_2026": rets["30 Yr"].reindex(d_after).mean()})
    window = pd.DataFrame(rows).round(2)
    window.to_csv(results / "event_window.csv", index=False)
    print(window.to_string(index=False), "\n")

    detail = rets.reindex(pre_after)[["2 Yr", "10 Yr", "30 Yr"]].round(1)
    detail.insert(0, "announcement", after.tra_date.values[:len(detail)])
    detail.to_csv(results / "after_sample_events.csv")
    print("EACH EVENT AFTER THE SAMPLE\n", detail.to_string(), "\n")

    rows = []
    for period, frame in [("1991-2023", in_sample), ("2024-2026", after)]:
        for label, flag in [("Soon after an FOMC decision", "after_fomc"), ("Soon before an FOMC decision", "before_fomc"),
                            ("No FOMC within a week", "no_fomc")]:
            sub = frame[frame.fomc_proximity == flag]
            s = summarise(rets, pre_days(sub.tra_date, rets.index))
            for t in ["10 Yr", "30 Yr"]:
                rows.append({"period": period, "group": label, "tenor": t, **s.loc[t].round(3).to_dict()})
    fomc = pd.DataFrame(rows)
    fomc.to_csv(results / "by_fomc_proximity.csv", index=False)
    print("BY FOMC PROXIMITY\n", fomc[["period", "group", "tenor", "n", "mean_bp", "t_stat", "hit_rate"]].to_string(index=False), "\n")

    # Average cumulative return through the event window, for the chart.
    rows = []
    for label, sub in [("1991-2023", in_sample), ("2024-2026", after)]:
        for t in ["10 Yr", "30 Yr"]:
            means = [rets[t].reindex(pre_days(sub.tra_date, rets.index, k)).mean() for k in range(-5, 6)]
            rows += [{"period": label, "tenor": t, "offset": k, "mean_bp": m} for k, m in zip(range(-5, 6), means)]
    pd.DataFrame(rows).round(3).to_csv(results / "event_path.csv", index=False)

    # Running total of the pre-announcement days, to show when the gains were earned.
    all_days = pre_days(dates.tra_date, rets.index)
    path = rets.reindex(all_days)[["5 Yr", "10 Yr"]].cumsum().round(2)
    path.index.name = "date"
    path.to_csv(results / "cumulative_pre_days.csv")

    futures_table(dates)


def futures_table(dates: pd.DataFrame) -> None:
    """The same test in front-month Treasury futures, the instrument a trader would use."""
    px = pd.read_csv(RAW / "futures_daily.csv", parse_dates=["date"], index_col="date")
    rows = []
    for name, spec in FUTURES.items():
        ret = np.log(px[name].dropna()).diff().dropna() * 1e4
        for label, sub in [("Through 2023", dates[dates.tra_date <= PAPER_END]), ("2024-2026", dates[dates.tra_date > PAPER_END])]:
            sub = sub[sub.tra_date >= ret.index[1]]
            days = pre_days(sub.tra_date, ret.index)
            x = ret.reindex(days).dropna()
            gross_usd = x.mean() / 1e4 * spec["notional"] * px[name].dropna().reindex(days).mean() / 100
            rows.append({"contract": name, "label": spec["label"], "period": label, "n": len(x), "mean_bp": x.mean(),
                         "t_stat": x.mean() / (x.std() / np.sqrt(len(x))), "hit_rate": (x > 0).mean(),
                         "other_days_mean_bp": ret.drop(index=days, errors="ignore").mean(),
                         "gross_usd_per_contract": gross_usd, "cost_usd_round_trip": spec["tick_usd"] * 2 + COMMISSION_USD})
    table = pd.DataFrame(rows)
    table.round(3).to_csv(RESULTS / "futures.csv", index=False)
    print("FUTURES\n", table.drop(columns="label").round(2).to_string(index=False))


if __name__ == "__main__":
    main()
