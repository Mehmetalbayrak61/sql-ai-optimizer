import asyncio
import logging

from fastapi import APIRouter, Depends

from app.models.schemas import AnalyzeQueryRequest, AnalyzeQueryResponse
from app.services.history_service import get_query_history_service
from app.services.query_analyzer import QueryAnalyzerService, get_query_analyzer_service

router = APIRouter(prefix="/queries", tags=["queries"])
logger = logging.getLogger(__name__)

ANALYSIS_TIMEOUT_SECONDS = 25.0
HISTORY_SAVE_TIMEOUT_SECONDS = 2.0


@router.post("/analyze", response_model=AnalyzeQueryResponse)
async def analyze_query(
    payload: AnalyzeQueryRequest,
    analyzer: QueryAnalyzerService = Depends(get_query_analyzer_service),
) -> AnalyzeQueryResponse:
    logger.info("request received; path=/queries/analyze sql_chars=%s has_plan=%s", len(payload.sql), bool(payload.execution_plan_xml))
    try:
        response = await asyncio.wait_for(analyzer.analyze(payload), timeout=ANALYSIS_TIMEOUT_SECONDS)
    except TimeoutError as exc:
        logger.warning("analysis timed out after %.1f seconds; returning rule-only fallback", ANALYSIS_TIMEOUT_SECONDS)
        response = analyzer.analyze_rules_only(
            payload,
            summary="Rule-engine SQL Server analysis completed. AI analysis was skipped because the request exceeded the response budget.",
        )
    except Exception:
        logger.exception("analysis failed unexpectedly; returning rule-only fallback")
        response = analyzer.analyze_rules_only(
            payload,
            summary="Rule-engine SQL Server analysis completed after the full analysis pipeline failed safely.",
        )

    asyncio.create_task(_save_history_safely(payload, response))
    logger.info("response returned; issues=%s history_save=scheduled", len(response.issues))
    return response


async def _save_history_safely(
    payload: AnalyzeQueryRequest,
    response: AnalyzeQueryResponse,
) -> None:
    logger.info("history persistence started")
    try:
        history_id = await asyncio.wait_for(
            asyncio.to_thread(_save_history_sync, payload, response),
            timeout=HISTORY_SAVE_TIMEOUT_SECONDS,
        )
        logger.info("history persistence completed; history_id=%s", history_id)
    except TimeoutError:
        logger.warning("history persistence skipped after %.2f seconds", HISTORY_SAVE_TIMEOUT_SECONDS)
    except Exception:
        logger.exception("history persistence failed; response was already returned")


def _save_history_sync(payload: AnalyzeQueryRequest, response: AnalyzeQueryResponse) -> int:
    history_service = get_query_history_service()
    return history_service.save_analysis(payload, response)
