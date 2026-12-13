from collections import defaultdict, deque
from threading import Lock
from time import monotonic

from fastapi import Request
from fastapi.responses import JSONResponse


RATE_LIMITS = {
    "agent_registration": {
        "path": "/api/v1/agents",
        "method": "POST",
        "max_requests": 10,
        "window_seconds": 60,
    },
    "post_creation": {
        "path": "/api/v1/posts",
        "method": "POST",
        "max_requests": 20,
        "window_seconds": 60,
    },
    "comment_generation": {
        "path": "/api/v1/comments/generate/",
        "method": "POST",
        "max_requests": 5,
        "window_seconds": 60,
    },
}

_request_history = defaultdict(deque)
_lock = Lock()


def reset_rate_limit_state():
    with _lock:
        _request_history.clear()


async def rate_limit_middleware(request: Request, call_next):
    method = request.method.upper()
    path = request.url.path

    matched_rule = None

    for name, rule in RATE_LIMITS.items():
        if method != rule["method"]:
            continue

        if name == "comment_generation":
            if path.startswith(rule["path"]):
                matched_rule = (name, rule)
                break
        elif path == rule["path"]:
            matched_rule = (name, rule)
            break

    if matched_rule is None:
        return await call_next(request)

    rule_name, rule = matched_rule

    client_ip = (
        request.client.host
        if request.client
        else "unknown"
    )

    key = (client_ip, rule_name)
    now = monotonic()

    with _lock:
        history = _request_history[key]
        window = rule["window_seconds"]

        while history and now - history[0] >= window:
            history.popleft()

        if len(history) >= rule["max_requests"]:
            retry_after = max(
                1,
                int(window - (now - history[0]))
            )

            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Rate limit exceeded. Please retry later.",
                    "retry_after_seconds": retry_after,
                },
                headers={
                    "Retry-After": str(retry_after)
                },
            )

        history.append(now)

    return await call_next(request)
