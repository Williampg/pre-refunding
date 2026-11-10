"""Tests added on 4 November 2026 after a literature check, set out in reference/test_plan.md.

Does the size of index buying explain month-end? What is the gain against month-end patterns
taken only from months with no event? Do other releases on the same days account for it?
All of this is exploratory under the plan's rules.

    python -m src.analysis.later_tests
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from src.analysis.further_tests import TENORS, build_panel, fit
from src.config import RAW, REFERENCE, RESULTS

CONTROLS = "C(dow) + C(to_end)"
REFUNDING_MONTHS = {2, 5, 8, 11}  # new 10- and 30-year debt settles mid-month and enters the index at month-end
WINDOW_MONTHS = {1, 4, 7, 10}  # the months whose last days fall just before the Monday estimate
ROLLING_MONTHS = 12


def duration_added() -> pd.Series:
    """Par amount of new notes and bonds times years to maturity, for each calendar month, against its trailing average."""
    a = pd.read_csv(RAW / "auctions.csv", parse_dates=["issue_date", "maturity_date"])
    a["amount_years"] = a.offering_amt / 1e9 * (a.maturity_date - a.issue_date).dt.days / 365.25
    monthly = a.groupby(a.issue_date.dt.to_period("M")).amount_years.sum()
    monthly = monthly.reindex(pd.period_range(monthly.index.min(), monthly.index.max(), freq="M"), fill_value=0.0)
    return (monthly / monthly.shift(1).rolling(ROLLING_MONTHS).mean()).rename("added")


def with_months(panel: pd.DataFrame) -> pd.DataFrame:
    """Add each day's month, whether that month holds an event, and the month's duration added."""
    d = panel.assign(period=panel.index.to_period("M"), month=panel.index.month)
    d["event_month"] = d.groupby("period").pre.transform("max")
    return d.join(duration_added(), on="period")


def proxy_by_group(d: pd.DataFrame) -> pd.DataFrame:
    """Prediction (a): duration added is higher in refunding months than in other months."""
    months = d.groupby("period").agg(added=("added", "first"), month=("month", "first")).dropna()
    ref, other = months[months.month.isin(REFUNDING_MONTHS)].added, months[~months.month.isin(REFUNDING_MONTHS)].added
    test = stats.ttest_ind(ref, other, equal_var=False, alternative="greater")
    groups = {"Feb, May, Aug, Nov": months.month.isin(REFUNDING_MONTHS), "Jan, Apr, Jul, Oct": months.month.isin(WINDOW_MONTHS),
              "Mar, Jun, Sep, Dec": ~months.month.isin(REFUNDING_MONTHS | WINDOW_MONTHS)}
    return pd.DataFrame([{"group": k, "months": int(v.sum()), "added": months[v].added.mean(), "one_sided_p": test.pvalue} for k, v in groups.items()])


def last_day_by_group(d: pd.DataFrame) -> pd.DataFrame:
    """Mean last-day return by group of months, keeping every last day, with the difference the flow story predicts."""
    last = d[d.to_end == 0]
    rows = []
    for tenor, y in TENORS.items():
        ref, win, rest = (last[last.month.isin(g)][y].dropna() for g in (REFUNDING_MONTHS, WINDOW_MONTHS, set(range(1, 13)) - REFUNDING_MONTHS - WINDOW_MONTHS))
        gap = ref.mean() - win.mean()
        se = np.sqrt(ref.var() / len(ref) + win.var() / len(win))
        rows.append({"tenor": tenor, "refunding_months": ref.mean(), "window_months": win.mean(), "other_months": rest.mean(), "n_refunding": len(ref), "n_window": len(win),
                     "gap": gap, "gap_se": se, "one_sided_p": stats.norm.sf(gap / se)})
    return pd.DataFrame(rows)


def proxy_slope(d: pd.DataFrame) -> pd.DataFrame:
    """Prediction (b): in months with no event, a larger duration added goes with a higher last-day return."""
    clean = d[(d.to_end == 0) & (d.event_month == 0)].dropna(subset=["added"])
    rows = []
    for tenor, y in TENORS.items():
        sample = clean.dropna(subset=[y])
        for label, data in [("All months with no event", sample), ("Excluding refunding months", sample[~sample.month.isin(REFUNDING_MONTHS)])]:
            m = fit(f"{y} ~ added", data)
            rows.append({"tenor": tenor, "sample": label, "slope_bp": m.params["added"], "se": m.bse["added"], "one_sided_p": stats.norm.sf(m.tvalues["added"]), "n": int(m.nobs), "mean_added": data.added.mean()})
    return pd.DataFrame(rows)


def clean_control(d: pd.DataFrame) -> pd.DataFrame:
    """The gain with the position-in-month pattern taken only from months with no event."""
    rows = []
    for tenor, y in TENORS.items():
        sample = d[(d.event_month == 0) | (d.pre == 1)].dropna(subset=[y])
        for label, data in [("1991-2026", sample), ("1991-2023", sample[sample.index <= "2023-12-31"]), ("2024-2026", sample[sample.index > "2023-12-31"])]:
            m = fit(f"{y} ~ pre + {CONTROLS}", data)
            low, high = m.conf_int().loc["pre"]
            rows.append({"tenor": tenor, "sample": label, "coef_bp": m.params["pre"], "se": m.bse["pre"], "p": m.pvalues["pre"], "low": low, "high": high, "events": int(data.pre.sum()), "n": int(m.nobs)})
    return pd.DataFrame(rows)


def first_after_quarter(dates: pd.Series) -> pd.DatetimeIndex:
    """The first release for each quarter: the first vintage at least 23 days after the quarter ends."""
    found = []
    for quarter_end in pd.date_range("1990-12-31", "2026-09-30", freq="QE"):
        later = dates[dates >= quarter_end + pd.Timedelta(days=23)]
        if len(later) and later.iloc[0] < quarter_end + pd.Timedelta(days=100):
            found.append(later.iloc[0])
    return pd.DatetimeIndex(found)


def release_flags(index: pd.DatetimeIndex) -> pd.DataFrame:
    """Indicators for advance GDP, ECI, payrolls and FOMC decision days."""
    r = pd.read_csv(RAW / "release_vintages.csv", parse_dates=["date"])
    dates = {k: g.date.sort_values().reset_index(drop=True) for k, g in r.groupby("release")}
    payrolls = dates["payrolls"]
    payrolls = payrolls.groupby(payrolls.dt.to_period("M")).first()
    flags = {"gdp": first_after_quarter(dates["gdp"]), "eci": first_after_quarter(dates["eci"]), "payrolls": pd.DatetimeIndex(payrolls.values), "fomc": pd.DatetimeIndex(dates["fomc"])}
    return pd.DataFrame({k: index.isin(v).astype(int) for k, v in flags.items()}, index=index)


def macro_control(d: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """How often events share a day with other releases, and the gain once those days are controlled for."""
    flags = release_flags(d.index)
    data = d.join(flags)
    overlap = pd.DataFrame([{"release": k, "pre_days": int(data[data.pre == 1][k].sum()), "events": int(data.pre.sum()),
                             "share_pre": data[data.pre == 1][k].mean(), "share_other": data[data.pre == 0][k].mean()} for k in flags.columns])
    rows = []
    since_eci = data[data.index >= "1996-10-01"]  # ALFRED records ECI dates from then
    specs = [("Month-end controls only", data, ""), ("Adding GDP, payrolls and FOMC days", data, " + gdp + payrolls + fomc"),
             ("Month-end controls only, from Oct 1996", since_eci, ""), ("Adding GDP, ECI, payrolls and FOMC days, from Oct 1996", since_eci, " + gdp + eci + payrolls + fomc")]
    for tenor, y in TENORS.items():
        for label, sample, extra in specs:
            m = fit(f"{y} ~ pre + {CONTROLS}{extra}", sample.dropna(subset=[y]))
            row = {"tenor": tenor, "spec": label, "coef_bp": m.params["pre"], "se": m.bse["pre"], "p": m.pvalues["pre"], "events": int(sample.dropna(subset=[y]).pre.sum())}
            row.update({f"{k}_bp": m.params.get(k, np.nan) for k in flags.columns})
            row.update({f"{k}_se": m.bse.get(k, np.nan) for k in flags.columns})
            rows.append(row)
    # Events with no other release that day, against the same controls.
    for tenor, y in TENORS.items():
        sample = data.dropna(subset=[y])
        alone = sample[(sample.pre == 0) | (sample[["gdp", "eci", "payrolls", "fomc"]].sum(axis=1) == 0)]
        m = fit(f"{y} ~ pre + {CONTROLS} + gdp + eci + payrolls + fomc", alone[alone.index >= "1996-10-01"])
        rows.append({"tenor": tenor, "spec": "Events with no such release that day, from Oct 1996", "coef_bp": m.params["pre"], "se": m.bse["pre"], "p": m.pvalues["pre"], "events": int(alone[alone.index >= "1996-10-01"].pre.sum())})
    return overlap, pd.DataFrame(rows)


def split_terms(data: pd.DataFrame) -> pd.DataFrame:
    """Separate event indicators by which release, if any, falls on the same day."""
    busy = data[["gdp", "eci"]].sum(axis=1) > 0
    other = data[["payrolls", "fomc"]].sum(axis=1) > 0
    return data.assign(pre_with=((data.pre == 1) & busy).astype(int), pre_alone=((data.pre == 1) & ~busy & ~other).astype(int),
                       pre_gdp=((data.pre == 1) & (data.gdp == 1) & (data.eci == 0)).astype(int), pre_eci=((data.pre == 1) & (data.eci == 1) & (data.gdp == 0)).astype(int),
                       pre_both=((data.pre == 1) & (data.gdp == 1) & (data.eci == 1)).astype(int), pre_other=((data.pre == 1) & ~busy & other).astype(int))


def release_split(d: pd.DataFrame) -> pd.DataFrame:
    """The gain on events that share a day with advance GDP or ECI and on events that do not, in cash and in futures."""
    data = split_terms(d.join(release_flags(d.index)))
    data = data[data.index >= "1996-10-01"]  # ALFRED records ECI dates from then
    futures = pd.read_csv(RAW / "futures_daily.csv", parse_dates=[0], index_col=0)
    rets = futures.pct_change(fill_method=None) * 1e4
    outcomes = dict(TENORS)
    rows = []
    frames = {tenor: data for tenor in TENORS}
    for name in ("ZN", "ZB"):
        column = next((c for c in rets.columns if c.startswith(name)), None)
        if column is not None:
            frames[name] = data.join(rets[column].rename(name), how="inner")
            outcomes[name] = name
    periods = [("Oct 1996-2026", None, None), ("Oct 1996-2023", None, "2023-12-31"), ("2024-2026", "2024-01-01", None)]
    for label, y in outcomes.items():
        for period, start, end in periods:
            sample = frames[label].dropna(subset=[y]).loc[start:end]
            controls = f"{CONTROLS} + gdp + eci + payrolls + fomc" if len(sample) > 1000 else f"{CONTROLS}"
            terms = "pre_with + pre_alone + pre_other"
            m = fit(f"{y} ~ {terms} + {controls}", sample)
            gap = m.t_test("pre_with - pre_alone")
            base = {"outcome": label, "period": period, "raw_with": sample[sample.pre_with == 1][y].mean(), "raw_alone": sample[sample.pre_alone == 1][y].mean(),
                    "n_with": int(sample.pre_with.sum()), "n_alone": int(sample.pre_alone.sum()), "gain_with": m.params["pre_with"], "se_with": m.bse["pre_with"], "p_with": m.pvalues["pre_with"],
                    "gain_alone": m.params["pre_alone"], "se_alone": m.bse["pre_alone"], "p_alone": m.pvalues["pre_alone"], "low_alone": m.conf_int().loc["pre_alone", 0], "high_alone": m.conf_int().loc["pre_alone", 1],
                    "diff": float(gap.effect[0]), "diff_se": float(gap.sebse[0][0]) if hasattr(gap, "sebse") else float(gap.sd[0][0]), "diff_p": float(gap.pvalue)}
            rows.append(base)
    return pd.DataFrame(rows)


def release_types(d: pd.DataFrame) -> pd.DataFrame:
    """Raw and controlled gain by the exact release sharing the day, from October 1996."""
    data = split_terms(d.join(release_flags(d.index)))
    data = data[data.index >= "1996-10-01"]
    rows = []
    for tenor, y in TENORS.items():
        sample = data.dropna(subset=[y])
        m = fit(f"{y} ~ pre_gdp + pre_eci + pre_both + pre_alone + pre_other + {CONTROLS} + gdp + eci + payrolls + fomc", sample)
        nonpre = {k: sample[(sample.pre == 0) & (sample[k] == 1)][y] for k in ("gdp", "eci")}
        for name, term in [("Advance GDP only", "pre_gdp"), ("ECI only", "pre_eci"), ("Both", "pre_both"), ("Neither", "pre_alone")]:
            rows.append({"tenor": tenor, "group": name, "events": int(sample[term].sum()), "raw": sample[sample[term] == 1][y].mean(), "gain": m.params[term], "se": m.bse[term], "p": m.pvalues[term]})
        for k, series in nonpre.items():
            rows.append({"tenor": tenor, "group": f"Non-event {k.upper()} days", "events": len(series), "raw": series.mean(), "gain": m.params[k], "se": m.bse[k], "p": m.pvalues[k]})
    return pd.DataFrame(rows)


def split_checks(d: pd.DataFrame, draws: int = 20000) -> pd.DataFrame:
    """How far the gap between busy and quiet events rests on a few days, a few years or the regression."""
    data = split_terms(d.join(release_flags(d.index)))
    data = data[data.index >= "1996-10-01"]
    rng = np.random.default_rng(20261104)
    dates = pd.read_csv(REFERENCE / "refunding_dates.csv", parse_dates=["tra_date"])
    rows = []
    for tenor, y in TENORS.items():
        sample = data.dropna(subset=[y])
        residual = fit(f"{y} ~ {CONTROLS} + gdp + eci + payrolls + fomc", sample[sample.pre == 0])
        events = sample[(sample.pre_with == 1) | (sample.pre_alone == 1)].copy()
        events["excess"] = events[y] - residual.predict(events)
        busy, quiet = events[events.pre_with == 1], events[events.pre_alone == 1]
        gap = busy.excess.mean() - quiet.excess.mean()
        labels = (events.pre_with == 1).to_numpy()
        values = events.excess.to_numpy()
        fake = np.array([values[p].mean() - values[~p].mean() for p in (rng.permutation(labels) for _ in range(draws))])
        by_year = [(busy[busy.year != yr].excess.mean() - quiet[quiet.year != yr].excess.mean()) for yr in sorted(events.year.unique())]
        top = busy.excess.sort_values(ascending=False)
        rows.append({"tenor": tenor, "gap": gap, "perm_p": (np.sum(fake >= gap) + 1) / (draws + 1), "min_drop_year": min(by_year), "max_drop_year": max(by_year),
                     "drop_top3": top.iloc[3:].mean() - quiet.excess.mean(), "drop_top5": top.iloc[5:].mean() - quiet.excess.mean(),
                     "median_busy": busy[y].median(), "median_quiet": quiet[y].median(), "hit_busy": (busy[y] > 0).mean(), "hit_quiet": (quiet[y] > 0).mean(),
                     "sd_busy": busy[y].std(), "sd_quiet": quiet[y].std(), "n_busy": len(busy), "n_quiet": len(quiet)})
    return pd.DataFrame(rows)


def fomc_cross(d: pd.DataFrame) -> pd.DataFrame:
    """The paper's strongest group, soon after an FOMC decision, split by whether the day also holds GDP or ECI."""
    data = split_terms(d.join(release_flags(d.index)))
    data = data[data.index >= "1996-10-01"]
    dates = pd.read_csv(REFERENCE / "refunding_dates.csv", parse_dates=["tra_date"]).sort_values("tra_date")
    pre_dates = data[data.pre == 1].index
    labelled = pd.merge_asof(pd.DataFrame({"pre_day": pre_dates}), dates[["tra_date", "fomc_proximity"]], left_on="pre_day", right_on="tra_date", direction="forward")
    data["proximity"] = pd.Series(labelled.fomc_proximity.values, index=pre_dates)
    rows = []
    for tenor, y in TENORS.items():
        sample = data.dropna(subset=[y])
        for proximity, group in sample[sample.pre == 1].groupby("proximity"):
            for label, part in [("With GDP or ECI", group[group.pre_with == 1]), ("Neither", group[group.pre_alone == 1])]:
                if len(part):
                    rows.append({"tenor": tenor, "proximity": proximity, "group": label, "events": len(part), "mean_bp": part[y].mean(), "se": part[y].std() / np.sqrt(len(part))})
    return pd.DataFrame(rows)


def main() -> None:
    """Run the later tests and save every table."""
    d = with_months(build_panel())
    overlap, macro = macro_control(d)
    for name, frame in [("split_checks", split_checks(d)), ("fomc_cross", fomc_cross(d))]:
        frame.round(4).to_csv(RESULTS / f"later_{name}.csv", index=False)
        print(f"\n{name.upper()}\n", frame.round(2).to_string(index=False))
    for name, frame in [("release_split", release_split(d)), ("release_types", release_types(d))]:
        frame.round(4).to_csv(RESULTS / f"later_{name}.csv", index=False)
        print(f"\n{name.upper()}\n", frame.round(2).to_string(index=False))
    for name, frame in [("proxy_groups", proxy_by_group(d)), ("last_day_groups", last_day_by_group(d)), ("proxy_slope", proxy_slope(d)),
                        ("clean_control", clean_control(d)), ("release_overlap", overlap), ("macro_control", macro)]:
        frame.round(4).to_csv(RESULTS / f"later_{name}.csv", index=False)
        print(f"\n{name.upper()}\n", frame.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
