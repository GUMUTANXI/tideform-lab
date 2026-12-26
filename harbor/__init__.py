"""Six-industry local service. Host provides a SQLite connection and transaction."""

from . import crm
from .agent import answer, detect_language
from .catalog import LANGUAGES, PROFILES, SECTIONS, choice, directory, document, options, site

init = crm.init
__all__ = ["init", "run"]

_FIELDS = {
    "overview": {"limit", "offset", "record"},
    "ask": {"question", "lang"},
    "site": {"lang", "focus"},
    "inquire": {"lang", "market", "topic", "channel", "quantity", "consent", "request_id"},
    "advance": {"lead_id", "action"},
    "history": {"lead_id"},
}


def run(db, action: str, body: dict) -> dict:
    """Return JSON-ready results. Caller must restrict public access to site/inquire."""
    choice(action, _FIELDS, "操作")
    if not isinstance(body, dict) or body.keys() - _FIELDS[action] - {"industry"}:
        raise ValueError("请求含不支持的字段")
    default_industry = "jewelry" if "jewelry" in PROFILES else next(iter(PROFILES))
    industry = body.get("industry", default_industry if action == "overview" else None)
    profile = PROFILES[choice(industry, PROFILES, "行业")]
    if action == "overview":
        docs = [document(profile, key) for key in SECTIONS]
        return {
            "industry": industry, "industries": directory(),
            "docs": docs, "questions": [doc["question"] for doc in docs],
            "markets": options("markets"), "topics": options("topics"), "channels": options("channels"),
            "review": profile["review"], "rights": profile["rights"],
            **crm.queue(db, profile, body),
        }
    if action == "ask":
        question = body.get("question")
        lang = choice(body.get("lang", detect_language(question)), LANGUAGES, "语言")
        return answer(profile, question, lang)
    if action == "site":
        lang = choice(body.get("lang", "zh"), LANGUAGES, "语言")
        return site(profile, lang, body.get("focus", "sample"))
    if action == "inquire":
        return crm.inquire(db, profile, body)
    if action == "advance":
        return crm.advance(db, profile, body)
    if action == "history":
        return crm.history(db, profile, body)
    raise ValueError("操作无效")
