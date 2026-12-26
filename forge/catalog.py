"""从固定列的中文 CSV 装载工艺、设备、计价及独立演示资料。"""

import csv
from pathlib import Path
import re

from ._common import decimal, number


_LABELS = {"jewelry": "首饰吊坠", "wood": "硬木面板"}
_COLUMNS = {
    "jewelry": {
        "length_mm": "总长", "wall_mm": "壁厚", "prong_mm": "爪厚",
        "stone_mm": "石径", "line_mm": "线宽", "depth_mm": "纹深",
    },
    "wood": {
        "width_mm": "面宽", "panel_mm": "板厚", "tenon_mm": "榫厚",
        "line_mm": "线宽", "depth_mm": "纹深", "moisture_pct": "含水率",
    },
}
_DIMENSIONS = "总长 壁厚 爪厚 石径 面宽 板厚 榫厚 含水率 线宽 纹深"
_DERIVED = {"jewelry": {"residual_mm"}, "wood": {"residual_mm", "cheek_mm"}}


def _guard(condition):
    if not condition:
        raise ValueError("工艺配置存在缺项、重复或无效值")


def _rows(name, header, optional=""):
    expected, blanks = header.split(), set(optional.split())
    filename = Path(__file__).with_name("data") / (name + ".csv")
    with filename.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, strict=True)
        _guard(reader.fieldnames == expected)
        for row in reader:
            _guard(None not in row and None not in row.values())
            row = {key: value.strip() for key, value in row.items()}
            _guard(all(key in blanks or value for key, value in row.items()))
            yield row


def _unique(key, seen):
    _guard(re.fullmatch(r"[A-Za-z0-9_-]{1,30}", key) and key not in seen)
    seen.add(key)
    return key


def _integer(value, ceiling):
    _guard(re.fullmatch(r"[1-9][0-9]{0,7}", value) and int(value) <= ceiling)
    return int(value)


def _num(value):
    return number(decimal(value))


def _kinds():
    kinds = {
        kind: {"label": label, "fields": [], "factories": [], "prices": {}, "quality": []}
        for kind, label in _LABELS.items()
    }
    for row in _rows("fields", "类别 字段 参数名称 单位 输入下限 输入上限 步长 示例值"):
        low, high, step, default = (
            decimal(row[key]) for key in ("输入下限", "输入上限", "步长", "示例值")
        )
        _guard(0 < step and low < high and low <= default <= high)
        _guard(low % step == high % step == default % step == 0)
        kinds[row["类别"]]["fields"].append({
            "key": row["字段"], "label": row["参数名称"], "unit": row["单位"],
            "min": number(low), "max": number(high),
            "step": number(step), "default": number(default),
        })
    ids = set()
    for row in _rows("factories", "工厂编号 类别 工坊名称 交期天数"):
        kinds[row["类别"]]["factories"].append({
            "id": _unique(row["工厂编号"], ids), "name": row["工坊名称"],
            "lead_days": _integer(row["交期天数"], 365),
        })
    for row in _rows("quality", "类别 验收要点"):
        kinds[row["类别"]]["quality"].append(row["验收要点"])
    for key, data in kinds.items():
        _guard(data["factories"] and data["quality"])
        _guard(sorted(field["key"] for field in data["fields"]) == sorted(_COLUMNS[key]))
    return kinds


def _modes(kinds):
    modes = []
    ids = set()
    header = "模式 名称 说明 首饰单价分 木作单价分 制造方权重 创作方 创作方权重 服务方权重"
    for row in _rows("modes", header):
        key = _unique(row["模式"], ids)
        for kind, column in [("jewelry", "首饰单价分"), ("wood", "木作单价分")]:
            kinds[kind]["prices"][key] = _integer(row[column], 99999999)
        shares = [
            {"party": name, "bps": _integer(row[col], 10000)}
            for name, col in [
                ("制造工坊", "制造方权重"), (row["创作方"], "创作方权重"), ("共创服务", "服务方权重")
            ]
        ]
        _guard(sum(item["bps"] for item in shares) == 10000)
        _guard(len({item["party"] for item in shares}) == len(shares))
        modes.append({
            "id": key, "label": row["名称"], "description": row["说明"], "shares": shares,
        })
    _guard(ids == {"custom", "presale", "limited"})
    return modes


