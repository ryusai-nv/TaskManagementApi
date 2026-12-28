import logging

from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, OperationalError


logger = logging.getLogger(__name__)


# EXCEPTION HANDLERS

async def integrity_error_handler(request: Request, exc: IntegrityError):
    logger.exception("Database integrity error on %s %s", request.method, request.url.path, exc_info=exc)

    return JSONResponse(status_code=409, content={"detail": "Database integrity constraint violated"})

async def operational_error_handler(request: Request, exc: OperationalError):
    logger.exception("Database operational error on %s %s", request.method, request.url.path, exc_info=exc)

    return JSONResponse(status_code=503, content={"detail": "Database service temporarily unavailable"})

async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path, exc_info=exc)

    return JSONResponse(status_code=500, content={"detail": "Internal server error"})