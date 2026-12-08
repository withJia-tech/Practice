ALIASES = {
    "priority_fit": "priority_fit",
    "supports_goal": "priority_fit",
    "low_energy": "low_energy",
    "scheduled": "scheduled",
}
SUPPORTED = {"priority_fit", "low_energy"}
def score(claims):
    if type(claims) is not list or any(
        type(c) is not str or not c or c != c.strip() for c in claims
    ):
        raise ValueError("expected a list of nonblank, trimmed claim IDs")
    units = [ALIASES.get(c, c) for c in claims]
    n = sum(c in SUPPORTED for c in units)
    d = len(units)
    return n, d, n / d if d else None
