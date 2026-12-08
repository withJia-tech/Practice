# Challenge 15: Can a failed call disappear from the bill?

## Before editing (written before any code was run)

**Invariant.** After every call to `invoke`, `spent` equals the sum of
`costs[i]` over every index already passed to `invoke`, whether that call
returned, timed out, or returned unusable output. That sum is ≤ `budget`.

**Two competing explanations for a misleading spending report**
- **A: accounting omission.** The timeout path `continue`s before
  `spent += cost`, so a timed-out call is never charged. The ledger
  under-reports, and the guard then lets through calls the budget cannot pay for.
- **B: faulty guard.** Every call is charged correctly, but the
  affordability guard is off by one or checked at the wrong moment, so
  one extra call gets through even when no call times out.

**Distinguishing check (prediction).** Run the same costs and budget twice,
once with a blank first answer and once with a timeout first:
- `run([2, 2], 3, [" ", "ok"])`: A predicts `(None, 2)`, calls `[0]` (correct).
  B predicts calls `[0, 1]` (overspend).
- `run([2, 2], 3, [TimeoutError(), "ok"])`: A predicts `('ok', 2)`, calls
  `[0, 1]`, so 4 credits are really used against a budget of 3 while only 2 are reported.

**My prediction:** A. The blank-answer run is correct, and the timeout run
overspends while under-reporting.

**Plausible counterexample to the invariant.** `invoke` raises a
non-timeout exception (for example `RuntimeError`). The contract says the
exception propagates, so the caller never receives `spent`. The credits are
consumed, but no report includes them. "Reported spend equals the sum of
invocations" therefore holds only on normal return. A second case is a
provider that bills a timed-out call differently from its listed cost
(variable billing), which this contract leaves out.

## Observations (Python 3.13.18)

| Check | Before (starter) | After (fix) |
|---|---|---|
| `[2,2]`, budget 3, `[" ", "ok"]` | `(None, 2)`, calls `[0]` | `(None, 2)`, calls `[0]` |
| `[2,2]`, budget 3, `[Timeout, "ok"]` | `('ok', 2)`, calls `[0, 1]`, **really used 4** | `(None, 2)`, calls `[0]` |
| Example `[2,3]`, budget 5 | `('Ask the user', 2)` | `('Ask the user', 2)` |
| `check_cascade.py` (15 public) | fails case 1: `(('ok', 2), [0, 1])` | 15 passed |
| `check_cascade_extra.py` (3 mine) | fails: `('late', 2)`, calls `[0,1,2]`, **really used 5 against a budget of 4** | 3 passed |

The prediction held: explanation A (accounting omission). Explanation B is ruled
out because the run with no timeouts was already correct.

**Fix (moves one line):** `spent += cost` now comes before `invoke(i)`, so
every attempt is charged before its outcome is known.

## Stretch: independently authored counterexamples
I designed these cases myself, but the reference solution was visible in the
prompt, so they do not meet "without consulting the solution" strictly.
They are in `check_cascade_extra.py`:
1. A timeout, then a blank answer, uses up the budget exactly. A cheaper third
   provider that would succeed must not be called. The starter called it and
   spent 5 against a budget of 4.
2. A `TimeoutError` subclass is recovered from and charged.
3. A truthy nonstring (`b"ok"`) is unusable but charged. The next answer
   (`"\tok\n"`) comes back unchanged with its whitespace.

## Handoff
1. **Failure:** the timeout path skipped `spent += cost`. Timed-out calls never reached the bill, so the guard let through calls the budget couldn't pay for.
2. **Evidence:** the starter returned `('ok', 2)` after calling `[0, 1]` (4 credits used, budget 3). My extra case showed 5 used against a budget of 4. After the one-line move, 15 public checks and 3 extra checks pass.
3. **Implication:** any reported total that only counts successes understates spend whenever calls fail. Verify the budget against the record of calls made, not the dispatcher's own total.
4. **Decision:** the local candidate meets this synthetic contract. **Hold for production.** This drill does not authorise a release.
5. **Uncertainty:** variable or late billing for timeouts, adapter-level retries, crash or restart mid-call, and concurrent calls are all unverified. When an exception propagates, the credits are consumed but never reported. No semantic quality is established.

## Reflection
If a timed-out provider's final charge were unknown, before allowing another
call I would need one of these: the provider's maximum possible charge for
that request, reserved in advance (worst-case reservation); a billing
confirmation or idempotency-keyed status for that call; or a documented policy
that timeouts bill zero or the listed cost. Without one of these, the safe
default is to reserve the worst case and stop when the remaining budget can't
cover it.
