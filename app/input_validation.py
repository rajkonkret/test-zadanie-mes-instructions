from __future__ import annotations

from re import compile

CONTROL_CHARS = compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def is_bounded_text(
    value: object,
    *,
    min_length: int = 1,
    max_length: int,
) -> bool:
    return (
        isinstance(value, str)
        and min_length <= len(value.strip()) <= max_length
        and CONTROL_CHARS.search(value) is None
    )


def is_password(value: object) -> bool:
    return (
        isinstance(value, str)
        and 12 <= len(value) <= 128
        and CONTROL_CHARS.search(value) is None
    )
