"""The further tests set out in reference/test_plan.md, written before any of them was run.

Does the pre-announcement gain survive a full month-end control? Does it show up away from
month-end, against matched random days and against German bonds? Which part of the yield moves?

    python -m src.analysis.further_tests
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.stats.multitest import multipletests

from src.analysis.analyse import PAPER_END, PAPER_MEANS, SEED, pre_days
from src.analysis.returns import daily_returns, load_yields
from src.config import RAW, REFERENCE, RESULTS

N_DRAWS = 20000
NEAR_MONTH_END = 2  # the last three trading days of a month, counting the last as 0
LAST_TRACKED = 4  # days further from month-end than this share one group
TENORS = {"10 Yr": "r10", "30 Yr": "r30"}
NO_EFFECT_BOUNDS = {"10 Yr": 3.3, "30 Yr": 6.0}  # one round trip in ZN and ZB as a share of the contract's price, in bp, per the test plan
OFFSETS = range(-4, 4)  # trading days around the Monday estimate
POSITIONS = {"Last day of month": (0, 0), "One or two days before": (1, 2), "Three or four days before": (3, 4), "Earlier in month": (5, 99)}


def calendar_panel(index: pd.DatetimeIndex) -> pd.DataFrame:
    """Weekday and trading days left in the month for every date."""
    days = pd.Series(index, index=index)
    left = days.groupby([index.year, index.month]).cumcount(ascending=False)
    return pd.DataFrame({"dow": index.weekday, "to_end": left.clip(upper=LAST_TRACKED + 1)}, index=index)


def build_panel() -> pd.DataFrame:
    """One row per trading day: returns, the pre-day flag and calendar position."""
    rets = daily_returns(load_yields(RAW)).rename(columns=TENORS)[list(TENORS.values())]
    dates = pd.read_csv(REFERENCE / "refunding_dates.csv", parse_dates=["tra_date"])
    panel = rets.join(calendar_panel(rets.index))
    panel["pre"] = panel.index.isin(pre_days(dates.tra_date, rets.index)).astype(int)
    panel["near"] = (panel.to_end <= NEAR_MONTH_END).astype(int)
    panel["year"] = panel.index.year
    return panel[panel.index >= "1991-10-01"]


def fit(formula: str, data: pd.DataFrame):
    """OLS with HC3 standard errors."""
    return smf.ols(formula, data=data).fit(cov_type="HC3")


def row(name: str, sample: str, tenor: str, result, term: str = "pre") -> dict:
    """The key numbers for one coefficient, as a table row."""
    return {"test": name, "sample": sample, "tenor": tenor, "coef_bp": result.params[term], "se": result.bse[term],
            "p": result.pvalues[term], "n": int(result.nobs)}


def samples(panel: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """The whole period, the paper's sample and the events since."""
    return {"1991-2026": panel, "1991-2023": panel[panel.index <= PAPER_END], "2024-2026": panel[panel.index > PAPER_END]}


def month_end_control(panel: pd.DataFrame) -> pd.DataFrame:
    """The pre-day coefficient as calendar controls are added, ending with days to month-end."""
    specs = {"No controls": "", "Weekday": " + C(dow)", "Single last-five-days dummy": " + C(dow) + I(to_end <= 4)",
             "Each of the last five days": " + C(dow) + C(to_end)"}
    rows = []
    for sample, data in samples(panel).items():
        for tenor, y in TENORS.items():
            for name, controls in specs.items():
                rows.append(row(name, sample, tenor, fit(f"{y} ~ pre{controls}", data.dropna(subset=[y]))))
    return pd.DataFrame(rows)


def month_end_split(panel: pd.DataFrame) -> pd.DataFrame:
    """Pre-days near month-end and away from it, each against ordinary days in the same position."""
    rows = []
    for sample, data in samples(panel).items():
        for tenor, y in TENORS.items():
            d = data.dropna(subset=[y])
            for label, near in [("Last three days of month", 1), ("Earlier in month", 0)]:
                g = d[d.near == near]
                result = fit(f"{y} ~ pre + C(dow) + C(to_end)" if near else f"{y} ~ pre + C(dow)", g)
                rows.append({**row(label, sample, tenor, result), "events": int(g.pre.sum()), "mean_bp": g[g.pre == 1][y].mean(),
                             "ordinary_mean_bp": g[g.pre == 0][y].mean()})
    return pd.DataFrame(rows)


