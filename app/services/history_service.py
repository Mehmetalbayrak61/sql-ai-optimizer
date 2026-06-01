import json
import logging
import sqlite3
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path

from app.models.schemas import (
    AnalyzeQueryRequest,
    AnalyzeQueryResponse,
    QueryHistoryItem,
    QueryHistoryListItem,
    QueryIssue,
)


DATABASE_PATH = Path("data") / "history.db"
SQLITE_TIMEOUT_SECONDS = 1.0
logger = logging.getLogger(__name__)


class HistoryNotFoundError(LookupError):
    pass


class QueryHistoryService:
    def __init__(self, database_path: Path = DATABASE_PATH) -> None:
        self.database_path = database_path
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def save_analysis(self, request: AnalyzeQueryRequest, response: AnalyzeQueryResponse, user_id: str | None = None) -> int:
        logger.info("history save started")
        created_at = datetime.now(UTC).isoformat()
        issues_json = json.dumps([issue.model_dump(mode="json") for issue in response.issues])
        response_json = response.model_dump_json()

        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO query_history (
                    user_id,
                    sql_query,
                    performance_score,
                    estimated_gain_percent,
                    issues_json,
                    summary,
                    optimized_sql,
                    response_json,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    request.sql,
                    response.performance_score,
                    response.estimated_gain_percent,
                    issues_json,
                    response.summary,
                    response.optimized_sql,
                    response_json,
                    created_at,
                ),
            )
            connection.commit()
            history_id = int(cursor.lastrowid)
            logger.info("history save complete; history_id=%s", history_id)
            return history_id

    def list_history(self, limit: int = 30, user_id: str | None = None) -> list[QueryHistoryListItem]:
        query = """
            SELECT id, sql_query, performance_score, estimated_gain_percent, issues_json, summary, created_at
            FROM query_history
        """
        params: list[object] = []
        if user_id is not None:
            query += " WHERE user_id = ?"
            params.append(user_id)
        query += " ORDER BY datetime(created_at) DESC, id DESC LIMIT ?"
        params.append(limit)

        with self._connect() as connection:
            rows = connection.execute(query, params).fetchall()

        return [
            QueryHistoryListItem(
                id=row["id"],
                sql_query=row["sql_query"],
                performance_score=row["performance_score"],
                estimated_gain_percent=row["estimated_gain_percent"],
                issue_count=len(_load_issues(row["issues_json"])),
                summary=row["summary"],
                created_at=row["created_at"],
            )
            for row in rows
        ]

    def get_history_item(self, history_id: int, user_id: str | None = None) -> QueryHistoryItem:
        query = "SELECT * FROM query_history WHERE id = ?"
        params: list[object] = [history_id]
        if user_id is not None:
            query += " AND user_id = ?"
            params.append(user_id)

        with self._connect() as connection:
            row = connection.execute(query, params).fetchone()

        if row is None:
            raise HistoryNotFoundError(f"History item {history_id} was not found.")

        response = AnalyzeQueryResponse.model_validate_json(row["response_json"])
        response.history_id = row["id"]
        issues = _load_issues(row["issues_json"])
        return QueryHistoryItem(
            id=row["id"],
            sql_query=row["sql_query"],
            performance_score=row["performance_score"],
            estimated_gain_percent=row["estimated_gain_percent"],
            issues=issues,
            summary=row["summary"],
            optimized_sql=row["optimized_sql"],
            created_at=row["created_at"],
            response=response,
        )

    def delete_history_item(self, history_id: int, user_id: str | None = None) -> None:
        query = "DELETE FROM query_history WHERE id = ?"
        params: list[object] = [history_id]
        if user_id is not None:
            query += " AND user_id = ?"
            params.append(user_id)

        with self._connect() as connection:
            cursor = connection.execute(query, params)
            connection.commit()

        if cursor.rowcount == 0:
            raise HistoryNotFoundError(f"History item {history_id} was not found.")

    def _init_db(self) -> None:
        with self._connect() as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute("PRAGMA busy_timeout=1000")
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS query_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NULL,
                    sql_query TEXT NOT NULL,
                    performance_score INTEGER NOT NULL,
                    estimated_gain_percent REAL NULL,
                    issues_json TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    optimized_sql TEXT NULL,
                    response_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.execute("CREATE INDEX IF NOT EXISTS idx_query_history_created_at ON query_history(created_at DESC)")
            connection.execute("CREATE INDEX IF NOT EXISTS idx_query_history_user_created ON query_history(user_id, created_at DESC)")
            connection.commit()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=SQLITE_TIMEOUT_SECONDS)
        connection.row_factory = sqlite3.Row
        return connection


def _load_issues(raw: str) -> list[QueryIssue]:
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return []

    if not isinstance(payload, list):
        return []

    issues: list[QueryIssue] = []
    for item in payload:
        try:
            issues.append(QueryIssue.model_validate(item))
        except Exception:
            continue
    return issues


@lru_cache(maxsize=1)
def get_query_history_service() -> QueryHistoryService:
    return QueryHistoryService()
