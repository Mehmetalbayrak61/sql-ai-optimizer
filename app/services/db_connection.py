import logging
import re
import time
from contextlib import contextmanager
from typing import Generator

import pyodbc

from app.models.connection_schemas import ConnectionSettings

logger = logging.getLogger(__name__)

_ODBC_DRIVERS = [
    "ODBC Driver 18 for SQL Server",
    "ODBC Driver 17 for SQL Server",
    "ODBC Driver 13 for SQL Server",
    "SQL Server",
]

_SELECT_PATTERN = re.compile(
    r"^\s*(--[^\n]*\n\s*|/\*.*?\*/\s*)*\s*SELECT\b",
    re.IGNORECASE | re.DOTALL,
)

_FORBIDDEN_PATTERN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|TRUNCATE|ALTER|CREATE|EXEC|EXECUTE|GRANT|REVOKE|DENY|KILL|SHUTDOWN|BULK|OPENROWSET|OPENQUERY|xp_)\b",
    re.IGNORECASE,
)


class DBConnectionError(Exception):
    pass


class UnsafeQueryError(ValueError):
    pass


def _find_driver() -> str:
    available = pyodbc.drivers()
    for driver in _ODBC_DRIVERS:
        if driver in available:
            return driver
    if available:
        for d in available:
            if "sql server" in d.lower():
                return d
    raise DBConnectionError(
        f"SQL Server ODBC sürücüsü bulunamadı. Yüklü sürücüler: {available or 'yok'}. "
        "https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server adresinden ODBC Driver 17/18 for SQL Server kurun."
    )


def _build_connection_string(settings: ConnectionSettings) -> str:
    driver = _find_driver()
    server = settings.server
    if settings.port != 1433 and "," not in server and "\\" not in server:
        server = f"{server},{settings.port}"

    if settings.windows_auth:
        return f"DRIVER={{{driver}}};SERVER={server};DATABASE={settings.database};Trusted_Connection=yes;TrustServerCertificate=yes;"

    if not settings.username or not settings.password:
        raise DBConnectionError("Kullanıcı adı ve şifre giriniz veya Windows Authentication seçiniz.")

    return (
        f"DRIVER={{{driver}}};SERVER={server};DATABASE={settings.database};"
        f"UID={settings.username};PWD={settings.password};TrustServerCertificate=yes;"
    )


@contextmanager
def open_connection(settings: ConnectionSettings) -> Generator[pyodbc.Connection, None, None]:
    conn_str = _build_connection_string(settings)
    try:
        conn = pyodbc.connect(conn_str, timeout=settings.timeout)
        conn.autocommit = True
        try:
            yield conn
        finally:
            conn.close()
    except pyodbc.Error as exc:
        msg = str(exc)
        raise DBConnectionError(_friendly_error(msg)) from exc


def test_connection(settings: ConnectionSettings) -> tuple[bool, str, str | None]:
    try:
        with open_connection(settings) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT @@VERSION, DB_NAME()")
            row = cursor.fetchone()
            version_raw = row[0] if row else None
            db_name = row[1] if row else settings.database
            version = version_raw.split("\n")[0].strip() if version_raw else None
            return True, "Bağlantı başarılı.", version
    except DBConnectionError as exc:
        return False, str(exc), None


def execute_query(
    settings: ConnectionSettings,
    sql: str,
    max_rows: int = 500,
) -> tuple[list[str], list[list], bool, float]:
    _validate_query(sql)

    start = time.perf_counter()
    with open_connection(settings) as conn:
        cursor = conn.cursor()
        cursor.execute(sql)
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        all_rows = cursor.fetchmany(max_rows + 1)
        truncated = len(all_rows) > max_rows
        rows = [list(row) for row in all_rows[:max_rows]]
        elapsed_ms = (time.perf_counter() - start) * 1000

    return columns, rows, truncated, elapsed_ms


def _validate_query(sql: str) -> None:
    if not _SELECT_PATTERN.match(sql):
        raise UnsafeQueryError("Yalnızca SELECT sorguları çalıştırılabilir.")
    if _FORBIDDEN_PATTERN.search(sql):
        raise UnsafeQueryError("Sorgu güvenli olmayan bir ifade içeriyor (INSERT, UPDATE, DELETE, EXEC vb.).")


def _friendly_error(msg: str) -> str:
    msg_lower = msg.lower()
    if "login failed" in msg_lower or "18456" in msg:
        return "Giriş başarısız. Kullanıcı adı veya şifre hatalı."
    if "cannot open database" in msg_lower or "4060" in msg:
        return "Veritabanı bulunamadı veya erişim izni yok."
    if "network-related" in msg_lower or "server was not found" in msg_lower or "10060" in msg or "10061" in msg:
        return "Sunucuya bağlanılamıyor. Sunucu adını, portu ve güvenlik duvarını kontrol edin."
    if "timeout" in msg_lower:
        return "Bağlantı zaman aşımına uğradı. Sunucu adını ve ağ bağlantısını kontrol edin."
    if "ssl" in msg_lower or "certificate" in msg_lower:
        return "SSL sertifika hatası. Bağlantı ayarlarında TrustServerCertificate etkinleştirildi, tekrar deneyin."
    return f"Bağlantı hatası: {msg}"
