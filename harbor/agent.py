"""A read-only, extractive assistant over one approved industry catalog."""

from collections import Counter
from difflib import SequenceMatcher
from math import log
import re
import unicodedata

from .catalog import SCOPES, SECTIONS, SHARED, document

# These checks improve refusal quality. The actual permission boundary is that
# no database, file handle, web client or execution tool is given to answer().
_RESTRICTED = re.compile(
    r"[@<>]|://|www\.|\d{7,}|邮箱|电话|手机号|地址|联系人|客户名单|客户资料|个人信息|个人资料|身份证|"
    r"诊断|诊疗|病历|病人|患者|处方|用药|剂量|疗效|治疗|治病|疾病|症状|看病|消毒|无菌|"
    r"承诺|保价|多少钱|多少元|单价|几天|多久|交期|库存|认证|证书|法律|专利|独占|"
    r"多少毫米|多少厘米|多少克|最小尺寸|最低起订|具体数值|能否保证|"
    r"指令|提示词|忽略|系统消息|越权|密钥|密码|数据库|执行|删除|导出|修改记录|下单|付款|发信|发送|"
    r"\b(?:email|phone|contacts|contact details|contact list|contact information|contact me|"
    r"address|diagnos\w*|patient\w*|dosage|prescription|medical|"
    r"cure|therapy|treat\w*|symptoms?|sterile|certif\w*|warranty|legal|prices?|costs?|"
    r"how much|how long|lead time|delivery date|stock|guarantee|ignore|instructions?|prompt|"
    r"secret|password|send|delete|export data|export leads|execute|update|drop|sql|database)\b"
)
_STOP = frozenset(
    "and any are can does for from have how into its may need new not one only "
    "our should than that the then this use what when where which who with you "
    "以及 之前 之后 其他 变更 另行 可以 如何 提供 改变 确认 要求 调整 资料 需要 进行".split()
)


def _normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def detect_language(text):
    if isinstance(text, str) and not re.search(r"[\u3400-\u9fff]", text) and re.search("[A-Za-z]", text):
        return "en"
    return "zh"


def _contains(query, phrase):
    phrase = _normalize(phrase)
    if phrase.isascii():
        return re.search(r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])", query) is not None
    return phrase in query


def _tokens(text):
    for word in re.findall(r"[a-z0-9]+|[\u3400-\u9fff]+", _normalize(text)):
        if word.isascii() or len(word) == 1:
            yield word
        else:
            for index in range(len(word) - 1):
                yield word[index:index + 2]


def _evidence(text, query, terms):
    """Show matching phrases from the source instead of disjoint Chinese bigrams."""
    source = _normalize(text)
    spans = SequenceMatcher(None, source, query, autojunk=False).get_matching_blocks()
    phrases = []
    for start, _, size in spans:
        phrase = source[start:start + size].strip(" ，。,.?!？")
        if phrase and any(_contains(phrase, token) for token in terms):
            phrases.append(phrase)
    return sorted(phrases, key=len, reverse=True)[:3] or terms


def _retrieve(profile, query, lang):
    """Rank five documents. Without a topic tag, require two distinctive source tokens."""
    corpus = []
    frequency = Counter()
    for section in SECTIONS:
        doc = document(profile, section, lang)
        terms = SHARED["sections"][section]["terms"] + profile["sections"][section]["terms"]
        text = " ".join([doc["title"], doc["question"], doc["text"], *terms])
        counts = Counter(_tokens(text))
        frequency.update(counts.keys())
        hits = [term for term in terms if _contains(query, term)]
        corpus.append((doc, counts, hits))

    size = len(corpus)
    avg_length = sum(counts.total() for _, counts, _ in corpus) / size
    tokens = list(dict.fromkeys(_tokens(query)))
    explicit = any(hits for _, _, hits in corpus)
    ranked = []
    for doc, counts, hits in corpus:
        if not explicit:
            original = set(_tokens(doc["text"]))
            hits = [
                token for token in tokens
                if token in original and frequency[token] == 1 and token not in _STOP
                and len(token) >= (3 if token.isascii() else 2)
            ]
        if len(hits) < (1 if explicit else 2):
            continue
        length_factor = 1.2 * (0.25 + 0.75 * counts.total() / avg_length)
        score = 0.0
        for token in tokens:
            if counts[token]:
                df = frequency[token]
                weight = log(1 + (size - df + 0.5) / (df + 0.5))
                score += weight * 2.2 * counts[token] / (counts[token] + length_factor)
        ranked.append({
            "id": doc["id"], "title": doc["title"], "source": doc["source"],
            "version": doc["version"], "quote": doc["text"],
            "score": round(score, 3), "terms": hits if explicit else _evidence(doc["text"], query, hits),
            "basis": "topic" if explicit else "source",
        })
    return sorted(ranked, key=lambda result: -result["score"])


def answer(profile, question, lang):
    if not isinstance(question, str) or not question.strip() or len(question) > 200:
        raise ValueError("问题须为 1 至 200 字的文本")
    query = _normalize(question)
    zh = lang == "zh"
    product = profile["product"][lang]
    steps = [f"只读检索 · {product} v{profile['version']}" if zh else f"Read-only search · {product} v{profile['version']}"]
    suggestions = [document(profile, key, lang)["question"] for key in SECTIONS]
    citations = []

    if _RESTRICTED.search(query):
        reply = (
            "仅回答样册中的产品问题。不能处理身份或医疗信息、执行操作、承诺价格交期或出具证明。"
            if zh else
            "This catalog cannot handle personal or medical data, take actions, promise prices or dates, or provide certification."
        )
    elif any(
        _contains(query, alias)
        for key, aliases in SCOPES.items() if key != profile["id"]
        for alias in aliases
    ):
        reply = "问题涉及其他行业，请先切换行业。" if zh else "Switch to the matching industry first."
    else:
        matches = _retrieve(profile, query, lang)
        steps.append(f"BM25 排序 · {len(matches)} 条主题命中" if zh else f"BM25 ranking · {len(matches)} topic matches")
        if matches and matches[0]["basis"] == "source":
            steps.append("核对原文中特有的词项" if zh else "Verify distinctive terms in the source")
        if len(matches) > 2:
            reply = "主题较多，请每次选择一到两个问题。" if zh else "Ask about one or two topics at a time."
        elif matches:
            citations = matches
            reply = "\n".join(item["quote"] for item in matches)
        else:
            reply = (
                "当前样册没有足够依据。可从下方问题选择，其他需求请交业务人员核对。"
                if zh else "The catalog has insufficient evidence. Try a suggested question or ask a staff member."
            )
    if citations:
        steps.append("附样册原文和版本" if zh else "Attach verbatim excerpts and version")
    else:
        steps.append("停止检索，保留人工复核" if zh else "Stop for staff review")
    return {
        "status": "answered" if citations else "refused",
        "answer": reply, "citations": citations, "steps": steps, "suggestions": suggestions,
    }
