# Further tests: pre-refunding

## What counts as robust

Fixed on 3 November 2026, before any of these tests was run. A result is called robust only if it passes all of these:

1. **Two kinds of inference agree.** Significant at 5% under both an analytic standard error and a randomisation test.
2. **Multiple testing.** It survives a Holm correction across the main tests listed below, at 5%.
3. **No single year.** Dropping any one year does not flip the sign or take p above 0.10.
4. **No single event.** Dropping the most influential event does not flip the sign.
5. **Clean placebo.** The matching placebo shows no effect of similar size.

A result that passes some of these is called suggestive. Anything else is reported as no evidence. Tests added after seeing results are labelled exploratory and cannot be called robust.

## Main tests

Each uses 10-year and 30-year returns on the pre-announcement day, 1991-2026.

1. **Month-end control.** Hartley and Schwarz (2019) show that Treasury gains build over the last few days of a month, not only the last. Regress daily returns on the pre-day with weekday and days-to-month-end effects. Expect a smaller but positive coefficient if the pattern is distinct.
2. **Month-end split.** Compare pre-days within the last three trading days of a month with those outside it. A distinct pattern should show gains in both.
3. **Matched placebo.** Draw random days matched on weekday and position within the month, and compare means.
4. **German placebo.** Germany has no event on these days. Bund returns should show little, and the US gain should remain after allowing for the normal link to Bunds.
5. **Real or inflation.** Split the 10-year yield move into TIPS real yield and breakeven. A supply or term premium story points to real yields.
6. **Term premium or rate path.** Split the 10-year move with the NY Fed's ACM model.

## Supporting measures

- Evidence ratio for the later events: how much more likely they are if the true mean is the paper's or zero.
- Change in MOVE on the pre-day and over the week before, since 2024 against earlier.

## Added 3 November 2026, after seeing the first results

**Exploratory, seen before being written down.**
- Month-end controls specific to each group of months (January, April, July, October; February, May, August, November; March, June, September, December).
- The grid of mean returns by distance from the Monday estimate and position in the month.
- Power against the size left after the month-end control.

**Claims of no effect.** A claim of no effect now needs a 90% interval inside a stated bound (two one-sided tests at 5%). The bound for each maturity is the futures cost of one round trip as a share of the contract's price: about 3.3bp at 10 years (ZN) and 6bp at 30 years (ZB). A result inside neither test is called inconclusive.

**Fixed now, before the data exist.** These use events and prices not yet seen.

1. **Grid prediction on new events.** Starting with the February 2027 estimate, the rough check suggests a separate gain only when the pre-announcement day falls one or two trading days before the last trading day of the month, not on the last day itself. The test is the 10-year mean on new events in that position against other days in the same position, 5% one-sided, once at least 12 such events exist. Until then each event is logged and no conclusion is drawn.
2. **Intraday timing in futures.** Using IBKR five-minute bars from late 2024, compare when returns arrive on pre-announcement days and on other last-three-day days, in four windows New York time: 17:00 to 08:20, 08:20 to 12:00, 12:00 to 15:00 and 15:00 to 17:00. Month-end index flows are expected late in the session, so a gain that arrives late looks like month-end and one that arrives early does not. With about nine events this can only be descriptive.
