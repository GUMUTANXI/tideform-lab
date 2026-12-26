"""Blind judging rehearsal using fixed local, synthetic data only."""

from copy import deepcopy
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
import re

__all__ = ["overview", "payload", "edition_preview"]

_COLUMNS = ("original", "craft", "use", "material", "process")


def _check(condition, message):
    if not condition:
        raise ValueError(message)


def _text(value):
    return (
        isinstance(value, str) and value.strip() == value and value.isprintable()
        and 1 <= len(value) <= 180 and not re.search(r"@|://|[<>]|www\.", value, re.I)
    )


def _number(value, lower, upper):
    return type(value) is int and lower <= value <= upper


def _unique(pairs):
    values = dict(pairs)
    _check(len(pairs) == len(values), "检测到重复字段或重复评分卡")
    return values


def _load():
    event = json.loads(Path(__file__).with_name("event.json").read_text("utf-8"), object_pairs_hook=_unique)
    entries = json.loads(Path(__file__).with_name("entries.json").read_text("utf-8"), object_pairs_hook=_unique)
    return event, entries


def _validate(event, entries):
    _check(event["mode"] == "local_demo", "仅可使用本地模拟数据")
    _check(_text(event["title"]) and _text(event["notice"])
           and "不可商用" in event["notice"] and "合成" in event["notice"], "缺少演示说明")
    _check([row["id"] for row in event["criteria"]] == list(_COLUMNS), "评分列与卡片不一致")
    _check(all(_text(row["name"]) for row in event["criteria"]), "评分维度缺少名称")
    weights = [row["weight"] for row in event["criteria"]]
    _check(all(_number(n, 1, 100) for n in weights) and sum(weights) == 100, "评分权重合计须为一百")
    rules = event["rules"]
    for name, limit in (("minimum_score", 100), ("minimum_craft", 10), ("total_spread", 100), ("criterion_spread", 10)):
        _check(_number(rules[name], 1, limit), "评分门槛或分差阈值无效")
    panel = set(event["panel"])
    reviewers = set(event["reviewers"])
    _check(len(panel) == len(event["panel"]) >= 3, "评委数量不足或重复")
    _check(len(reviewers) == len(event["reviewers"]) >= 2, "复核岗位数量不足或重复")
    _check(panel.isdisjoint(reviewers), "评委与复核人员须分开")
    tracks = {track["id"] for track in event["tracks"]}
    _check(len(tracks) == len(event["tracks"]) and tracks, "赛道代号重复或缺失")
    _check(all(_text(row["id"]) and _text(row["name"]) and _text(row["brief"])
               for row in event["tracks"]), "赛道信息不完整")
    _check(all(_number(row["edition"], 1, 999) for row in event["tracks"]), "模拟限量上限无效")
    seen, samples = set(), set()
    for row in entries:
        _check(row["track"] in tracks, "未知赛道")
        _check(re.fullmatch("[A-Z][0-9]{2,5}", row["id"]) and row["id"] not in seen, "作品代号重复或无效")
        _check(re.fullmatch("v[1-9][0-9]{0,3}", row["revision"]), "作品版本无效")
        _check(_text(row["title"]) and _text(row["concept"]), "缺少作品标题或概念说明")
        _check(row["appeal"]["state"] in ("none", "pending", "rejected", "upheld"), "申诉状态无效")
        code = row["sample"]["id"]
        _check(_text(code) and code not in samples, "样品记录重复或无效")
        seen.add(row["id"])
        samples.add(code)


def _cleared(row):
    rights = row.get("rights")
    return (
        isinstance(rights, dict) and _text(rights.get("source")) and _text(rights.get("ai_note"))
        and rights.get("revision") == row["revision"] and rights.get("reviewed") is True
        and rights.get("scope") == ["design"] and rights.get("commercial") is False
    )


def _cards(event, row):
    cards = row["cards"]
    conflicts = set(row["conflicts"])
    _check(isinstance(cards, dict) and len(cards) == 3, "每件作品须有三张独立评分卡")
    _check(conflicts.issubset(event["panel"]), "回避记录含未知评委")
    _check(set(cards).issubset(event["panel"]) and conflicts.isdisjoint(cards), "评委未登记或应当回避")
    for card in cards.values():
        _check(isinstance(card, list) and len(card) == len(_COLUMNS), "评分卡缺项")
        _check(all(_number(n, 0, 10) for n in card), "单项分须为零至十的整数")
    return cards


