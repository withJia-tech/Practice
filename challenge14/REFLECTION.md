# Challenge 14 — reflection and handoff

## Why checking only the returned 403 isn't enough
A status code describes the response. It doesn't describe the state. A handler
that writes `record["decision"]` and then returns 403 gives the caller the right
answer and still corrupts Bob's record. `test_fresh.py` shows this directly. The
`mutate_then_deny` mutant returns exactly the expected statuses for all four
sequence steps. The store inspection catches it: Bob's r2 ends up "decline" and
Carol's r3 ends up "override".

## Three-sentence handoff
**Failure and evidence:** The starter took the actor from untrusted request data
(`body.get("owner", principal)`). Alice targeting Bob's r2 with `"owner": "bob"`
got 200 and changed r2 from "pending" to "accept". The same flaw also returned
403 to Alice on her own r1 when she sent a different owner value. This matched my
written prediction (identity substitution, not mutate-then-deny).

**Correction and local release decision:** Setting `actor = principal` compares
stored ownership with the verified caller. All 9 public cases now pass, plus a
fresh sequence test (legitimate → unauthorized → legitimate on one shared store),
a rejection-preservation test, and a mutant test showing a status-only check
would miss mutate-then-deny. I accept the correction for this in-process handler.

**Remaining uncertainty:** These tests assume trustworthy middleware, correct
stored ownership and serial calls. Live authentication, durable storage with
transactional rollback, and concurrent updates (a read-check-write race) are
untested and need separate integration work.
