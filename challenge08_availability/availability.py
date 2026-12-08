def covers(start, end, clear):
    """True only if the clear intervals jointly cover every instant of [start, end).

    Sweep from `start` in order of interval start. The cursor advances only
    through an interval that begins at or before already-evidenced ground, so
    [start, cursor) is always fully evidenced: a gap can never be skipped,
    whatever the input order, duplication, or endpoint type. Comparisons are
    written so that an uncomparable value (e.g. NaN) counts as "not covered".
    """
    cursor = start
    for a, b in sorted(clear, key=lambda interval: interval[0]):
        if not a <= cursor:        # nothing later starts earlier: real gap
            return False
        if b > cursor:
            cursor = b
            if cursor >= end:
                return True
    return False
def availability(start, end, clear, busy):
    if not (type(start) is type(end) is int and 0 <= start < end <= 1440):
        raise ValueError("invalid proposal")
    if any(a < end and start < b for a, b in busy):
        return "conflict"
    return "feasible" if covers(start, end, clear) else "unknown"
