import math
def estimate(body):
    fields = {"power_w", "duration_s", "pue", "intensity_g_kwh"}
    bad = (400, {"error": "invalid_input"})
    if type(body) is not dict or set(body) != fields:
        return bad
    try:
        if any(type(v) not in (int, float) or not math.isfinite(v)
               or v < 0 for v in body.values()):
            return bad
    except OverflowError:
        return bad
    if body["pue"] < 1:
        return bad
    energy = (
        body["power_w"] / 1000
        * (body["duration_s"] / 3600)
        * body["pue"]
    )
    carbon = energy * body["intensity_g_kwh"]
    if not math.isfinite(energy) or not math.isfinite(carbon):
        return bad
    return 200, {"energy_kwh": energy, "carbon_g": carbon}
