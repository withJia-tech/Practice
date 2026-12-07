"""In-process feature API with a cache keyed by every input that can change the result.

Contract: a cached entry is valid only for the exact (image_id, version) pair that
produced it. `version` is assumed to identify the *complete* encoder configuration
(weights AND preprocessing). If preprocessing can change without a version bump,
this key is incomplete and the cache will serve stale features.
"""

SUPPORTED_IMAGES = frozenset({"cup", "book"})
SUPPORTED_VERSIONS = frozenset({"v1", "v2"})


def _error(status, code):
    return status, {"error": code}


class FeatureAPI:
    def __init__(self, encode):
        # Per-instance dict: no cache state is shared between API instances.
        self.encode, self.cache = encode, {}

    def get(self, image_id, version):
        # 1. Shape validation (400) runs before any lookup or encoder call.
        for value in (image_id, version):
            if not isinstance(value, str) or not value.strip():
                return _error(400, "invalid_request")
        # 2. Version before image (422 outranks 404). Exact match: no strip/lower.
        if version not in SUPPORTED_VERSIONS:
            return _error(422, "unknown_version")
        if image_id not in SUPPORTED_IMAGES:
            return _error(404, "unknown_image")

        key = (image_id, version)  # both dependencies that change the output
        cached = key in self.cache
        if not cached:
            try:
                # Store an immutable copy so callers can't reach cache state.
                features = tuple(self.encode(image_id, version))
            except RuntimeError:
                # Failures are never cached; the next request retries.
                return _error(503, "encoder_unavailable")
            self.cache[key] = features

        # Fresh list per response: mutating it cannot corrupt later responses.
        return 200, {"features": list(self.cache[key]), "cached": cached}
