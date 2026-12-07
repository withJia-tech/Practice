# Challenge 5 — Model-version cache isolation

Run: `python3 test_feature_api.py` → `All cache contract checks passed.`

## Reflection: resizing changes, weights don't — is the old entry still valid?
No. The encoder's output depends on the pixels it receives, so preprocessing is part
of the function being cached. The exercise assumes `version` names the *complete*
encoder configuration, so a resize change must ship as a new version (e.g. `v1` →
`v1.1`). If the team bumps versions only when weights change, the key `(image_id, version)`
becomes incomplete and old entries are served as if they were current: stale
features with `200 OK`, nothing to signal the error.

## Stretch: key by `image_id` only
First failing assertion: `api.get("cup", "v2") == (200, {"features": [1, 20], "cached": False})`.
It actually returns `(200, {"features": [1, 10], "cached": True})`.
What users see: after an upgrade, every image encoded before the upgrade keeps
returning old-model features. The response looks valid and is marked cached, so
nothing errors. Results come out quietly wrong, and how wrong depends on which images
happened to be requested before the rollout.

## Principle
A cache key must include every dependency that can change the result.
