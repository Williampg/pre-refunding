"""Checks on the later tests' release dates and split."""
import pandas as pd

from src.analysis.later_tests import first_after_quarter, split_terms


def test_first_release_skips_late_revisions_to_the_previous_quarter():
    dates = pd.Series(pd.to_datetime(["2026-01-22", "2026-02-20", "2026-03-13", "2026-04-30"]))
    found = first_after_quarter(dates)
    assert pd.Timestamp("2026-02-20") in found  # first vintage for Q4 2025, 23 or more days after quarter-end
    assert pd.Timestamp("2026-01-22") not in found
    assert pd.Timestamp("2026-04-30") in found


def test_split_gives_every_event_exactly_one_group():
    d = pd.DataFrame({"pre": [1, 1, 1, 1, 1, 0], "gdp": [1, 0, 1, 0, 0, 1], "eci": [0, 1, 1, 0, 0, 1], "payrolls": [0, 0, 0, 1, 0, 0], "fomc": [0] * 6})
    s = split_terms(d)
    assert (s.pre_with + s.pre_alone + s.pre_other).tolist() == [1, 1, 1, 1, 1, 0]
    assert (s.pre_gdp + s.pre_eci + s.pre_both).tolist() == [1, 1, 1, 0, 0, 0]
