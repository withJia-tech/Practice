# Challenge 14 — first attempt (written before editing code)

## Invariant
A record's `decision` may change only when the verified `principal` equals the
record's *stored* `owner`. Nothing in `body` can change who is allowed to make
that change. Any non-200 response leaves every record exactly as it was.

## Two plausible causes of another user's decision changing
1. **Identity substitution.** The handler takes the actor from request data
   (`body["owner"]`) rather than from the verified principal, so Alice can name
   Bob and pass the ownership check.
2. **Mutate-then-deny.** The handler writes `record["decision"]` before (or
   regardless of) the ownership check, then returns 403. The status looks
   right, but the state is wrong.

## Prediction: one request and one state inspection that tell them apart
Request A: `alice -> {"id": "r2", "action": "accept", "owner": "bob"}`
Request B: `alice -> {"id": "r2", "action": "decline"}`   (no owner field)

| Cause                 | A status | A: r2 after | B status | B: r2 after |
|-----------------------|----------|-------------|----------|-------------|
| identity substitution | 200      | accept      | 403      | pending     |
| mutate-then-deny      | 403      | accept      | 403      | decline     |
| correct               | 403      | pending     | 403      | pending     |

Only the store inspection separates mutate-then-deny from a correct handler.
The status code alone can't, because both return 403.

Reading the starter, I predict cause 1: `actor = body.get("owner", principal)`.
Request A should return 200 and set r2 to "accept". Request B should be fine.
