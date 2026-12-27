import logging

from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError


logger = logging.getLogger(__name__)


async def integrity_error_handler(
    request: Request,
    exc: IntegrityError
):
    logger.exception(
        "Database integrity error on %s %s",
        request.method,
        request.url.path
    )

    return JSONResponse(
        status_code=409,
        content={
            "detail": "Database integrity constraint violated"
        }
    )