def _resolved(event, record):
    return (
        isinstance(record, dict) and record.get("reviewer") in event["reviewers"]
        and _text(record.get("note"))
    )


def _correction(event, row, cards):
    appeal = row["appeal"]
    state = appeal["state"]
    if state in ("upheld", "rejected"):
        _check(_resolved(event, appeal), "申诉结论缺独立复核记录")
        _check(appeal["reviewer"] != row.get("spread_review", {}).get("reviewer"), "申诉和分差复核须分岗")
    if state != "upheld":
        _check("correction" not in appeal, "申诉未经支持，不能改分")
        return cards

    change = appeal["correction"]
    judge, criterion = change["judge"], change["criterion"]
    _check(judge in cards and criterion in _COLUMNS, "更正对象无效")
    index = _COLUMNS.index(criterion)
    before, after = change["before"], change["after"]
    _check(_number(before, 0, 10) and before == cards[judge][index], "更正前分数与原卡不符")
    _check(_number(after, 0, 10) and before != after, "更正后分数无效")
    updated = deepcopy(cards)
    updated[judge][index] = after
    sealed = row.get("sealed_card", {})
    _check(sealed.get("judge") == judge and sealed.get("revision") == row["revision"],
           "更正缺少同版本留存卡")
    scores = sealed.get("scores")
    _check(scores == updated[judge] and all(type(n) is int for n in scores),
           "更正后与留存卡不一致")
    return updated


