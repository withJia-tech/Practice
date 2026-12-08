from carbon_api import estimate
base = dict(power_w=1000, duration_s=3600,
            pue=1, intensity_g_kwh=400)
assert estimate(base) == (
    200, {"energy_kwh": 1.0, "carbon_g": 400.0}
)
assert base["duration_s"] == 3600
for change, energy, carbon in [
    ({"duration_s": 1800}, .5, 200),
    ({"pue": 1.5}, 1.5, 600),
    ({"duration_s": 0}, 0, 0),
    ({"intensity_g_kwh": 0}, 1, 0),
]:
    assert estimate(base | change) == (
        200, {"energy_kwh": energy, "carbon_g": carbon}
    )
for body in [
    None, {},
    base | {"power_w": True},
    base | {"duration_s": -1},
    base | {"pue": .9},
    base | {"power_w": float("nan")},
    base | {"duration_s": "3600"},
    base | {"extra": 1},
    base | {"power_w": float("inf")},
]:
    assert estimate(body) == (400, {"error": "invalid_input"})
print("Public checks passed")
