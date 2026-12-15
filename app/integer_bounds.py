from __future__ import annotations

SQLITE_INT_MIN = -(2**63)
SQLITE_INT_MAX = 2**63 - 1


def is_sqlite_integer(value: object) -> bool:
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and SQLITE_INT_MIN <= value <= SQLITE_INT_MAX
    )


def is_sqlite_nonnegative_integer(value: object) -> bool:
    return is_sqlite_integer(value) and value >= 0


def is_sqlite_id(value: object) -> bool:
    return is_sqlite_integer(value) and value > 0
