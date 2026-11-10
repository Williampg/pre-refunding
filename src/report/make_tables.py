"""Write each report table as LaTeX rows from results/, so no number is retyped by hand."""
from __future__ import annotations

import pandas as pd

from src.config import REPORT, RESULTS

TAB = REPORT / "tables"


def write_rows(name: str, rows: list[str]) -> None:
    """Save table rows as a .tex file in report/tables/."""
    TAB.mkdir(parents=True, exist_ok=True)
    (TAB / f"{name}.tex").write_text("\n".join(rows) + "\n")


def tenor(t: str) -> str:
    """Shorten a maturity label, such as '10 Yr' to '10Y'."""
    return t.replace(" Yr", "Y")


def p_text(p: float) -> str:
    """Format a p-value, showing small ones as <0.01."""
    return "$<$0.01" if p < 0.01 else f"{p:.2f}"


def main() -> None:
    """Turn each results CSV into LaTeX table rows, so no number is typed by hand."""
    rep = pd.read_csv(RESULTS / "replication_1991_2023.csv")
    write_rows("replication", [
        f"{tenor(r.tenor)} & {r.n:.0f} & {r.mean_bp:.2f} & {r.paper_mean_bp:.2f} & {r.t_stat:.2f} & "
        f"{r.hit_rate * 100:.0f}\\% & {r.other_days_mean_bp:.2f} & {p_text(r.same_weekday_p)} \\\\" for r in rep.itertuples()])
    post = pd.read_csv(RESULTS / "after_sample_2024_2026.csv")
    write_rows("after_sample", [
        f"{tenor(r.tenor)} & {r.n:.0f} & {r.mean_bp:.2f} & [{r.ci95_low:.1f}, {r.ci95_high:.1f}] & "
        f"{r.hit_rate * 100:.0f}\\% & {r.paper_mean_bp:.2f} & {r.t_vs_paper:.2f} \\\\" for r in post.itertuples()])
    events = pd.read_csv(RESULTS / "after_sample_events.csv")
    write_rows("events", [
        f"{r.Date} & {r.announcement} & {r._2:.1f} & {r._3:.1f} & {r._4:.1f} \\\\" for r in events.itertuples(index=False)])
    by = pd.read_csv(RESULTS / "by_period.csv")
    write_rows("by_period", [
        f"{r.period.replace('-', '--')} & {tenor(r.tenor)} & {r.n:.0f} & {r.mean_bp:.2f} & {r.sd_bp:.1f} & {r.t_stat:.2f} & "
        f"{r.hit_rate * 100:.0f}\\% \\\\" for r in by.itertuples()])
    fomc = pd.read_csv(RESULTS / "by_fomc_proximity.csv")
    write_rows("fomc", [
        f"{r.period.replace('-', '--')} & {r.group} & {tenor(r.tenor)} & {r.n:.0f} & {r.mean_bp:.2f} & {r.t_stat:.2f} & {r.hit_rate * 100:.0f}\\% \\\\" for r in fomc.itertuples()])
    control = pd.read_csv(RESULTS / "further_month_end_control.csv")
    write_rows("month_end", [
        f"{r.test} & {r.coef_bp:.1f} & {r.se:.1f} & {p_text(r.p)} & {q.coef_bp:.1f} & {q.se:.1f} & {p_text(q.p)} \\\\"
        for r, q in zip(control[(control["sample"] == "1991-2026") & (control.tenor == "10 Yr")].itertuples(),
                        control[(control["sample"] == "1991-2026") & (control.tenor == "30 Yr")].itertuples())])
    split = pd.read_csv(RESULTS / "further_month_end_split.csv")
    write_rows("month_split", [
        f"{r.test} & {tenor(r.tenor)} & {r.events:.0f} & {r.mean_bp:.1f} & {r.ordinary_mean_bp:.1f} & {r.coef_bp:.1f} & {r.se:.1f} & {p_text(r.p)} \\\\"
        for r in split[split["sample"] == "1991-2026"].itertuples()])
    futures = pd.read_csv(RESULTS / "further_futures_check.csv")
    write_rows("futures_check", [
        f"{r.contract.replace('=F', '')} & {r.events:.0f} & {r.raw_bp:.1f} & {p_text(r.raw_p)} & {r.controlled_bp:.1f} & {r.controlled_se:.1f} & {p_text(r.controlled_p)} & {r.away_from_month_end_bp:.1f} \\\\"
        for r in futures.itertuples()])
    bund = pd.read_csv(RESULTS / "further_bund_tests.csv")
    decomp = pd.read_csv(RESULTS / "further_decomposition.csv")
    rows = [f"{r.test} & {r.coef_bp:.1f} & {r.se:.1f} & {p_text(r.p)} & {r.n:,.0f} \\\\" for r in bund[bund["sample"] == "1991-2026"].itertuples() if "Bund return" in r.test]
    rows += [f"{r.test} ({tenor(r.tenor)}) & {r.coef_bp:.1f} & {r.se:.1f} & {p_text(r.p)} & {r.n:,.0f} \\\\" for r in bund[bund["sample"] == "1991-2026"].itertuples() if "beyond" in r.test]
    write_rows("bund", rows)
    write_rows("decomposition", [
        f"{r.test} & {r.yield_change_bp:.2f} & {r.se:.2f} & {p_text(r.p)} \\\\" for r in decomp[decomp["sample"] == "1991-2026"].itertuples()])
    verdicts = pd.read_csv(RESULTS / "further_verdicts.csv")
    write_rows("verdicts", [
        f"{r.claim.replace('10Y yield move: ', 'Yield move: ')} & {tenor(r.tenor)} & {r.estimate_bp:.1f} & {p_text(r.p)} & {p_text(r.holm_p)} \\\\" for r in verdicts.itertuples()])
    groups = pd.read_csv(RESULTS / "further_month_groups.csv")
    gain = groups[groups.kind == "Gain"]
    write_rows("month_groups", [
        f"{r.label} & {r.coef_bp:.1f} & {r.se:.1f} & {p_text(r.p)} & {q.coef_bp:.1f} & {q.se:.1f} & {p_text(q.p)} \\\\"
        for r, q in zip(gain[gain.tenor == "10 Yr"].itertuples(), gain[gain.tenor == "30 Yr"].itertuples())])
    ordinary = groups[groups.kind == "Ordinary days"]
    write_rows("month_ordinary", [
        f"{r.label} & {r.to_end_0:.1f} & {r.to_end_1:.1f} & {r.to_end_2:.1f} & {q.to_end_0:.1f} & {q.to_end_1:.1f} & {q.to_end_2:.1f} \\\\"
        for r, q in zip(ordinary[ordinary.tenor == "10 Yr"].itertuples(), ordinary[ordinary.tenor == "30 Yr"].itertuples())])
    grid = pd.read_csv(RESULTS / "further_grid_comparison.csv")
    order = ["Last day of month", "One or two days before", "Three or four days before", "Earlier in month"]
    rows = []
    for tenor_name in ("10 Yr", "30 Yr"):
        g = grid[grid.tenor == tenor_name].set_index("position")
        rows += [f"{tenor(tenor_name)} & {k} & {g.loc[k, 'pre_n']:.0f} & {g.loc[k, 'pre_mean_bp']:.1f} & {g.loc[k, 'other_n']:.0f} & {g.loc[k, 'other_mean_bp']:.1f} & {g.loc[k, 'difference_bp']:.1f} & {g.loc[k, 't']:.2f} \\\\" for k in order]
    write_rows("grid", rows)
    power = pd.read_csv(RESULTS / "further_power.csv")
    write_rows("power", [f"{tenor(r.tenor)} & {r.effect} & {r.effect_bp:.1f} & {r.sd_bp:.0f} & {r.events_needed:.0f} & {r.years_needed:.0f} \\\\" for r in power.itertuples()])
    bounds = pd.read_csv(RESULTS / "further_no_effect.csv")
    write_rows("no_effect", [f"{tenor(r.tenor)} & {r.estimate_bp:.1f} & [{r.low90:.1f}, {r.high90:.1f}] & {r.bound_bp:.1f} & {r.verdict} \\\\" for r in bounds.itertuples()])
    timing = pd.read_csv(RESULTS / "intraday_timing.csv")
    order = ["17:00 to 08:20", "08:20 to 12:00", "12:00 to 15:00", "15:00 to 17:00"]
    rows = []
    for (symbol, group), g in timing.groupby(["symbol", "group"], sort=False):
        w = g.set_index("window")
        rows.append(f"{symbol} & {group} & {w.days.max():.0f} & " + " & ".join(f"{w.loc[k, 'mean_bp']:.1f} ({w.loc[k, 'se']:.1f})" for k in order) + " \\\\")
    write_rows("intraday", rows or ["\\multicolumn{7}{l}{Futures bars were still downloading when this report was built.} \\\\"])
    later = {name: pd.read_csv(RESULTS / f"later_{name}.csv") for name in ("proxy_groups", "last_day_groups", "proxy_slope", "macro_control", "release_split", "release_types", "fomc_cross")}
    last = later["last_day_groups"].set_index("tenor")
    columns = {"Feb, May, Aug, Nov": "refunding_months", "Jan, Apr, Jul, Oct": "window_months", "Mar, Jun, Sep, Dec": "other_months"}
    write_rows("flow_groups", [
        f"{r.group} & {r.months:.0f} & {r.added:.2f} & {last.loc['10 Yr', columns[r.group]]:.1f} & {last.loc['30 Yr', columns[r.group]]:.1f} \\\\" for r in later["proxy_groups"].itertuples()])
    write_rows("flow_slope", [
        f"{tenor(r.tenor)} & {r.sample} & {r.n:.0f} & {r.slope_bp:.1f} & {r.se:.1f} & {r.one_sided_p:.2f} \\\\" for r in later["proxy_slope"].itertuples()])
    macro = later["macro_control"].set_index(["spec", "tenor"])
    specs = ["Month-end controls only", "Adding GDP, payrolls and FOMC days", "Month-end controls only, from Oct 1996", "Adding GDP, ECI, payrolls and FOMC days, from Oct 1996"]
    write_rows("macro_control", [
        f"{name} & " + " & ".join(f"{macro.loc[(name, t), 'coef_bp']:.1f} & {macro.loc[(name, t), 'se']:.1f} & {p_text(macro.loc[(name, t), 'p'])}" for t in ("10 Yr", "30 Yr")) + " \\\\" for name in specs])
    names = {"10 Yr": "10Y par yield", "30 Yr": "30Y par yield", "ZN": "ZN futures", "ZB": "ZB futures"}
    write_rows("release_split", [
        f"{names[r.outcome]} & {r.period.replace('-', '--')} & {r.n_with:.0f} & {r.gain_with:.1f} ({r.se_with:.1f}) & {r.n_alone:.0f} & {r.gain_alone:.1f} ({r.se_alone:.1f}) & {r.diff:.1f} ({r.diff_se:.1f}) & {p_text(r.diff_p)} \\\\" for r in later["release_split"].itertuples()])
    types = later["release_types"].set_index(["group", "tenor"])
    groups = ["Both", "Advance GDP only", "ECI only", "Neither", "Non-event GDP days", "Non-event ECI days"]
    write_rows("release_types", [
        f"{g} & " + " & ".join(f"{types.loc[(g, t), 'events']:.0f} & {types.loc[(g, t), 'raw']:.1f} & {types.loc[(g, t), 'gain']:.1f} ({types.loc[(g, t), 'se']:.1f})" for t in ("10 Yr", "30 Yr")) + " \\\\" for g in groups])
    cross = later["fomc_cross"].set_index(["proximity", "group", "tenor"])
    labels = {"after_fomc": "Soon after an FOMC decision", "before_fomc": "Soon before an FOMC decision", "no_fomc": "No FOMC within a week"}
    write_rows("fomc_cross", [
        f"{name} & " + " & ".join(f"{cross.loc[(k, g, t), 'events']:.0f} & {cross.loc[(k, g, t), 'mean_bp']:.1f} ({cross.loc[(k, g, t), 'se']:.1f})" for t in ("10 Yr", "30 Yr") for g in ("With GDP or ECI", "Neither")) + " \\\\" for k, name in labels.items()])
    fut = pd.read_csv(RESULTS / "futures.csv")
    write_rows("futures", [
        f"{r.label} & {r.period.replace('-', '--')} & {r.n:.0f} & {r.mean_bp:.2f} & {r.t_stat:.2f} & {r.hit_rate * 100:.0f}\\% & "
        f"{r.gross_usd_per_contract:,.0f} & {r.cost_usd_round_trip:.0f} \\\\" for r in fut.itertuples()])


if __name__ == "__main__":
    main()