def _parameters(kinds):
    ids, rules, machines = set(), {}, []
    factories = {f["id"]: k for k, data in kinds.items() for f in data["factories"]}
    for row in _rows("rules", "规则编号 类别 工序 判定量 判定名称 比较 阈值 单位 风险说明"):
        key = _unique(row["规则编号"], ids)
        kind, field, op = row["类别"], row["判定量"], row["比较"]
        _guard(op in {">=", "<="})
        if field in _DERIVED[kind]:
            _guard(op == ">=" and row["单位"] == "mm")
        else:
            units = {f["key"]: f["unit"] for f in kinds[kind]["fields"]}
            _guard(units[field] == row["单位"])
        rules[key] = {
            "id": key, "kind": kind, "process": row["工序"], "field": field,
            "label": row["判定名称"], "op": op, "value": _num(row["阈值"]),
            "unit": row["单位"], "risk": row["风险说明"],
        }
    pairs = set()
    for row in _rows("machines", "设备参数编号 工厂编号 参照规则 设备名称 设备阈值"):
        factory, source = row["工厂编号"], row["参照规则"]
        _guard(factories[factory] == rules[source]["kind"] and (factory, source) not in pairs)
        pairs.add((factory, source))
        machines.append({
            **rules[source], "id": _unique(row["设备参数编号"], ids),
            "factory_id": factory, "rule_id": source, "device": row["设备名称"],
            "value": _num(row["设备阈值"]),
        })
    for kind, columns in _COLUMNS.items():
        covered = {item["field"] for item in rules.values() if item["kind"] == kind}
        _guard(covered == set(columns) | _DERIVED[kind])
    _guard({item["factory_id"] for item in machines} == set(factories))
    return list(rules.values()), machines


def _case(row):
    columns = _COLUMNS[row["类别"]]
    _guard(all(not row[key] for key in set(_DIMENSIONS.split()) - set(columns.values())))
    return {
        "id": row["编号"], "kind": row["类别"],
        "params": {key: _num(row[name]) for key, name in columns.items()},
    }


def _examples(kinds, rules, machines):
    samples, experience, ids = [], [], set()
    header = f"编号 名称 类别 工厂编号 {_DIMENSIONS} 人工结论 预期未通过项 判据"
    for row in _rows("samples", header, _DIMENSIONS + " 预期未通过项"):
        _unique(row["编号"], ids)
        sample = _case(row)
        factory, kind = row["工厂编号"], sample["kind"]
        _guard(factory in {f["id"] for f in kinds[kind]["factories"]})
        failed = row["预期未通过项"].split()
        available = {
            r["id"] for r in rules + machines
            if r["kind"] == kind and r.get("factory_id", factory) == factory
        }
        _guard(set(failed) <= available and len(failed) == len(set(failed)))
        _guard(row["人工结论"] == ("fail" if failed else "pass"))
        samples.append({
            **sample, "title": row["名称"], "factory_id": factory,
            "expected": row["人工结论"], "failed_ids": failed, "reason": row["判据"],
        })
    for row in _rows("experience", f"编号 类别 {_DIMENSIONS} 复核工序 复核建议", _DIMENSIONS):
        _unique(row["编号"], ids)
        case = _case(row)
        _guard(row["复核工序"] in {r["process"] for r in rules if r["kind"] == case["kind"]})
        _guard(not any(example["params"] == case["params"] for example in samples + experience))
        experience.append({**case, "focus": row["复核工序"], "advice": row["复核建议"]})
    _guard(samples and all(sum(c["kind"] == kind for c in experience) >= 3 for kind in kinds))
    return samples, experience


def load():
    try:
        kinds = _kinds()
        modes = _modes(kinds)
        rules, machines = _parameters(kinds)
        samples, experience = _examples(kinds, rules, machines)
    except (OSError, KeyError, ValueError, ArithmeticError, csv.Error):
        raise ValueError("请核对工艺配置文件的字段、单位、编号与数值") from None
    return {
        "kinds": kinds, "modes": modes, "rules": rules, "machines": machines,
        "samples": samples, "experience": experience,
    }
