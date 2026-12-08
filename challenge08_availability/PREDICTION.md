# Prediction — written and committed before any code in this folder was run

## What `"feasible"` promises

For a valid proposal `[start, end)`:

1. **Coverage:** every instant `t` with `start ≤ t < end` is inside at least one
   confirmed clear interval `[a, b)`. That means every instant, not only the integer ones.
2. **No conflict:** no confirmed busy interval overlaps `[start, end)`. Touching an
   endpoint doesn't count as an overlap.

It promises nothing about data the adapter did not confirm: consent, freshness and
provider coverage are outside this drill.

## Two explanations for a false `"feasible"` at the adapter/API boundary

| | Explanation | Where the evidence is lost |
|---|---|---|
| **H1** | The **API discards a gap** that the adapter passed correctly. | Inside `covers`: for example, it reduces the intervals to their outer endpoints. |
| **H2** | The **adapter overclaims**: it emits clear intervals nobody confirmed, and the API then computes coverage correctly from false evidence. | Before the API: clear is inferred from missing busy events, a failed page is read as "no events", or fractional boundaries are rounded outward. |

## Distinguishing input

Call the API **directly** so no adapter is involved and H2 cannot act:

```
availability(10, 20, clear=[(10, 14), (15, 20)], busy=[])
```

The gap at minute 14 is present *in the API's own input*. If the API says
`"feasible"`, H1 holds (the API threw away the gap). If it says `"unknown"`,
the API keeps gaps, and any false `"feasible"` seen elsewhere must come from H2.

**Prediction for the starter:** `"feasible"`, so H1 is confirmed.
Trace: the input is valid and `busy` is empty, so there is no conflict.
`covers`: `min(10, 15) = 10 ≤ 10` and `max(14, 20) = 20 ≥ 20` → `True`.
Neither comparison reads the `14 → 15` boundary. Witness: minute 14 is in
neither `[10, 14)` nor `[15, 20)`.

**Control:** `clear=[(10, 20)]` → `"feasible"` (true positive).

## Second probe: does the reference fix keep the promise for *every instant*?

The reference fix checks the integer minutes `10..19` only. Input:

```
availability(10, 20, clear=[(10, 19.5)], busy=[])
```

The interval `[19.5, 20)` has no evidence, so the honest answer is `"unknown"`.

- **Starter, predicted `"unknown"`:** `max(b) = 19.5 < 20`.
- **Reference, predicted `"feasible"`, a false positive:** every integer minute `m`
  in `10..19` satisfies `10 ≤ m < 19.5`. This would mean the reference fixes H1
  but adds a new false `"feasible"` that the starter did not have.

The contract says times are integer minutes, so this input is outside the
contract. It matters because nothing in the API enforces that assumption. A
real adapter converting second-precision timestamps with `/ 60` would produce exactly this input.

## Predicted `check.py` result on the starter

`AssertionError: ('one minute missing', 'feasible', 'unknown')`. The brief gives
this result, and my trace above agrees. Case 1 passes first.

---

# Part 2: paged-provider prediction (written before the adapter test existed)

**Synthetic truth:** busy events `[(30,40), (60,70), (100,110), (130,140)]` in the
window `[0, 200)`. The provider returns them sorted by start, 2 per page. **Page 1
succeeds and page 2 raises.**

There are two adapters, and both feed the *shipped* API:

- **Naive adapter:** reads clear as the complement of whatever busy events it
  managed to read, and treats the failed page as "no more results".
- **Careful adapter:** confirms clear only up to the start of the last event it read
  (later pages hold events that start at or after it). It passes along the busy
  events it did read.

| Proposal | Truth | Naive (predicted) | Careful (predicted) |
|---|---|---|---|
| `[100, 110)`, busy on the failed page | conflict | **`feasible`**, a false positive the user sees as a green light | `unknown` |
| `[115, 125)`, free, beyond the horizon | feasible | `feasible` (right by luck) | `unknown` |
| `[45, 55)`, free, before the horizon | feasible | `feasible` | `feasible` |
| `[65, 75)`, busy on page 1 | conflict | `conflict` | `conflict` |

**Predicted lesson:** the `[100, 110)` false positive is H2. The starter,
reference and shipped APIs will **all** return `"feasible"` for it, because the
API's input is well-formed and internally consistent. No change to `covers` can
catch it.
