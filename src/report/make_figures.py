"""Draw the report's charts from results/."""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

from src.config import REPORT, RESULTS
from src.report import style
from src.report.style import BAND, INK, LIGHT, MUTED, NAVY, ORANGE, line_kw, panel, zero

FIG = REPORT / "figures"


def tenor(t: str) -> str:
    """Shorten a maturity label, such as '10 Yr' to '10Y'."""
    return t.replace(" Yr", "Y")


def save(fig, name: str) -> None:
    """Tidy the layout, save the chart as a PDF in report/figures/ and free its memory."""
    fig.tight_layout()
    fig.savefig(FIG / f"{name}.pdf")
    plt.close(fig)


def replication() -> None:
    """Dots comparing this report's mean return with the paper's at each maturity."""
    rep = pd.read_csv(RESULTS / "replication_1991_2023.csv")
    x = np.arange(len(rep))
    fig, ax = plt.subplots(figsize=(6.3, 2.7))
    ax.vlines(x, 0, rep.mean_bp, color=LIGHT, lw=0.8)
    ax.plot(x, rep.paper_mean_bp, "o", color=ORANGE, mfc="white", mew=1.0, ms=8, label="Wang and Zhao (CRSP returns)")
    ax.plot(x, rep.mean_bp, "o", color=NAVY, ms=4, label="This report (free par yields)")
    ax.set_xticks(x, [tenor(t) for t in rep.tenor])
    ax.set_xlabel("Maturity")
    ax.set_ylabel("Mean return on the day (bp)")
    ax.legend(loc="upper left")
    save(fig, "replication")


def event_path() -> None:
    """Average cumulative return around the Monday estimate, historical against recent, for 10Y and 30Y."""
    d = pd.read_csv(RESULTS / "event_path.csv")
    fig, axes = plt.subplots(1, 2, figsize=(6.3, 2.9), sharey=False)
    for i, (ax, t) in enumerate(zip(axes, ["10 Yr", "30 Yr"])):
        for j, period in enumerate(["1991-2023", "2024-2026"]):
            g = d[(d.period == period) & (d.tenor == t)].sort_values("offset")
            ax.plot(g.offset, g.mean_bp.cumsum(), **line_kw(j), label=period.replace("-", "–"))
        ax.axvline(-1, color=INK, lw=0.5, ls="--", zorder=1)
        zero(ax)
        panel(ax, i, f"{tenor(t)} Treasuries")
        ax.set_xlabel("Trading days from Monday estimate")
    axes[0].set_ylabel("Cumulative mean return (bp)")
    axes[0].legend(loc="upper left")
    axes[1].text(-1.15, axes[1].get_ylim()[1] * 0.92, "Day before\nthe estimate", ha="right", va="top", fontsize=7.5, color=MUTED)
    save(fig, "event_path")


def cumulative() -> None:
    """Running total of 10Y returns on pre-announcement days, shading the period after the paper's sample."""
    d = pd.read_csv(RESULTS / "cumulative_pre_days.csv", parse_dates=["date"])
    fig, ax = plt.subplots(figsize=(6.3, 2.7))
    ax.axvspan(pd.Timestamp("2024-01-01"), d.date.max() + pd.Timedelta(days=90), color=BAND, lw=0)
    ax.step(d.date, d["10 Yr"], where="post", color=NAVY)
    ax.text(pd.Timestamp("2023-10-01"), d["10 Yr"].min() + 120, "After the\npaper's sample", ha="right", fontsize=8, color=MUTED)
    ax.set_ylabel("Running total, 10Y (bp)")
    ax.set_xlim(d.date.min(), d.date.max() + pd.Timedelta(days=90))
    save(fig, "cumulative")


