from feature_api import FeatureAPI
calls = []
def encode(image, version):
    calls.append((image, version))
    return [1 if image == "cup" else 2,
            10 if version == "v1" else 20]
api = FeatureAPI(encode)
assert api.get("cup", "v1") == (
    200, {"features": [1, 10], "cached": False})
assert api.get("cup", "v1") == (
    200, {"features": [1, 10], "cached": True})
assert calls == [("cup", "v1")]
assert api.get("cup", "v2") == (
    200, {"features": [1, 20], "cached": False})
assert api.get("book", "v1") == (
    200, {"features": [2, 10], "cached": False})
_, body = api.get("cup", "v1")
body["features"][0] = 999
assert api.get("cup", "v1")[1]["features"] == [1, 10]
assert len(calls) == 3
for image, version, status, error in [
    (None, "v1", 400, "invalid_request"),
    ("cup", " ", 400, "invalid_request"),
    ("cup", "v9", 422, "unknown_version"),
    ("missing", "v1", 404, "unknown_image"),
]:
    assert api.get(image, version) == (status, {"error": error})
assert len(calls) == 3
attempts = []
def flaky(image, version):
    attempts.append((image, version))
    if len(attempts) == 1:
        raise RuntimeError("temporary failure")
    return [7, 8]
retry = FeatureAPI(flaky)
assert retry.get("cup", "v1") == (
    503, {"error": "encoder_unavailable"})
assert retry.get("cup", "v1") == (
    200, {"features": [7, 8], "cached": False})
assert retry.get("cup", "v1")[1]["cached"] is True
assert len(attempts) == 2
assert FeatureAPI(encode).get("cup", "v1")[1]["cached"] is False
print("All cache contract checks passed.")
