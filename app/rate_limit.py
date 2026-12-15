from __future__ import annotations

import time

from flask import jsonify, request
from sqlalchemy import text

from app.database import get_session
from app.models import RateLimitWindow


def consume(key: str, limit: int, window_seconds: int) -> tuple[bool, int]:
    if limit < 1 or window_seconds < 1:
        raise RuntimeError("Rate-limit configuration is invalid")
    now = int(time.time())
    session = get_session()
    result = session.execute(
        text(
            """
            INSERT INTO rate_limit_windows ("key", window_start, count)
            VALUES (:key, :now, 1)
            ON CONFLICT("key") DO UPDATE SET
                window_start = CASE
                    WHEN :now - rate_limit_windows.window_start >= :window_seconds
                    THEN :now
                    ELSE rate_limit_windows.window_start
                END,
                count = CASE
                    WHEN :now - rate_limit_windows.window_start >= :window_seconds
                    THEN 1
                    ELSE rate_limit_windows.count + 1
                END
            WHERE
                :now - rate_limit_windows.window_start >= :window_seconds
                OR rate_limit_windows.count < :limit
            RETURNING count, window_start
            """
        ),
        {
            "key": key,
            "now": now,
            "window_seconds": window_seconds,
            "limit": limit,
        },
    )
    updated = result.fetchone()
    session.commit()
    if updated is None:
        row = session.get(RateLimitWindow, key)
        retry_after = max(
            1,
            (row.window_start + window_seconds - now) if row is not None else 1,
        )
        return False, retry_after
    count, window_start = updated
    if count > limit:
        return False, max(1, window_start + window_seconds - now)
    return True, max(1, window_start + window_seconds - now)


def rate_limit_response(retry_after: int):
    response = jsonify({
        "error": {
            "code": "too_many_requests",
            "message": "Rate limit exceeded",
        }
    })
    response.status_code = 429
    response.headers["Retry-After"] = str(retry_after)
    return response


def client_ip() -> str:
    return (request.remote_addr or "unknown")[:45]
