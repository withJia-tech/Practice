# Challenge 23: One request, two decisions

Contract: `decision-input-v1` · Python 3.13.18 (the reference was verified on 3.12.16) · Base commit `bcb711f`

> **Scope disagreement, stated up front.** The challenge asks for "the smallest justified correction", and the reference changes only duplicate-key handling. My own test case found a second violation of the same contract clause ("invalid requests return 400"). Deeply nested JSON makes `json.loads` raise `RecursionError`. That is not a `ValueError`, so `handle` raises instead of returning 400. I fixed it as a separate, labelled change (three lines), not as part of the duplicate-key fix. If you want the reference-only diff, drop the `except RecursionError` block. The public checks still pass, and `check_decision_api_extra.py` fails on deep nesting.

## First attempt (written before editing)

1. **Invariant:** for any `body`, `handle` returns exactly one of 201, 400 or 503 and never raises. It returns 201 only if the raw text contains exactly one occurrence of each decoded name `proposal_id` and `choice`, and no other names, with valid values. In that case `len(decisions)` grows by exactly 1. In every other case `decisions` is unchanged.
2. **Competing explanations for "user chose decline, recorded accept":**
   - **A, the parser collapses evidence:** the body carried two `choice` fields. `json.loads` keeps the last one, so validation sees a clean, valid dict.
   - **B, a downstream mutation:** the body carried only `decline`, and something after decoding (the handler, a shared reference or storage) rewrote the value.
3. **Discriminating experiment:** decode the observed body with `object_pairs_hook=lambda p: p`, and send a clean single-`decline` body through `handle`.
   - If A is true: the pairs show both `decline` and `accept`, and the clean body records `decline`.
   - If B is true: the pairs show only `decline`, and the clean body *also* records `accept`.
4. **Counterexample to my invariant:** input nested deeply enough to blow Python's recursion limit. It is plausibly invalid, yet `json.loads` raises `RecursionError`, which `except ValueError` does not catch. The "never raises" clause would then fail even though state is unchanged.

## Observations

| Probe | Observed | Supports |
|---|---|---|
| raw pairs of the starter body | `[('proposal_id','p1'), ('choice','decline'), ('choice','accept')]` | A |
| default `json.loads` | `{'proposal_id':'p1','choice':'accept'}` | A |
| clean `decline` through starter `handle` | `201 [{'proposal_id':'p1','choice':'decline'}]` | A (B rejected) |
| `"["*100000 + "]"*100000` through starter | **uncaught `RecursionError`**, state `[]` | counterexample confirmed |
| `{"proposal_id":"​",...}` | 201, recorded | open question (see uncertainty) |

## Before and after

| | Starter (`decision_api_baseline.py`) | Fixed (`decision_api.py`) |
|---|---|---|
| `python3 decision_api.py` | `201 [{'proposal_id': 'p1', 'choice': 'accept'}]` | `400 []` |
| `check_decision_api.py` (public) | FAIL on the first duplicate | PASS |
| `check_decision_api_extra.py` (mine, 6 cases + disabled) | FAIL: `RecursionError` | PASS |

## Changes

1. `unique_fields` is passed as `object_pairs_hook`. It rejects a repeated decoded name before a dict exists, so the `o` spelling is caught too. This matches the reference.
2. `RecursionError` from the parser is converted to `ValueError`, which `handle` turns into 400. This is my addition.
3. `CONTRACT_VERSION = "decision-input-v1"` is recorded in the module.

## Local release and recovery

- **Before:** the starter recorded an ambiguous request (201). Under the hold rule, the endpoint was **held**.
- **Hold:** `enabled=False`. An ambiguous body got 503 and a valid body got 503. The stored mock state stayed `[{'proposal_id':'existing','choice':'decline'}]` both times.
- **Verify while held:** the public and extra checks both PASS.
- **Re-enable:** an ambiguous body got 400 with state unchanged. A valid `decline` got 201 and was appended once.

## Handoff

- **Failure:** a body with `"choice":"decline","choice":"accept"` was recorded as `accept` with 201.
- **Evidence:** the raw pairs show both values, the default `json.loads` keeps the last one, and a clean `decline` records correctly. So the cause is the parser, not storage.
- **Implication:** dict-level validation cannot see ambiguity. Any duplicated or escape-disguised field could override a human's choice.
- **Decision:** reject duplicate decoded names with `object_pairs_hook`, and map parser `RecursionError` to 400. The endpoint was held, verified and re-enabled locally. Production readiness has not been assessed.
- **Remaining uncertainty:** whether a zero-width or other invisible `proposal_id` counts as "blank". Also out of scope: upstream proxies or parsers that resolve duplicates differently, body size limits, and identity, consent, retries, concurrency and durability.

## Reflection

A Python `dict` is the *output* of a lossy step. `json.loads` resolves `{"choice":"decline","choice":"accept"}` to one key, and the resolution policy (last one wins) is a parser detail, not something the user said. By the time `decode` checks `set(obj)` and the allowed values, every check is true: the right fields are there and `accept` is allowed. The defect is not in any one value. It is in the relationship between the raw text and the value that survived: two decisions arrived, and the code quietly picked one. Other components (a gateway, a logger, a client library) may resolve the same bytes to `decline`. Then different layers disagree about what the human chose while each layer's validation passes. Validation has to run where the ambiguity is still visible, on the decoded key/value pairs, or the system ends up "structured" but not "correct". This is the same gap Geng et al. found between schema-conformant output and correct output.
