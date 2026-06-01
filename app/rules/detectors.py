import re

from app.models.schemas import QueryIssue


WHERE_BOUNDARY_PATTERN = re.compile(
    r"\bwhere\b(?P<body>.*?)(?=\bgroup\s+by\b|\border\s+by\b|\bhaving\b|\boption\b|;|$)",
    re.IGNORECASE | re.DOTALL,
)


def detect_select_star(sql: str, lang: str = "en") -> list[QueryIssue]:
    select_list = _first_select_list(sql)
    if not select_list:
        return []

    if re.search(r"(^|,)\s*(?:\w+\.)?\*", select_list, re.IGNORECASE):
        if lang == "tr":
            return [QueryIssue(
                issue_type="select_star",
                severity="medium",
                confidence_score=0.95,
                message="Sorguda SELECT * veya tablo.* kullanımı tespit edildi.",
                recommendation="Gereksiz I/O, bellek kullanımı ve ağ trafiğini azaltmak için yalnızca ihtiyaç duyulan sütunları listeleyin.",
            )]
        return [QueryIssue(
            issue_type="select_star",
            severity="medium",
            confidence_score=0.95,
            message="SELECT * or table.* was detected in the projection.",
            recommendation="List only the columns required by the caller to reduce I/O, memory grants, and network transfer.",
        )]
    return []


def detect_year_in_where(sql: str, lang: str = "en") -> list[QueryIssue]:
    if _where_contains(sql, r"\byear\s*\("):
        if lang == "tr":
            return [QueryIssue(
                issue_type="year_function_in_where",
                severity="high",
                confidence_score=0.96,
                message="WHERE koşulunda YEAR() fonksiyonu kullanılmış; bu durum SQL Server'da tarih sorgularını sargable olmaktan çıkarır.",
                recommendation="Tarih aralığı olarak yeniden yazın: örneğin kolon >= '2024-01-01' AND kolon < '2025-01-01'.",
            )]
        return [QueryIssue(
            issue_type="year_function_in_where",
            severity="high",
            confidence_score=0.96,
            message="YEAR() was used in the WHERE clause, which can make date predicates non-sargable in SQL Server.",
            recommendation="Rewrite as a date range, for example column >= '2024-01-01' AND column < '2025-01-01'.",
        )]
    return []


def detect_nolock(sql: str, lang: str = "en") -> list[QueryIssue]:
    if re.search(r"\bwith\s*\(\s*nolock\s*\)|\bnolock\b", sql, re.IGNORECASE):
        if lang == "tr":
            return [QueryIssue(
                issue_type="nolock_hint",
                severity="medium",
                confidence_score=0.92,
                message="NOLOCK ipucu tespit edildi; kirli, eksik, mükerrer veya tutarsız satırlar döndürebilir.",
                recommendation="NOLOCK yerine READ COMMITTED SNAPSHOT, hedeflenmiş indeksleme veya sorgu optimizasyonu tercih edin.",
            )]
        return [QueryIssue(
            issue_type="nolock_hint",
            severity="medium",
            confidence_score=0.92,
            message="NOLOCK was detected, which can return dirty, missing, duplicated, or inconsistent rows.",
            recommendation="Prefer correct isolation semantics such as READ COMMITTED SNAPSHOT, targeted indexing, or query tuning instead of NOLOCK.",
        )]
    return []


def detect_cursor(sql: str, lang: str = "en") -> list[QueryIssue]:
    if re.search(r"\bcursor\b", sql, re.IGNORECASE):
        if lang == "tr":
            return [QueryIssue(
                issue_type="cursor_usage",
                severity="high",
                confidence_score=0.9,
                message="CURSOR kullanımı tespit edildi; genellikle satır satır işleme ve kötü ölçeklenebilirliğe yol açar.",
                recommendation="Cursor mantığını set-tabanlı T-SQL, pencere fonksiyonları, geçici tablolar veya toplu işlemlerle değiştirin.",
            )]
        return [QueryIssue(
            issue_type="cursor_usage",
            severity="high",
            confidence_score=0.9,
            message="CURSOR usage was detected, which often causes row-by-row processing and poor scalability.",
            recommendation="Replace cursor logic with set-based T-SQL, window functions, temporary tables, or batched operations where possible.",
        )]
    return []


def detect_cross_join(sql: str, lang: str = "en") -> list[QueryIssue]:
    if re.search(r"\bcross\s+join\b", sql, re.IGNORECASE):
        if lang == "tr":
            return [QueryIssue(
                issue_type="cross_join",
                severity="high",
                confidence_score=0.88,
                message="CROSS JOIN tespit edildi; büyük bir Kartezyen çarpım oluşturabilir.",
                recommendation="Kartezyen çarpımın kasıtlı olup olmadığını doğrulayın. Değilse eksik JOIN koşulunu ekleyin veya INNER JOIN kullanın.",
            )]
        return [QueryIssue(
            issue_type="cross_join",
            severity="high",
            confidence_score=0.88,
            message="CROSS JOIN was detected and may create a large Cartesian product.",
            recommendation="Verify the Cartesian product is intentional. If not, add the missing join predicate or use an INNER JOIN.",
        )]
    return []


