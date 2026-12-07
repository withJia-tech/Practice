"""Deterministic session-level split for shopping-assistant cases.

Boundary: imported case metadata is validated here before any partitioning.
A human chooses `test_sessions` and freezes it before tuning; no model picks
the split and nothing is persisted.  Assumes session IDs correctly identify
related cases.  Empty partitions are allowed here; an actual evaluation must
separately require enough test data.

Python 3.10+, standard library only.
"""

from __future__ import annotations

Case = tuple[str, str]  # (case_id, session_id)


def _require_id(value: object, what: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{what} must be a nonblank string, got {value!r}")


def split_cases(rows: list[Case],
                test_sessions: set[str]) -> tuple[list[Case], list[Case]]:
    """Return (development, test).

    Every case whose session is in `test_sessions` goes to test; all other
    cases go to development.  Input order is preserved within each partition.
    Inputs are not modified.  Raises ValueError on malformed input or on a
    requested test session that does not occur in `rows`.
    """
    # --- validate rows ---------------------------------------------------
    if not isinstance(rows, list):
        raise ValueError(f"rows must be a list, got {type(rows).__name__}")
    seen_cases: set[str] = set()
    sessions: set[str] = set()
    for i, row in enumerate(rows):
        if not isinstance(row, tuple) or len(row) != 2:
            raise ValueError(f"rows[{i}] must be a (case_id, session_id) tuple")
        case_id, session_id = row
        _require_id(case_id, f"rows[{i}] case_id")
        _require_id(session_id, f"rows[{i}] session_id")
        if case_id in seen_cases:
            raise ValueError(f"duplicate case_id {case_id!r}")
        seen_cases.add(case_id)
        sessions.add(session_id)

    # --- validate test_sessions ------------------------------------------
    # frozenset is accepted too: a frozen membership list is the intended use.
    if not isinstance(test_sessions, (set, frozenset)):
        raise ValueError(
            f"test_sessions must be a set, got {type(test_sessions).__name__}")
    for s in test_sessions:
        _require_id(s, "test session")
    unknown = test_sessions - sessions
    if unknown:
        raise ValueError(f"unknown test sessions: {sorted(unknown)}")

    # --- partition (stable, single pass, new lists) -----------------------
    development: list[Case] = []
    test: list[Case] = []
    for row in rows:
        (test if row[1] in test_sessions else development).append(row)
    return development, test
