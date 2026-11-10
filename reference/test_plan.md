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

## Added 4 November 2026, before running any of it

These follow a literature check and were written before their results were seen. They are later additions, so they are labelled exploratory and cannot be called robust, whatever they show.

1. **Does the size of index buying explain month-end?** Index buying at month-end should be largest when the most duration enters the index. Dealer notes put the extension of the Treasury index at about 0.11 to 0.12 years in February, May, August and November, against 0.06 to 0.07 in other months. So a month-end flow story predicts that the last trading day earns more in those months than in January, April, July and October. I build a proxy from Treasury's auction records: the par amount of nominal notes and bonds settling since the last month-end, times years to maturity, divided by its trailing 12-month average. Predictions, each one-sided at 5%: (a) the proxy is higher in February, May, August and November than in other months; (b) in months with no pre-announcement day, the proxy predicts a higher last-day return at 10 and 30 years.
2. **Month-end controls from clean months only.** The pooled and month-specific controls both use days in the same months as the events, so they can absorb part of any event effect. I re-estimate the gain with the position-in-month pattern taken only from months with no pre-announcement day. This is an upper estimate, and the month-specific control is a lower one.
3. **Other releases on the same days.** Pre-announcement days are usually late-month Fridays in January, April, July and October, close to advance GDP and the Employment Cost Index. I add indicators for advance GDP, ECI, payrolls and FOMC decision days to the controlled regression, with dates taken from ALFRED's vintage dates and the existing FOMC list.

**Correction to the intraday prediction above.** That text says month-end flows are expected late in the session and treats a gain in 15:00 to 17:00 as looking like month-end. Bloomberg's January 2026 methodology says US bonds are generally priced at 4pm New York and the index resets at the close of the last business day, so the 15:00 to 17:00 window straddles that pricing time. Treasury's par yields use quotes from about 3:30pm. So buying for the rebalance can fall in that window, but part of the window lands in the next day's par-yield return. The windows themselves stay as fixed.

**Added 4 November 2026, after seeing the release overlap.** While writing the code, before seeing any result, I added a row for events with no such release that day. Having seen that row, I added a split of events by which release they share a day with, the same split in futures prices and by period, and a check of whether the first release dates are right. All of it is exploratory, and the split cannot be called robust. New events are the real test: from February 2027 I will log whether each pre-announcement day shares a day with advance GDP or ECI.

## Added 6 November 2026, after rereading the first draft

No new test. Two clarifications to how existing results are read.

- **Selection in the release split.** The split of events by advance GDP and ECI was chosen after seeing the data, so its intervals and permutation p-value are conditional on that choice and overstate the evidence. An interval for one group that excludes the paper's estimate is not evidence against the paper, whose estimate averages both groups. The split stays a prediction for events from February 2027, as recorded above.
- **What the plan's timestamps show.** The first version of this file was committed on 4 November 2026 (a4ee5e9), after the 3 November tests had run, and the 4 November additions were not in that commit. So the order of plan and results cannot be checked by a reader. Only the predictions for events from February 2027 can be.