def by_position(panel: pd.DataFrame) -> pd.DataFrame:
    """Exploratory: mean returns on pre-days and ordinary days at each distance from month-end."""
    rows = []
    for tenor, y in TENORS.items():
        d = panel.dropna(subset=[y])
        for left, g in d.groupby("to_end"):
            events, ordinary = g[g.pre == 1][y], g[g.pre == 0][y]
            rows.append({"tenor": tenor, "to_end": int(left), "events": len(events), "event_mean_bp": events.mean(),
                         "event_se": events.std() / np.sqrt(len(events)), "ordinary_mean_bp": ordinary.mean(), "ordinary_se": ordinary.std() / np.sqrt(len(ordinary))})
    return pd.DataFrame(rows)


def futures_check(panel: pd.DataFrame) -> pd.DataFrame:
    """Exploratory: repeat the month-end control on futures prices, which do not depend on the yield curve."""
    futures = pd.read_csv(RAW / "futures_daily.csv", parse_dates=["date"], index_col="date")
    dates = pd.read_csv(REFERENCE / "refunding_dates.csv", parse_dates=["tra_date"])
    rows = []
    for symbol in futures:
        ret = (np.log(futures[symbol].dropna()).diff() * 1e4).rename("r").to_frame()
        ret = ret[ret.r.abs() < 400].join(calendar_panel(ret.index))  # very large moves here are contract rolls
        ret["pre"] = ret.index.isin(pre_days(dates.tra_date, ret.index)).astype(int)
        raw, controlled = fit("r ~ pre", ret), fit("r ~ pre + C(dow) + C(to_end)", ret)
        rows.append({"contract": symbol, "events": int(ret.pre.sum()), "raw_bp": raw.params["pre"], "raw_p": raw.pvalues["pre"],
                     "controlled_bp": controlled.params["pre"], "controlled_se": controlled.bse["pre"], "controlled_p": controlled.pvalues["pre"],
                     "away_from_month_end_bp": ret[(ret.pre == 1) & (ret.to_end > NEAR_MONTH_END)].r.mean()})
    return pd.DataFrame(rows)


def fomc_check(panel: pd.DataFrame) -> pd.DataFrame:
    """Exploratory: does the post-FOMC subset also lean on month-end?"""
    dates = pd.read_csv(REFERENCE / "refunding_dates.csv", parse_dates=["tra_date"])
    rows = []
    for group, g in dates.groupby("fomc_proximity"):
        for sample, data in samples(panel).items():
            flagged = data.assign(pre=data.index.isin(pre_days(g.tra_date, panel.index)).astype(int))
            # Other pre-days are removed, so each group is compared with ordinary days only.
            d = flagged[(flagged.pre == 1) | (data.pre == 0)].dropna(subset=["r10"])
            raw, controlled = fit("r10 ~ pre", d), fit("r10 ~ pre + C(dow) + C(to_end)", d)
            events = d[d.pre == 1]
            rows.append({"group": group, "sample": sample, "events": len(events), "share_last_three_days": events.near.mean(),
                         "raw_bp": raw.params["pre"], "raw_p": raw.pvalues["pre"], "controlled_bp": controlled.params["pre"], "controlled_p": controlled.pvalues["pre"]})
    return pd.DataFrame(rows)


def matched_p(data: pd.DataFrame, y: str, rng: np.random.Generator) -> tuple[float, float, int]:
    """Share of random day sets, matched on weekday and days to month-end, with a mean at least as high."""
    d = data.dropna(subset=[y])
    events, others = d[d.pre == 1], d[d.pre == 0]
    draws = np.zeros(N_DRAWS)
    for key, g in events.groupby(["dow", "to_end"]):
        pool = others[(others.dow == key[0]) & (others.to_end == key[1])][y].values
        draws += rng.choice(pool, size=(N_DRAWS, len(g)), replace=True).sum(axis=1)
    draws /= len(events)
    return float((draws >= events[y].mean()).mean()), float(draws.mean()), len(events)


