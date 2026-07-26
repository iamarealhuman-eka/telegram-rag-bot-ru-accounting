"""
Модуль поиска в официальных источниках для вопросов по ПБУ.

После первичного RAG-запроса к локальной базе данных бот может
дополнительно искать актуальную информацию в интернете:
- КонсультантПлюс (consultant.ru)
- Официальный портал правовой информации (pravo.gov.ru)
- Контур.Норматив (normativ.kontur.ru)
- Гарант и другие правовые базы
"""

import logging
from typing import List, Tuple

logger = logging.getLogger(__name__)

# Ключевые слова для определения вопросов по ПБУ/бухучёту
# Используем простые подстроки (без \b) для корректной работы с кириллицей
PBU_KEYWORDS = (
    "пбу", "фсбу", "бухучёт", "бухгалтерск", "бухгалтерский учёт",
    "приказ минфин", "минфин рф", "консультант плюс",
    "актуальн", "редакци", "действующ", "утратил силу",
    "нормативн", "стандарт бухгалтер", "положение по бухгалтерскому"
)


def is_pbu_related_query(query: str) -> bool:
    """
    Определяет, относится ли запрос к теме ПБУ/бухучёта.
    
    Args:
        query: Текст запроса пользователя
        
    Returns:
        True если запрос связан с ПБУ
    """
    query_lower = query.lower().strip()
    for keyword in PBU_KEYWORDS:
        if keyword in query_lower:
            return True
    return False


def search_official_sources(query: str, max_results: int = 5) -> List[Tuple[str, str]]:
    """
    Ищет информацию в интернете по официальным источникам.
    
    Args:
        query: Поисковый запрос
        max_results: Максимальное количество результатов
        
    Returns:
        Список кортежей (заголовок/описание, URL)
    """
    results = []
    
    try:
        from duckduckgo_search import DDGS
        
        # Запрос для поиска в правовых базах (КонсультантПлюс, pravo.gov.ru и т.д.)
        search_query = f"{query} актуальная редакция КонсультантПлюс pravo.gov.ru"
        
        ddgs = DDGS()
        all_results = []
        for r in ddgs.text(search_query, max_results=max_results * 2):
            title = r.get("title", "")
            href = r.get("href", "")
            body = (r.get("body") or "")[:200]
            if href:
                entry = (f"{title} — {body}" if body else title, href)
                if _is_official_source(href):
                    results.append(entry)
                else:
                    all_results.append(entry)
        
        # Добавляем неофициальные, если не набрали max_results
        for entry in all_results:
            if len(results) >= max_results:
                break
            results.append(entry)
                    
    except ImportError:
        logger.warning("duckduckgo-search не установлен. Установите: pip install duckduckgo-search")
        return []
    except Exception as e:
        logger.error(f"Ошибка при поиске в интернете: {e}")
        return []
    
    return results[:max_results]


def _is_official_source(url: str) -> bool:
    """Проверяет, является ли URL официальным правовым источником."""
    official_domains = (
        "consultant.ru", "pravo.gov.ru", "normativ.kontur.ru",
        "garant.ru", "klerk.ru", "minfin.gov.ru"
    )
    url_lower = url.lower()
    return any(domain in url_lower for domain in official_domains)


def format_official_sources_section(search_results: List[Tuple[str, str]]) -> str:
    """
    Форматирует блок с ссылками на официальные источники.
    
    Args:
        search_results: Список (описание, URL)
        
    Returns:
        Отформатированная строка для добавления в ответ
    """
    if not search_results:
        return ""
    
    lines = [
        "",
        "🔗 **Для актуальной на текущую дату информации проверьте официальные источники:**",
        ""
    ]
    for i, (desc, url) in enumerate(search_results, 1):
        lines.append(f"{i}. {url}")
    
    lines.append("")
    lines.append("_Рекомендуемые базы: КонсультантПлюс, pravo.gov.ru, Контур.Норматив, Гарант_")
    return "\n".join(lines)
