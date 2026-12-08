# Challenge 17 — handoff (batch partial-write prevention)

1. **Failure:** `apply_batch` wrote each item to the store as soon as it was validated, so a later 400/404 left earlier writes in place (partial commit).
2. **Evidence:** starter → `400 {'a': 'accept', ...}` on `[a→accept, b→bad]` (status-only assert passes; state assert fails; see `evidence/starter_failure.txt`); also `400` with `a`,`b` both written on the invalid-last-item stretch case. Fix (stage in `pending`, single `store.update` after the loop) passes 9 public cases + recovery + stretch on Python 3.13.18.
3. **User implication:** a reviewer told "rejected" could still have had some commitments silently recorded as accept/decline — a decision they never confirmed as a batch.
4. **Decision:** local correction verified → merge the handler fix; **hold** production release pending integration evidence against the real store.
5. **Residual uncertainty:** authz scoping, concurrent writers (validate→commit gap: a record could be deleted/changed between check and `update`), crash-mid-commit durability, and `store` types whose `update` is not all-or-nothing — all untested; checks are synthetic and say nothing about adoption.
