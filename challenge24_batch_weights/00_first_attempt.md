# Challenge 24 — first attempt (written before editing weights.py)

## Invariant
For every request i, `weights(S)[i]` depends only on `S[i]`:
it equals `softmax(S[i])`, a row of non-negative numbers summing to 1,
in the same candidate order. No other row may enter its computation
— not as a normaliser, not as a max/shift, not through shared state.

## Two plausible causes of the unexpected weights
1. **Wrong axis.** Softmax is taken down columns (one perspective across
   requests) instead of across a row (perspectives within one request).
   This answers CLIP's *other* question: "which request best fits this
   perspective?" rather than "which perspective best fits this request?".
2. **Cross-request normaliser.** The axis is right but a batch-wide value
   (global max, global sum, cached state) leaks into each row.

## One experiment, with predictions under each cause
Run the starter on request A alone, `[[log 3, 0]]`, and on the transpose.
- Cause 1 predicts `[[1.0, 1.0]]` alone (each 1-element column softmaxes
  to 1, so the row sums to 2), and `starter(S) == transpose(rowsoftmax(transpose(S)))`.
- Cause 2 predicts `[[0.75, 0.25]]` alone (a single row has no
  neighbour to leak from), but a different A-row once B is added.

## How my own claim could be false
- If the single-request run returns `[[0.75, 0.25]]`, cause 1 is wrong.
- The invariant itself is wrong if Getai *intends* requests to compete
  for a shared budget per perspective (e.g. "only one request may take
  the energy slot"). Then column normalisation is the intended question
  and the contract, not the code, needs to change.