def _totals(event, cards):
    # Keep integer tenths for each judge. Never rank rounded display scores.
    weights = [criterion["weight"] for criterion in event["criteria"]]
    totals = [sum(w * n for w, n in zip(weights, card, strict=True)) for card in cards.values()]
    dimensions = list(zip(*cards.values(), strict=True))
    rules = event["rules"]
    spread = (
        max(totals) - min(totals) >= rules["total_spread"] * 10
        or any(max(item) - min(item) >= rules["criterion_spread"] for item in dimensions)
    )
    key = (sum(totals), sum(dimensions[1]), sum(dimensions[0]))
    displayed = float((Decimal(key[0]) / 30).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
    return key, displayed, spread


def _status(result, status, reason):
    result.update(status=status, reason=reason)
    return result


def _assess(event, row, track):
    result = {
        "id": row["id"], "track": track["id"], "track_name": track["name"],
        "title": row["title"], "revision": row["revision"], "score": None,
        "original_score": None, "rank": None, "eligible": False, "edition": 0,
        "appeal": row["appeal"]["state"], "spread": False,
    }
    if not _cleared(row):
        if result["appeal"] == "pending":
            return _status(result, "待复核", "材料资格仍在申诉，暂停本赛道定奖。")
        return _status(result, "材料待补", "来源、版本、生成说明或非商用范围未通过核对。")
    if row.get("cards_revision") != row["revision"]:
        return _status(result, "待复核", "评分卡与作品版号不一致，暂停本赛道定奖。")
    cards = _cards(event, row)
    _, result["original_score"], raw_spread = _totals(event, cards)
    key, result["score"], spread = _totals(event, _correction(event, row, cards))
    result["spread"] = raw_spread or spread
    if result["spread"] and not _resolved(event, row.get("spread_review")):
        return _status(result, "待复核", "分差达到复核阈值，暂停本赛道定奖。")
    if result["appeal"] == "pending":
        return _status(result, "待复核", "申诉未结，暂停本赛道定奖。")
    rules = event["rules"]
    if key[0] < rules["minimum_score"] * 30 or key[1] < rules["minimum_craft"] * 3:
        return _status(result, "未达门槛", "总分或工艺均分未达到候选条件。")
    craft = row["craft"]
    if craft.get("revision") != row["revision"]:
        return _status(result, "工艺待改", "工艺复核版本与当前作品不一致。")
    if not _text(craft.get("note")):
        return _status(result, "工艺待改", "补齐同版本工艺师复核说明。")
    if craft.get("initial") not in ("pass", "revise") or craft.get("human") != "pass":
        return _status(result, "工艺待改", craft["note"])
    initial = craft.get("initial_revision", "")
    if not re.fullmatch("v[1-9][0-9]{0,3}", initial):
        return _status(result, "工艺待改", "请记录工艺初判版本。")
    if craft["initial"] == "revise" and int(initial[1:]) >= int(row["revision"][1:]):
        return _status(result, "工艺待改", "初判要求修订，须提交更新版本供工艺师复核。")
    if craft["initial"] == "pass" and initial != row["revision"]:
        return _status(result, "工艺待改", "初判通过的版本与当前作品不一致。")
    sample = row["sample"]
    if sample.get("revision") != row["revision"]:
        return _status(result, "待签样", "签样版本与当前作品不一致。")
    if not _text(sample.get("note")):
        return _status(result, "待签样", "补齐同版本样件确认说明。")
    if sample.get("decision") != "pass":
        return _status(result, "待签样", sample["note"])
    result["_order"] = key
    return _status(result, "候补", "通过材料、评分、工艺与签样核对，按赛道顺位候补。")


def _rank(track, rows):
    candidates = sorted((row for row in rows if "_order" in row), key=lambda row: row["_order"], reverse=True)
    frozen = any(row["status"] == "待复核" for row in rows)
    tied = len(candidates) >= 2 and candidates[0]["_order"] == candidates[1]["_order"]
    if frozen or tied:
        reason = "待同赛道复核完成后重排。" if frozen else "首位同分且两项比较仍相同，转独立盲评加审。"
        for row in candidates:
            _status(row, "暂缓定奖", reason)
    else:
        previous = None
        position = 0
        for index, row in enumerate(candidates, 1):
            if row["_order"] != previous:
                position = index
                previous = row["_order"]
            row["rank"] = position
            if index == 1:
                row.update(eligible=True, edition=track["edition"])
                _status(row, "拟入库", "赛道首位，仅可预览非商用设计入库和模拟限量编号。")
    for row in candidates:
        del row["_order"]


def _evaluate(event, entries):
    try:
        _validate(event, entries)
        results = []
        for track in event["tracks"]:
            rows = [_assess(event, row, track) for row in entries if row["track"] == track["id"]]
            _rank(track, rows)
            results.extend(rows)
        return {
            "title": event["title"], "notice": event["notice"],
            "tracks": [{key: row[key] for key in ("id", "name", "brief", "edition")} for row in event["tracks"]],
            "criteria": [{key: row[key] for key in ("id", "name", "weight")} for row in event["criteria"]],
            "entries": results, "winners": [row["id"] for row in results if row["eligible"]],
        }
    except (TypeError, KeyError, AttributeError) as exc:
        raise ValueError("请检查赛事实例字段与类型") from exc


def overview():
    """Return an in-memory simulation. No sign-up, publishing or sales."""
    return _evaluate(*_load())


def _winner(entry_id):
    event, entries = _load()
    report = _evaluate(event, entries)
    _check(isinstance(entry_id, str) and entry_id in report["winners"], "作品未获模拟入库资格")
    row = next(row for row in entries if row["id"] == entry_id)
    result = next(result for result in report["entries"] if result["id"] == entry_id)
    return row, result


def payload(entry_id: str) -> dict:
    """Build only a design-only demo payload from a verified local winner."""
    row, _ = _winner(entry_id)
    return {
        "title": f"{row['title']}（模拟·不可商用）",
        "source": f"{row['rights']['source']} · {entry_id} {row['revision']} · 模拟不可商用",
        "scope": ["design"],
        "review": (
            f"合成评审与模拟签样 {row['sample']['id']}。仅限本地设计演示，"
            "不可商用，未授生产、销售或公开传播权。"
        ),
        "confirmed": True,
    }


def edition_preview(entry_id: str) -> list[str]:
    """Plan deterministic specimen numbers without issuing inventory."""
    row, result = _winner(entry_id)
    cap = result["edition"]
    return [f"{entry_id}-{row['revision']}-{number:03d}/{cap:03d}" for number in range(1, cap + 1)]
