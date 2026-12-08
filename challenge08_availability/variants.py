"""Frozen copies of the implementations compared in this drill.

`availability.py` holds the shipped version; these are kept so every probe
can be re-run against the starter and the brief's reference fix.
"""
from availability import availability as _shipped


def _make(covers):
    def availability(start, end, clear, busy):  # body identical to the starter
        if not (type(start) is type(end) is int and 0 <= start < end <= 1440):
            raise ValueError("invalid proposal")
        if any(a < end and start < b for a, b in busy):
            return "conflict"
        return "feasible" if covers(start, end, clear) else "unknown"
    return availability


def starter_covers(start, end, clear):          # verbatim from the brief
    return (bool(clear)
            and min(a for a, b in clear) <= start
            and max(b for a, b in clear) >= end)


def reference_covers(start, end, clear):        # verbatim from the brief
    for minute in range(start, end):
        if not any(a <= minute < b for a, b in clear):
            return False
    return True


starter = _make(starter_covers)
reference = _make(reference_covers)
shipped = _shipped
