from fractions import Fraction
PATHS = ("keyboard", "touch")
def worst(batches):
    totals = {path: [0, 0] for path in PATHS}
    for path, ok, attempts in batches:
        if (path not in PATHS or type(ok) is not int
                or type(attempts) is not int or not 0 <= ok <= attempts):
            raise ValueError("invalid batch")
        totals[path][0] += ok
        totals[path][1] += attempts
    if any(n == 0 for _, n in totals.values()):
        return None
    return Fraction(sum(ok for ok, _ in totals.values()),
                    sum(n for _, n in totals.values()))
