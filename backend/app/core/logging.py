"""Structured-ish logging to stdout with request correlation. Never logs bodies/tokens."""
import logging
import sys
import time
import uuid

from fastapi import FastAPI, Request


def configure_logging(level: str) -> None:
    logging.basicConfig(
        level=level.upper(),
        stream=sys.stdout,
        format="%(asctime)s level=%(levelname)s logger=%(name)s %(message)s",
        force=True,
    )


def add_request_logging(app: FastAPI) -> None:
    log = logging.getLogger("app.request")

    @app.middleware("http")
    async def _log(request: Request, call_next):
        rid = request.headers.get("x-request-id") or uuid.uuid4().hex[:12]
        start = time.perf_counter()
        response = await call_next(request)
        ms = (time.perf_counter() - start) * 1000
        response.headers["X-Request-ID"] = rid
        log.info(
            "request_id=%s method=%s path=%s status=%s duration_ms=%.1f",
            rid, request.method, request.url.path, response.status_code, ms,
        )
        return response
