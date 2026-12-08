# Challenge 9: Getai release report

**The question:** What fraction of attempts succeeded on the less reliable path?
**The answer:** Total each path first, then report the lower rate. Don't pool the two paths.

## First attempt (before reading the public checks)

| | keyboard | touch | pooled (starter) | worst path (asked for) |
|---|---|---|---|---|
| Fixture `[("keyboard", 9, 9), ("touch", 0, 1)]` | 9/9 = 100 % | 0/1 = 0 % | **9/10 = 90 %** | **0** |

I worked out the expected answer by hand: min(9/9, 0/1) = 0. Run through the starter, the fixture reported `9/10`.

There are two possible causes for a healthy-looking report while a path fails:

1. **Aggregation (in the report).** The report adds up confirmations and attempts across both paths. Keyboard has more attempts, so its good rate swamps the touch failure.
2. **Collection (upstream).** The collector drops timed-out attempts from touch's `attempted` count. That inflates touch's rate, or empties it to `None`.

**The observation that tells them apart:** hold the attempt log fixed and compare it with the batches. Suppose the per-path `attempted` counts match the number of attempts started, but the report equals total confirmed ÷ total attempted (9/10, 91/102). Then the cause is aggregation. If touch's `attempted` is lower than the number of attempts started, the collector is dropping attempts. In this drill the counts were intact and the output was exactly the pooled fraction, so the cause is **aggregation**.

## Fix

`report.py`: the last line now returns the lower per-path rate. The validation, per-path totals and zero-attempt check are unchanged.

```python
return min(Fraction(ok, n) for ok, n in totals.values())
```

| Check | Starter | Fixed |
|---|---|---|
| `python3 check.py` (6 labelled cases + 3 invalid batches) | 3 of 6 wrong | passed |
| `test_report.py` (19 tests) | 10 failed | all passed |
| Whole repo (`python3 -m unittest`, 40 tests) | — | all passed |

`test_report.py` also checks that its own fixtures still tell the meanings apart. It catches each wrong version I tried:

| Wrong version | Tests failed (of 19) |
|---|---|
| Pooled rate | 10 |
| Minimum over individual batches | 5 |
| Higher path instead of lower | 10 |
| Float instead of exact Fraction | 4 |

Splitting or reordering the batches doesn't change the result. I checked all 6 orders of the split fixture and 500 random splits and shuffles (seeded).

## Handoff (3 sentences)

The starter release report pooled both paths into one rate, so a healthy keyboard path hid a failing touch path: it reported 9/10 for keyboard 9/9 plus touch 0/1, and 91/102 instead of 1/2 on public case 1, missing 3 of 6 public cases. The defect was located by noticing that every wrong output equalled total confirmed ÷ total attempted while the per-path counts were intact. That put the fault in aggregation rather than collection, and the split fixture then ruled out the per-batch-minimum alternative (which gives 0). The corrected number, 1/2 on touch, supports **holding** the release rather than clearing it, because the touch path isn't shown to be reliable, but it doesn't show the interface is broken, and the release decision stays with a human reviewer.

## Reflection: touch at 1 of 2 attempts

**The corrected report still can't tell a reviewer how much evidence lies behind the rate.** `Fraction(1, 2) == Fraction(500, 1000)`, so 2 attempts and 1,000 attempts produce the same report. A test in `KnownLimits` records this. Taking the lower of two rates also tends to pick whichever path has fewer attempts, because small samples swing the furthest.

Before changing the interface on a 50 % rate from two attempts, I'd want this alongside it:

- **The counts, not only the rate.** 1/2 has a 95 % interval of about 10 % to 90 % (Wilson), or about 1 % to 99 % (exact). It takes about 93 attempts to pin a 50 % rate to within ±10 points.
- **What the failed attempt actually was.** Was it a timeout, a submission with no confirmation, or a mismatched confirmation? Trace one synthetic timeout from the start of the attempt into the reported denominator. That would also verify the collector, which this drill takes on trust.
- **Whether the two paths are comparable.** Were the mix of accept, override and decline decisions and the task the same on both paths?
- **Distinct performers and devices.** Two attempts could come from one person on one device. Attempts aren't people, so these counts can't support the >200-distinct-people milestone either.

## Not verified

- I didn't open the ShortcutProbe paper, so its Table 1 figures (93.3 % average, 80.3 % worst group on Waterbirds) are as given in the challenge.
- I didn't test the Getai interface's reliability or how its collector handles timeouts. The tests cover only the reporting function.
- A batch that isn't a 3-item sequence fails during unpacking: a non-iterable raises `TypeError`, and a wrong-length tuple raises `ValueError`. The contract doesn't cover batch shape, so I left this alone.