def by_period() -> None:
    """30Y mean and 95% interval for each period, against the paper's estimate."""
    by = pd.read_csv(RESULTS / "by_period.csv")
    by = by[by.tenor == "30 Yr"].reset_index(drop=True)
    half = stats.t.ppf(0.975, by.n - 1) * by.sd_bp / np.sqrt(by.n)
    x = np.arange(len(by))
    fig, ax = plt.subplots(figsize=(6.3, 2.6))
    ax.errorbar(x, by.mean_bp, yerr=half, fmt="o", color=NAVY, ms=4.5, elinewidth=0.8, capthick=0.8, capsize=3)
    zero(ax)
    ax.axhline(24.33, color=ORANGE, lw=0.9, ls="--")
    ax.text(2.5, 28, "Paper's 30Y mean", ha="center", fontsize=8, color=MUTED)
    ax.set_xticks(x, [f"{p.replace('-', '–')}\n{n:.0f} events" for p, n in zip(by.period, by.n)])
    ax.set_ylabel("30Y return on the day (bp)")
    save(fig, "by_period")


def post_events() -> None:
    """Bar for each 30Y return since 2024."""
    d = pd.read_csv(RESULTS / "after_sample_events.csv")
    labels = pd.to_datetime(d.announcement).dt.strftime("%b %y")
    x = np.arange(len(d))
    fig, ax = plt.subplots(figsize=(6.3, 2.5))
    ax.bar(x, d["30 Yr"], width=0.6, color=NAVY, lw=0)
    zero(ax)
    ax.set_xticks(x, labels, rotation=0)
    ax.set_ylabel("30Y return on the day (bp)")
    ax.tick_params(axis="x", labelsize=7.5)
    save(fig, "post_events")


def month_end() -> None:
    """Pre-days against ordinary days at each distance from month-end, with 95% intervals."""
    d = pd.read_csv(RESULTS / "further_by_position.csv")
    names = ["Last day", "2nd last", "3rd last", "4th last", "5th last", "Earlier"]
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 3.1))
    for i, (ax, t) in enumerate(zip(axes, ["10 Yr", "30 Yr"])):
        g = d[d.tenor == t].sort_values("to_end")
        x = np.arange(len(g))
        ax.errorbar(x - 0.13, g.event_mean_bp, yerr=1.96 * g.event_se, fmt="o", color=ORANGE, ms=4, elinewidth=0.8, capthick=0.8,
                    label="Pre-announcement days")
        ax.errorbar(x + 0.13, g.ordinary_mean_bp, yerr=1.96 * g.ordinary_se, fmt="s", color=NAVY, mfc="white", ms=3.5, elinewidth=0.8,
                    capthick=0.8, label="Ordinary days")
        zero(ax)
        ax.set_xticks(x, names, rotation=35, ha="right")
        ax.tick_params(axis="x", labelsize=7.5)
        panel(ax, i, f"{tenor(t)} Treasuries")
    axes[0].set_ylabel("Mean return on the day (bp)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(FIG / "month_end.pdf", bbox_inches="tight")
    plt.close(fig)


def release_types() -> None:
    """The controlled gain by the release sharing the day, next to release days with no event, with 95% intervals."""
    d = pd.read_csv(RESULTS / "later_release_types.csv")
    groups = ["Both", "Advance GDP only", "ECI only", "Neither", "Non-event GDP days", "Non-event ECI days"]
    names = ["Event: GDP and ECI", "Event: GDP only", "Event: ECI only", "Event: neither", "No event: GDP day", "No event: ECI day"]
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 2.9), sharey=True)
    y = np.arange(len(groups))[::-1]
    for i, (ax, t) in enumerate(zip(axes, ["10 Yr", "30 Yr"])):
        g = d[d.tenor == t].set_index("group").loc[groups]
        for rows, colour, marker, face in [(range(0, 4), ORANGE, "o", ORANGE), (range(4, 6), NAVY, "s", "white")]:
            rows = list(rows)
            ax.errorbar(g.gain.values[rows], y[rows], xerr=1.96 * g.se.values[rows], fmt=marker, color=colour, mfc=face, ms=4,
                        elinewidth=0.8, capthick=0.8)
        zero(ax, "x")
        panel(ax, i, f"{tenor(t)} Treasuries")
        ax.set_xlabel("Gain after controls (bp)")
    axes[0].set_yticks(y, names)
    save(fig, "release_types")


def main() -> None:
    """Draw every figure."""
    FIG.mkdir(parents=True, exist_ok=True)
    style.apply()
    for draw in (replication, event_path, cumulative, by_period, post_events, month_end, release_types):
        draw()


if __name__ == "__main__":
    main()
