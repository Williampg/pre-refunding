# Do Treasuries Still Rally Before Refunding Announcements? A Free-Data Replication and Post-Sample Test

William Pham Grevskott, November 2026. The paper is [`paper.pdf`](paper.pdf); its LaTeX source is in `report/`.

Wang and Zhao ([Pre-Refunding Announcement Gains in U.S. Treasurys](https://doi.org/10.31235/osf.io/xucf8)) find that long-dated Treasuries earn unusually high returns on the day before Treasury's Monday borrowing estimate. Their sample ends in 2023. This project rebuilds the result on free data, tests the events since in bonds and in futures, and asks how much of the gain is the known month-end rally in Treasuries.

## Main findings

- The result replicates closely on free par yields: the 30-year mean is 23.50bp against the original 24.33bp, and the 10-year mean 13.19bp against 12.62bp.
- It has not clearly appeared since. The 12 events from 2024 to 2026 average -2.25bp at 30 years, with a 95% interval of -42.4 to +37.9bp that includes both zero and the original estimate. The strongest subset, events soon after an FOMC decision, averaged 23.4bp at 10 years through 2023 and -12.1bp since, on only 6 events. Futures agree: all five contracts are positive through 2023 and close to zero with mixed signs since, and none covers its costs.
- Much of the gain is a month-end effect. Pre-announcement days cluster on the last days of the month, when ordinary days also earn the most, and with a separate control for each of those days the gain over 1991-2026 falls from 10.5bp to 7.2bp at 10 years (p=0.07) and from 19.0bp to 8.0bp at 30 years (p=0.33). Neither passes the robustness rules in `reference/test_plan.md`, although the intervals still include the original estimates.
- The separate gain is therefore unresolved, and waiting will not resolve it: it is neither significant nor inside a cost-based bound, and at the size left after the month-end control a decisive test would take about 70 years of events at 10 years. Bunds do not move on these days, and the yield move is real rather than breakeven, so what is left looks US-specific but small.
- The headline Sharpe ratio above four scales event-day returns as if the trade repeated daily; over a year of four trades it is about 0.6, before costs.
- In exploratory work, any separate gain sits one or two days before the last trading day (40 events, t=2.0), and the gain sits on the events that share a day with advance GDP or the Employment Cost Index: since October 1996, those 76 events gain 12.2bp after controls at 10 years, while the 43 with no such release earn -5.5bp. Because that split was chosen after looking at the data, its intervals and p-values overstate the evidence, and both patterns are logged in the test plan as predictions for new events from February 2027.
- A proxy for duration entering the index is highest in refunding months, but the last day of the month earns most in January, April, July and October, so the size of index buying does not explain which months earn most.

## Repository structure

```
reference/    test plan, announcement dates and their sources
src/data/     downloads Treasury yields, futures, controls and release calendars
src/analysis/ returns, the event study, planned and exploratory tests
src/report/   tables, figures and the LaTeX build
results/      output tables
report/       LaTeX source, generated tables and figures
tests/        unit tests
```

## Reproducing the results

```
pip install -r requirements.txt
python -m src.data.download_ibkr   # optional intraday futures; slow, needs IB Gateway
python run_all.py
python -m pytest tests
```

Data come from [Treasury's daily par yield curve](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve), Yahoo Finance and ALFRED, with intraday futures from IBKR, and are not stored here. The intraday check needs an IBKR account, since IBKR data cannot be redistributed.

This is research, not investment advice.
