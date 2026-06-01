import asyncio
import logging

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.models.schemas import ExecutionPlanAnalysis
from app.services.execution_plan_analyzer import (
    ExecutionPlanParseError,
    MAX_SQLPLAN_BYTES,
    PARSER_TIMEOUT_SECONDS,
    get_execution_plan_analyzer,
)

router = APIRouter(prefix="/execution-plans", tags=["execution-plans"])
logger = logging.getLogger(__name__)


@router.post("/analyze", response_model=ExecutionPlanAnalysis)
async def analyze_execution_plan(file: UploadFile = File(...)) -> ExecutionPlanAnalysis:
    logger.info("sqlplan upload request started; filename=%s", file.filename)
    if not file.filename or not file.filename.lower().endswith(".sqlplan"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Upload a SQL Server execution plan with the .sqlplan extension.",
        )

    try:
        content = await asyncio.wait_for(file.read(MAX_SQLPLAN_BYTES + 1), timeout=PARSER_TIMEOUT_SECONDS)
    except TimeoutError as exc:
        logger.warning("sqlplan upload read timed out; filename=%s", file.filename)
        raise HTTPException(
            status_code=status.HTTP_408_REQUEST_TIMEOUT,
            detail="Execution plan upload timed out while reading the file.",
        ) from exc

    analyzer = get_execution_plan_analyzer()

    try:
        result = await asyncio.wait_for(
            asyncio.to_thread(analyzer.analyze_xml, content),
            timeout=PARSER_TIMEOUT_SECONDS,
        )
        logger.info("sqlplan upload request completed; filename=%s issues=%s", file.filename, len(result.issues))
        return result
    except TimeoutError as exc:
        logger.warning("sqlplan parser timed out; filename=%s", file.filename)
        raise HTTPException(
            status_code=status.HTTP_408_REQUEST_TIMEOUT,
            detail=f"Execution plan parsing exceeded {PARSER_TIMEOUT_SECONDS} seconds.",
        ) from exc
    except ExecutionPlanParseError as exc:
        logger.warning("sqlplan parser returned parse error; filename=%s error=%s", file.filename, exc)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("sqlplan parser failed unexpectedly; filename=%s", file.filename)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Execution plan could not be analyzed safely: {exc}",
        ) from exc
