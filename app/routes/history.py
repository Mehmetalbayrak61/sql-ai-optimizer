import asyncio
import logging

from fastapi import APIRouter, HTTPException, status

from app.models.schemas import QueryHistoryItem, QueryHistoryListItem
from app.services.history_service import (
    HistoryNotFoundError,
    get_query_history_service,
)

router = APIRouter(prefix="/history", tags=["history"])
logger = logging.getLogger(__name__)
HISTORY_READ_TIMEOUT_SECONDS = 1.0


@router.get("", response_model=list[QueryHistoryListItem])
async def list_history() -> list[QueryHistoryListItem]:
    try:
        return await asyncio.wait_for(
            asyncio.to_thread(_list_history_sync),
            timeout=HISTORY_READ_TIMEOUT_SECONDS,
        )
    except Exception:
        logger.exception("history list failed; returning empty fallback")
        return []


@router.get("/{history_id}", response_model=QueryHistoryItem)
async def get_history_item(history_id: int) -> QueryHistoryItem:
    try:
        return await asyncio.wait_for(
            asyncio.to_thread(_get_history_item_sync, history_id),
            timeout=HISTORY_READ_TIMEOUT_SECONDS,
        )
    except HistoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except TimeoutError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="History storage timed out.") from exc
    except Exception as exc:
        logger.exception("history item load failed")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="History storage is temporarily unavailable.") from exc


@router.delete("/{history_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_history_item(history_id: int) -> None:
    try:
        await asyncio.wait_for(
            asyncio.to_thread(_delete_history_item_sync, history_id),
            timeout=HISTORY_READ_TIMEOUT_SECONDS,
        )
    except HistoryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except TimeoutError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="History storage timed out.") from exc
    except Exception as exc:
        logger.exception("history delete failed")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="History storage is temporarily unavailable.") from exc


def _list_history_sync() -> list[QueryHistoryListItem]:
    return get_query_history_service().list_history()


def _get_history_item_sync(history_id: int) -> QueryHistoryItem:
    return get_query_history_service().get_history_item(history_id)


def _delete_history_item_sync(history_id: int) -> None:
    get_query_history_service().delete_history_item(history_id)
