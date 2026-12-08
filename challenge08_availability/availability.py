def covers(start, end, clear):
    return (bool(clear)
            and min(a for a, b in clear) <= start
            and max(b for a, b in clear) >= end)
def availability(start, end, clear, busy):
    if not (type(start) is type(end) is int and 0 <= start < end <= 1440):
        raise ValueError("invalid proposal")
    if any(a < end and start < b for a, b in busy):
        return "conflict"
    return "feasible" if covers(start, end, clear) else "unknown"