def detect_like_leading_wildcard(sql: str, lang: str = "en") -> list[QueryIssue]:
    if re.search(r"\blike\s+N?'\s*%[^']*%[^']*'", sql, re.IGNORECASE):
        if lang == "tr":
            return [QueryIssue(
                issue_type="like_leading_wildcard",
                severity="high",
                confidence_score=0.94,
                message="Baş wildcard içeren LIKE kullanımı tespit edildi; SQL Server'da normal index seek'leri engeller.",
                recommendation="Mümkünse sonda wildcard kullanın, computed/search sütunu, full-text search veya başka bir arama indeksi stratejisi uygulayın.",
            )]
        return [QueryIssue(
            issue_type="like_leading_wildcard",
            severity="high",
            confidence_score=0.94,
            message="LIKE with a leading wildcard was detected, which prevents normal index seeks in SQL Server.",
            recommendation="Use a trailing-wildcard search when possible, a computed/search column, full-text search, or another search-specific index strategy.",
        )]
    return []


def detect_distinct_misuse(sql: str, lang: str = "en") -> list[QueryIssue]:
    if re.search(r"\bselect\s+distinct\b", sql, re.IGNORECASE):
        if lang == "tr":
            return [QueryIssue(
                issue_type="distinct_misuse",
                severity="medium",
                confidence_score=0.68,
                message="DISTINCT kullanımı tespit edildi; JOIN veya eksik filtreleme nedeniyle oluşan mükerrer satırları gizliyor olabilir.",
                recommendation="DISTINCT'in gerçekten gerekli olduğunu doğrulayın. Mükerrer JOIN'den kaynaklanıyorsa JOIN mantığını düzeltin.",
            )]
        return [QueryIssue(
            issue_type="distinct_misuse",
            severity="medium",
            confidence_score=0.68,
            message="DISTINCT was detected and may be masking duplicate rows caused by joins or incomplete predicates.",
            recommendation="Confirm DISTINCT is required. If it compensates for duplicate joins, fix the join logic or aggregate intentionally.",
        )]
    return []


def detect_order_by_without_top(sql: str, lang: str = "en") -> list[QueryIssue]:
    if re.search(r"\border\s+by\b", sql, re.IGNORECASE) and not re.search(
        r"\btop\s*\(?\s*\d+|\boffset\b|\bfetch\b", sql, re.IGNORECASE
    ):
        if lang == "tr":
            return [QueryIssue(
                issue_type="order_by_without_top",
                severity="low",
                confidence_score=0.72,
                message="TOP/OFFSET/FETCH olmadan ORDER BY kullanımı tespit edildi; tüm sonuç kümesi üzerinde pahalı bir sıralama yapılabilir.",
                recommendation="ORDER BY'ı yalnızca sıralı çıktı gerektiğinde kullanın. Sayfalama için TOP veya OFFSET/FETCH ile destekleyici indeksler ekleyin.",
            )]
        return [QueryIssue(
            issue_type="order_by_without_top",
            severity="low",
            confidence_score=0.72,
            message="ORDER BY without TOP/OFFSET/FETCH was detected and may force an expensive sort over the full result set.",
            recommendation="Keep ORDER BY only when the caller requires sorted output. For paging or previews, pair it with TOP or OFFSET/FETCH and supporting indexes.",
        )]
    return []


def detect_scalar_function_predicate(sql: str, lang: str = "en") -> list[QueryIssue]:
    where_body = _where_body(sql)
    if not where_body:
        return []

    function_pattern = re.compile(
        r"\b(abs|cast|ceiling|coalesce|convert|dateadd|datediff|datename|datepart|day|floor|format|isnull|left|len|lower|ltrim|month|nullif|replace|right|round|rtrim|substring|trim|upper)\s*\(",
        re.IGNORECASE,
    )
    udf_pattern = re.compile(r"\b\w+\.\w+\s*\(", re.IGNORECASE)
    if function_pattern.search(where_body) or udf_pattern.search(where_body):
        if lang == "tr":
            return [QueryIssue(
                issue_type="scalar_function_predicate",
                severity="high",
                confidence_score=0.89,
                message="WHERE koşulunda skalar fonksiyon kullanımı tespit edildi; index seek'leri engelleyebilir ve kardinalite tahminlerini bozabilir.",
                recommendation="Fonksiyonu indeksli sütun tarafından uzaklaştırın, aralık koşulları kullanın veya indeksli hesaplanmış sütun oluşturun.",
            )]
        return [QueryIssue(
            issue_type="scalar_function_predicate",
            severity="high",
            confidence_score=0.89,
            message="A scalar function was used in a predicate, which can prevent index seeks and distort cardinality estimates.",
            recommendation="Move the function away from the indexed column side, use range predicates, or consider a persisted computed column with an index.",
        )]
    return []


def _first_select_list(sql: str) -> str | None:
    match = re.search(r"\bselect\b(?P<body>.*?)(?=\bfrom\b)", sql, re.IGNORECASE | re.DOTALL)
    if not match:
        return None
    body = match.group("body")
    body = re.sub(r"^\s*top\s*\(?\s*\d+\s*\)?(?:\s+percent)?\s+", "", body, flags=re.IGNORECASE)
    body = re.sub(r"^\s*distinct\s+", "", body, flags=re.IGNORECASE)
    return body.strip()


def _where_body(sql: str) -> str:
    match = WHERE_BOUNDARY_PATTERN.search(sql)
    return match.group("body") if match else ""


def _where_contains(sql: str, pattern: str) -> bool:
    return bool(re.search(pattern, _where_body(sql), re.IGNORECASE | re.DOTALL))
