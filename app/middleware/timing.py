"""Middleware mesurant la durée de traitement HTTP (journal + entête ``X-Process-Time``).

Utile pour le diagnostic en préproduction et pour corréler les logs avec la charge.
"""

import logging
import time
from typing import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger("apibank.request_timing")


class RequestTimingMiddleware(BaseHTTPMiddleware):
    """Encapsule chaque requête : temps écoulé entre entrée et réponse finale."""

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        duration = time.perf_counter() - start
        response.headers["X-Process-Time"] = f"{duration:.6f}s"
        logger.info(
            "%s %s -> %s in %.6fs",
            request.method,
            request.url.path,
            response.status_code,
            duration,
        )
        return response
