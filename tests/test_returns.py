"""Checks on the bond return maths and on finding the pre-announcement day."""
import numpy as np
import pandas as pd

from src.analysis.analyse import PAPER_MEANS
from src.analysis.further_tests import power_table

from src.analysis.analyse import pre_days
from src.analysis.further_tests import LAST_TRACKED, PAPER_MEANS, calendar_panel, evidence_ratio
from src.analysis.returns import par_bond_price


def test_par_bond_prices_at_one_when_yield_unchanged():
    """A par bond is worth par if its yield does not move."""
    assert np.isclose(par_bond_price(np.array([0.05]), np.array([0.05]), 10)[0], 1.0)


def test_price_rises_when_yield_falls():
    """A lower yield must mean a higher price."""
    assert par_bond_price(np.array([0.05]), np.array([0.04]), 30)[0] > 1.0


def test_ten_year_duration_is_about_right():
    """A 1bp fall in the 10-year yield should give a return close to its known duration."""
    # A 1bp fall on a 5% ten-year par bond is worth about 7.8bp.
    change = par_bond_price(np.array([0.05]), np.array([0.0499]), 10)[0] - 1
    assert 7.5e-4 < change < 8.1e-4


def test_pre_day_is_the_trading_day_before_a_monday():
    """The day before a Monday estimate is the previous Friday, not the weekend."""
    index = pd.bdate_range("2026-07-27", "2026-08-07")
    days = pre_days(pd.Series(pd.to_datetime(["2026-08-03"])), index)
    assert days[0] == pd.Timestamp("2026-07-31")


def test_days_to_month_end_count_back_from_the_last_trading_day():
    """The last trading day is 0, and days far from month-end share one group."""
    index = pd.bdate_range("2026-10-01", "2026-10-30")
    panel = calendar_panel(index)
    assert panel.loc["2026-10-30", "to_end"] == 0
    assert panel.loc["2026-10-27", "to_end"] == 3
    assert panel.loc["2026-10-01", "to_end"] == LAST_TRACKED + 1


def test_evidence_favours_the_paper_when_the_later_mean_matches_it():
    """If later events average the paper's number, the odds should lean against zero."""
    index = pd.bdate_range("2024-01-01", periods=8)
    returns = [PAPER_MEANS["10 Yr"] + d for d in (-5, 5, -5, 5)] * 2
    panel = pd.DataFrame({"r10": returns, "r30": returns, "pre": 1}, index=index)
    assert evidence_ratio(panel).set_index("tenor").loc["10 Yr", "odds_zero_vs_paper"] < 1


def test_power_table_needs_more_events_for_a_smaller_effect():
    """Halving the effect should multiply the events needed by four."""
    panel = pd.DataFrame({"pre": 1, "r10": [10.0, -10.0] * 20, "r30": [20.0, -20.0] * 20})
    control = pd.DataFrame({"sample": "1991-2026", "test": "Each of the last five days", "tenor": ["10 Yr", "30 Yr"], "coef_bp": [PAPER_MEANS["10 Yr"] / 2, PAPER_MEANS["30 Yr"] / 2]})
    table = power_table(panel, control).set_index(["tenor", "effect"])
    ratio = table.loc[("10 Yr", "After month-end control"), "events_needed"] / table.loc[("10 Yr", "Paper's raw estimate"), "events_needed"]
    assert abs(ratio - 4) < 1e-9
