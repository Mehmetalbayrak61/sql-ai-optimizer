import asyncio
import logging

from fastapi import APIRouter, HTTPException, status

from app.models.connection_schemas import (
    ConnectionSettings,
    ConnectionTestResponse,
    ExecuteQueryRequest,
    ExecuteQueryResponse,
)
from app.services.db_connection import DBConnectionError, UnsafeQueryError, execute_query, test_connection

router = APIRouter(prefix="/connections", tags=["connections"])
logger = logging.getLogger(__name__)

_EXECUTE_TIMEOUT = 25.0


@router.post("/test", response_model=ConnectionTestResponse)
async def test_db_connection(settings: ConnectionSettings) -> ConnectionTestResponse:
    logger.info("connection test started; server=%s database=%s", settings.server, settings.database)
    try:
        success, message, version = await asyncio.to_thread(test_connection, settings)
        logger.info("connection test complete; success=%s", success)
        return ConnectionTestResponse(
            success=success,
            message=message,
            server_version=version,
            database=settings.database if success else None,
        )
    except Exception:
        logger.exception("connection test failed unexpectedly")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Bağlantı testi beklenmedik şekilde başarısız oldu.")


@router.post("/execute", response_model=ExecuteQueryResponse)
async def execute_db_query(request: ExecuteQueryRequest) -> ExecuteQueryResponse:
    logger.info("query execution started; server=%s database=%s", request.server, request.database)

    try:
        columns, rows, truncated, elapsed_ms = await asyncio.wait_for(
            asyncio.to_thread(execute_query, request, request.sql, request.max_rows),
            timeout=_EXECUTE_TIMEOUT,
        )
        logger.info("query execution complete; rows=%s truncated=%s elapsed_ms=%.1f", len(rows), truncated, elapsed_ms)
        return ExecuteQueryResponse(
            columns=columns,
            rows=rows,
            row_count=len(rows),
            truncated=truncated,
            elapsed_ms=elapsed_ms,
        )
    except TimeoutError:
        raise HTTPException(status_code=status.HTTP_408_REQUEST_TIMEOUT, detail=f"Sorgu {_EXECUTE_TIMEOUT:.0f} saniyede tamamlanamadı.")
    except UnsafeQueryError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except DBConnectionError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception:
        logger.exception("query execution failed unexpectedly")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Sorgu çalıştırma beklenmedik şekilde başarısız oldu.")