def matched_placebo(panel: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Compare pre-days with the random matched day sets."""
    rows = []
    for sample, data in samples(panel).items():
        for tenor, y in TENORS.items():
            p, placebo_mean, n = matched_p(data, y, rng)
            rows.append({"sample": sample, "tenor": tenor, "events": n, "mean_bp": data[data.pre == 1][y].mean(), "matched_mean_bp": placebo_mean, "p": p})
    return pd.DataFrame(rows)


def bund_tests(panel: pd.DataFrame) -> pd.DataFrame:
    """Do Bunds move on these days, and does the US gain remain after their normal link?

    German bonds close before the US does, so a US move in the afternoon reaches Bunds the next day.
    Including that next-day return is conservative, as it can absorb some of the US effect itself.
    """
    bund = pd.read_csv(RAW / "bund.csv", parse_dates=["date"], index_col="date").bund_10y
    # A rise of 1bp in a 10-year yield costs a bond about 10bp of price, roughly.
    ret = (-bund.diff() * 100 * 10).rename("bund_ret")
    d = panel.join(ret, how="inner")
    d["bund_next"] = d.bund_ret.shift(-1)
    d = d.dropna(subset=["bund_ret", "bund_next"])
    rows = []
    for sample, g in samples(d).items():
        for name, y in [("Bund return, same day", "bund_ret"), ("Bund return, next day", "bund_next")]:
            rows.append(row(name, sample, "10 Yr Bund", fit(f"{y} ~ pre + C(dow) + C(to_end)", g)))
        for tenor, y in TENORS.items():
            h = g.dropna(subset=[y])
            rows.append(row("US gain beyond Bunds", sample, tenor, fit(f"{y} ~ pre + bund_ret + bund_next + C(dow) + C(to_end)", h)))
    return pd.DataFrame(rows)


def decomposition(panel: pd.DataFrame) -> pd.DataFrame:
    """Split the 10-year yield move into real and breakeven, and into term premium and rate path."""
    nominal = load_yields(RAW)["10 Yr"]
    real = pd.read_csv(RAW / "real_yields.csv", parse_dates=["date"], index_col="date").real_10y
    acm = pd.read_csv(RAW / "acm.csv", parse_dates=["date"], index_col="date")
    series = pd.DataFrame({"Nominal yield (TIPS sample)": nominal.where(real.reindex(nominal.index).notna()), "Real yield": real, "Breakeven": nominal - real,
                           "Yield (ACM sample)": acm.acm_yield, "Term premium": acm.acm_term_premium, "Expected rate path": acm.acm_expected})
    rows = []
    for name in series:
        d = panel.join((series[name].dropna().diff() * 100).rename("dy"), how="inner").dropna(subset=["dy"])
        for sample, g in samples(d).items():
            rows.append(row(name, sample, "10 Yr", fit("dy ~ pre + C(dow) + C(to_end)", g)))
    return pd.DataFrame(rows).rename(columns={"coef_bp": "yield_change_bp"})


def evidence_ratio(panel: pd.DataFrame) -> pd.DataFrame:
    """How much more likely the later events are if the true mean is zero than if it is the paper's."""
    after = panel[(panel.index > PAPER_END) & (panel.pre == 1)]
    rows = []
    for tenor, y in TENORS.items():
        x = after[y].dropna()
        se = x.std() / np.sqrt(len(x))
        log_ratio = ((x.mean() - PAPER_MEANS[tenor]) ** 2 - x.mean() ** 2) / (2 * se ** 2)
        rows.append({"tenor": tenor, "events": len(x), "mean_bp": x.mean(), "se": se, "paper_mean_bp": PAPER_MEANS[tenor],
                     "odds_zero_vs_paper": float(np.exp(log_ratio))})
    return pd.DataFrame(rows)


def move_tests(panel: pd.DataFrame) -> pd.DataFrame:
    """Does Treasury implied volatility fall on the pre-day, and does its earlier rise predict the gain?"""
    move = pd.read_csv(RAW / "move.csv", parse_dates=["date"], index_col="date").move.reindex(panel.index).ffill()
    d = panel.assign(dmove=move.diff(), build_up=move.shift(1) - move.shift(6)).dropna(subset=["dmove", "build_up"])
    rows = []
    for sample, g in samples(d).items():
        rows.append(row("Change in MOVE on the pre-day", sample, "MOVE", fit("dmove ~ pre + C(dow) + C(to_end)", g)))
        rows.append(row("Change in MOVE over the prior week", sample, "MOVE", fit("build_up ~ pre + C(dow) + C(to_end)", g)))
        events = g[g.pre == 1].dropna(subset=["r10"])
        rows.append(row("10Y gain on the prior week's MOVE change", sample, "10 Yr", fit("r10 ~ build_up", events), "build_up"))
    return pd.DataFrame(rows)


def stability(panel: pd.DataFrame) -> pd.DataFrame:
    """The controlled estimate without each year, and without the event that helps it most."""
    rows = []
    for tenor, y in TENORS.items():
        d = panel.dropna(subset=[y])
        for year in sorted(d[d.pre == 1].year.unique()):
            rows.append(row(f"Without {year}", "1991-2026", tenor, fit(f"{y} ~ pre + C(dow) + C(to_end)", d[d.year != year])))
        best = d[d.pre == 1][y].idxmax()
        rows.append({**row("Without its largest gain", "1991-2026", tenor, fit(f"{y} ~ pre + C(dow) + C(to_end)", d.drop(index=best))), "dropped": best.date()})
    return pd.DataFrame(rows)


def month_groups(panel: pd.DataFrame) -> pd.DataFrame:
    """Exploratory: ordinary-day returns near month-end by group of months, and the gain with controls specific to each group."""
    d = panel.assign(cycle=np.select([panel.index.month.isin([1, 4, 7, 10]), panel.index.month.isin([2, 5, 8, 11])], ["Jan, Apr, Jul, Oct", "Feb, May, Aug, Nov"], "Mar, Jun, Sep, Dec"), month=panel.index.month)
    rows = []
    for tenor, y in TENORS.items():
        g = d.dropna(subset=[y])
        for cycle, h in g[(g.pre == 0) & (g.to_end <= 2)].groupby("cycle"):
            rows.append({"kind": "Ordinary days", "tenor": tenor, "label": cycle, **{f"to_end_{k}": h[h.to_end == k][y].mean() for k in range(3)}})
        for name, formula in [("Pooled, as in the plan", f"{y} ~ pre + C(dow) + C(to_end)"), ("Specific to each group of months", f"{y} ~ pre + C(dow) + C(to_end) * C(cycle)"), ("Specific to each calendar month", f"{y} ~ pre + C(dow) + C(to_end) * C(month)")]:
            m = fit(formula, g)
            rows.append({"kind": "Gain", "tenor": tenor, "label": name, "coef_bp": m.params["pre"], "se": m.bse["pre"], "p": m.pvalues["pre"]})
    return pd.DataFrame(rows)


def event_grid(panel: pd.DataFrame) -> pd.DataFrame:
    """Exploratory: mean return by distance from the Monday estimate and by position in the month.

    The same position at different distances from the estimate separates the two stories, which a
    regression on calendar dummies cannot do, since almost every Friday near these month-ends is a pre-day.
    """
    dates = pd.read_csv(REFERENCE / "refunding_dates.csv", parse_dates=["tra_date"])
    index = panel.index
    offset = pd.Series(np.nan, index=index)
    for at in index.searchsorted(dates.tra_date.values):
        for k in OFFSETS:
            if 0 <= at + k < len(index):
                offset.iloc[at + k] = k
    d = panel.assign(offset=offset).dropna(subset=["offset"])
    position = np.select([d.to_end.between(lo, hi) for lo, hi in POSITIONS.values()], list(POSITIONS), "")
    d = d.assign(position=position)
    rows = []
    for tenor, y in TENORS.items():
        for (place, k), g in d.dropna(subset=[y]).groupby(["position", "offset"]):
            rows.append({"tenor": tenor, "position": place, "offset": int(k), "n": len(g), "mean_bp": g[y].mean(), "se": g[y].std() / np.sqrt(len(g)) if len(g) > 1 else np.nan})
    return pd.DataFrame(rows)


def grid_comparison(panel: pd.DataFrame, grid: pd.DataFrame) -> pd.DataFrame:
    """Exploratory: in each position, pre-days against the other days of the window, with a t-statistic."""
    rows = []
    for tenor, g in grid.groupby("tenor"):
        for place, h in g.groupby("position"):
            pre, other = h[h.offset == -1], h[h.offset != -1]
            if pre.empty or pre.n.iloc[0] < 2:
                continue
            n_other = other.n.sum()
            mean_other = (other.mean_bp * other.n).sum() / n_other
            se_other = np.sqrt(((other.se.fillna(0) * other.n) ** 2).sum()) / n_other
            diff, se = pre.mean_bp.iloc[0] - mean_other, np.hypot(pre.se.iloc[0], se_other)
            rows.append({"tenor": tenor, "position": place, "pre_n": int(pre.n.iloc[0]), "pre_mean_bp": pre.mean_bp.iloc[0], "other_n": int(n_other), "other_mean_bp": mean_other, "difference_bp": diff, "se": se, "t": diff / se})
    return pd.DataFrame(rows)


def power_table(panel: pd.DataFrame, control: pd.DataFrame) -> pd.DataFrame:
    """How many events would be needed for 80% power at 5%, against the paper's size and against the controlled size?"""
    rows = []
    whole = control[(control["sample"] == "1991-2026") & (control.test == "Each of the last five days")].set_index("tenor")
    for tenor, y in TENORS.items():
        sd = panel[panel.pre == 1][y].std()
        for label, size in [("Paper's raw estimate", PAPER_MEANS[tenor]), ("After month-end control", whole.loc[tenor, "coef_bp"])]:
            events = ((1.96 + 0.84) * sd / size) ** 2
            rows.append({"tenor": tenor, "effect": label, "effect_bp": size, "sd_bp": sd, "events_needed": events, "years_needed": events / 4})
    return pd.DataFrame(rows)


def no_effect_tests(control: pd.DataFrame) -> pd.DataFrame:
    """Is the controlled gain inside the plan's cost bound, or clearly above it? Otherwise it is inconclusive."""
    whole = control[(control["sample"] == "1991-2026") & (control.test == "Each of the last five days")]
    rows = []
    for r in whole.itertuples():
        bound = NO_EFFECT_BOUNDS[r.tenor]
        low90, high90, low95, high95 = r.coef_bp - 1.645 * r.se, r.coef_bp + 1.645 * r.se, r.coef_bp - 1.96 * r.se, r.coef_bp + 1.96 * r.se
        verdict = "No gain beyond costs" if low90 >= -bound and high90 <= bound else "Gain differs from zero" if low95 > 0 else "Inconclusive"
        rows.append({"tenor": r.tenor, "estimate_bp": r.coef_bp, "se": r.se, "low90": low90, "high90": high90, "bound_bp": bound, "verdict": verdict})
    return pd.DataFrame(rows)


def fomc_gap() -> pd.DataFrame:
    """The change in the post-FOMC group since 2024, allowing for the uncertainty in both periods."""
    f = pd.read_csv(RESULTS / "by_fomc_proximity.csv")
    f = f[f.group == "Soon after an FOMC decision"]
    rows = []
    for tenor, g in f.groupby("tenor"):
        before, after = g[g.period == "1991-2023"].iloc[0], g[g.period == "2024-2026"].iloc[0]
        se_before, se_after = before.sd_bp / np.sqrt(before.n), after.sd_bp / np.sqrt(after.n)
        gap = after.mean_bp - before.mean_bp
        rows.append({"tenor": tenor, "before_bp": before.mean_bp, "before_n": before.n, "after_bp": after.mean_bp, "after_n": after.n, "gap_bp": gap, "se": np.hypot(se_before, se_after), "t": gap / np.hypot(se_before, se_after)})
    return pd.DataFrame(rows)


def sharpe_both_ways() -> pd.DataFrame:
    """The strategy's Sharpe ratio scaled as if it traded daily, and as what it earns over a year of four trades."""
    r = pd.read_csv(RESULTS / "replication_1991_2023.csv")
    per_event = r.mean_bp / r.sd_bp
    return pd.DataFrame({"tenor": r.tenor, "per_event": per_event, "scaled_by_root_252": per_event * np.sqrt(252), "per_year_four_trades": per_event * np.sqrt(4)})


def verdicts(control: pd.DataFrame, split: pd.DataFrame, matched: pd.DataFrame, bund: pd.DataFrame, decomp: pd.DataFrame, stable: pd.DataFrame) -> pd.DataFrame:
    """Apply the plan's rules to each main hypothesis over the whole period."""
    whole = lambda f: f[f["sample"] == "1991-2026"]
    claims = []
    for t in TENORS:
        c = whole(control)[(whole(control).test == "Each of the last five days") & (whole(control).tenor == t)].iloc[0]
        claims.append(("Gain after month-end control", t, c.coef_bp, c.p))
        for label in ("Last three days of month", "Earlier in month"):
            s = whole(split)[(whole(split).test == label) & (whole(split).tenor == t)].iloc[0]
            claims.append((f"Gain, {label.lower()}", t, s.coef_bp, s.p))
        b = whole(bund)[(whole(bund).test == "US gain beyond Bunds") & (whole(bund).tenor == t)].iloc[0]
        claims.append(("Gain beyond Bunds", t, b.coef_bp, b.p))
    for name in ("Real yield", "Breakeven", "Term premium", "Expected rate path"):
        s = whole(decomp)[whole(decomp).test == name].iloc[0]
        claims.append((f"10Y yield move: {name.lower()}", "10 Yr", s.yield_change_bp, s.p))
    table = pd.DataFrame(claims, columns=["claim", "tenor", "estimate_bp", "p"])
    table["holm_p"] = multipletests(table.p, method="holm")[1]
    gain = table.claim == "Gain after month-end control"
    for t in TENORS:
        s = stable[stable.tenor == t]
        years = s[s.test.str.startswith("Without 1") | s.test.str.startswith("Without 2")]
        mask = gain & (table.tenor == t)
        table.loc[mask, "matched_p"] = matched[(matched["sample"] == "1991-2026") & (matched.tenor == t)].p.iloc[0]
        table.loc[mask, "worst_year_p"] = years.p.max()
        table.loc[mask, "smallest_without_a_year"] = years.coef_bp.min()
        table.loc[mask, "without_largest_gain"] = s[s.test == "Without its largest gain"].coef_bp.iloc[0]
    return table


def main() -> None:
    """Run the planned tests and save every table."""
    panel = build_panel()
    rng = np.random.default_rng(SEED)
    control, split, matched = month_end_control(panel), month_end_split(panel), matched_placebo(panel, rng)
    bund, decomp, stable = bund_tests(panel), decomposition(panel), stability(panel)
    evidence, move = evidence_ratio(panel), move_tests(panel)
    position, futures, fomc = by_position(panel), futures_check(panel), fomc_check(panel)
    table = verdicts(control, split, matched, bund, decomp, stable)
    for name, frame in [("month_end_control", control), ("month_end_split", split), ("matched_placebo", matched), ("bund_tests", bund),
                        ("decomposition", decomp), ("stability", stable), ("evidence_ratio", evidence), ("move_tests", move), ("verdicts", table),
                        ("by_position", position), ("futures_check", futures), ("fomc_check", fomc)]:
        frame.round(4).to_csv(RESULTS / f"further_{name}.csv", index=False)
        print(f"\n{name.upper()}\n", frame.round(3).to_string(index=False) if name != "stability" else frame[frame.test.str.contains("largest")].round(3).to_string(index=False))
    # Added after the first results, per the test plan.
    grid = event_grid(panel)
    for name, frame in [("month_groups", month_groups(panel)), ("grid", grid), ("grid_comparison", grid_comparison(panel, grid)), ("power", power_table(panel, control)),
                        ("no_effect", no_effect_tests(control)), ("fomc_gap", fomc_gap()), ("sharpe", sharpe_both_ways())]:
        frame.round(4).to_csv(RESULTS / f"further_{name}.csv", index=False)
        print(f"\n{name.upper()}\n", frame.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
