"""专家规则、设备边界与参数修复。工艺规则和设备约束同时满足才算通过。"""

from decimal import ROUND_CEILING, ROUND_FLOOR
from math import sqrt

from ._common import choose, decimal, fields, number


# 判定量 = (母材尺寸 − 减材尺寸) / 除数。两处余量模型都只适用于局部截面。
_PAIRS = {
    "jewelry": {"residual_mm": ("wall_mm", "depth_mm", 1)},
    "wood": {
        "cheek_mm": ("panel_mm", "tenon_mm", 2),
        "residual_mm": ("panel_mm", "depth_mm", 1),
    },
}


def factory_for(cfg, kind, factory_id):
    choose(kind, cfg["kinds"], "产品类别")
    options = {f["id"]: f for f in cfg["kinds"][kind]["factories"]}
    return options[choose(factory_id, options, "对应工坊")]


def _specs(cfg, kind):
    return {spec["key"]: spec for spec in cfg["kinds"][kind]["fields"]}


def _validated(params, specs):
    fields(params, specs)
    result = {}
    for key, spec in specs.items():
        x = decimal(params[key])
        if not decimal(spec["min"]) <= x <= decimal(spec["max"]) or x % decimal(spec["step"]):
            raise ValueError(f"{spec['label']}超出输入范围或步长不符")
        result[key] = x
    return result


def _active(cfg, kind, factory_id):
    return [
        rule for rule in cfg["rules"] + cfg["machines"]
        if rule["kind"] == kind and rule.get("factory_id", factory_id) == factory_id
    ]


def _measure(kind, field, params):
    if field in params:
        return params[field]
    base, cut, divisor = _PAIRS[kind][field]
    return (params[base] - params[cut]) / divisor


def _meets(a, op, b):
    return a >= b if op == ">=" else a <= b


def _repair(kind, active, specs, params):
    """先取所有单变量允许区间的交集，再保留纹样、增加母材。

    余量判定只向上调同一个母材，或向下调各自的减材量。
    两种操作都不会破坏已通过的另一项余量约束。
    """
    low = {k: decimal(v["min"]) for k, v in specs.items()}
    high = {k: decimal(v["max"]) for k, v in specs.items()}
    derived = []
    for rule in active:
        key, limit = rule["field"], decimal(rule["value"])
        if key in _PAIRS[kind]:
            derived.append(rule)
        elif rule["op"] == ">=":
            low[key] = max(low[key], limit)
        else:
            high[key] = min(high[key], limit)
    if any(low[key] > high[key] for key in specs):
        raise ValueError("阈值冲突，同一参数没有可用区间")
    fixed = {key: min(max(low[key], val), high[key]) for key, val in params.items()}
    for rule in derived:
        base, cut, divisor = _PAIRS[kind][rule["field"]]
        need = decimal(rule["value"]) * divisor
        if fixed[base] - fixed[cut] >= need:
            continue
        base_step = decimal(specs[base]["step"])
        required = ((fixed[cut] + need) / base_step).to_integral_value(ROUND_CEILING) * base_step
        fixed[base] = min(required, high[base])
        if fixed[base] - fixed[cut] < need:
            cut_step = decimal(specs[cut]["step"])
            allowed = ((fixed[base] - need) / cut_step).to_integral_value(ROUND_FLOOR) * cut_step
            if allowed < low[cut]:
                raise ValueError("阈值冲突，无法同时保留工艺所需余量")
            fixed[cut] = allowed
    return fixed


def validate(cfg):
    """种子与每次参数维护都检查全部工坊，防止写入空可行域。"""
    for kind in cfg["kinds"]:
        specs = _specs(cfg, kind)
        for rule in cfg["rules"] + cfg["machines"]:
            if rule["kind"] != kind:
                continue
            key = rule["field"]
            if key in _PAIRS[kind]:
                base = specs[_PAIRS[kind][key][0]]
                low, high, step = base["step"], base["max"], base["step"]
            else:
                spec = specs[key]
                low, high, step = spec["min"], spec["max"], spec["step"]
            value = decimal(rule["value"])
            if not decimal(low) <= value <= decimal(high) or value % decimal(step):
                raise ValueError("阈值超出输入范围或步长不符")
            rule.update(min=low, max=high, step=step)
        default = {k: decimal(v["default"]) for k, v in specs.items()}
        for f in cfg["kinds"][kind]["factories"]:
            _repair(kind, _active(cfg, kind, f["id"]), specs, default)
    for case in cfg["samples"] + cfg["experience"]:
        _validated(case["params"], _specs(cfg, case["kind"]))


def _fix(kind, field, specs, params, fixed):
    keys = (field,) if field in specs else _PAIRS[kind][field][:2]
    changes = []
    for key in keys:
        if params[key] == fixed[key]:
            continue
        direction = "增至" if fixed[key] > params[key] else "减至"
        unit = specs[key]["unit"]
        suffix = unit if unit == "%" else " " + unit
        changes.append(f"{specs[key]['label']}{direction} {number(fixed[key])}{suffix}")
    return "，".join(changes)


def _model(cfg, kind, params):
    """按同类独立工单的极差缩放，三近邻按距离倒数为复核工序投票。"""
    records = [r for r in cfg["experience"] if r["kind"] == kind]
    ranges = {}
    beyond = []
    for key, value in params.items():
        values = [r["params"][key] for r in records]
        ranges[key] = max(values) - min(values) or 1
        if not min(values) <= value <= max(values):
            beyond.append(key)

    def distance(record):
        return sqrt(sum(
            ((value - record["params"][key]) / ranges[key]) ** 2
            for key, value in params.items()
        ))

    closest = sorted(records, key=lambda r: (distance(r), r["id"]))[:3]
    votes, neighbors = {}, []
    for record in closest:
        d, focus = distance(record), record["focus"]
        votes[focus] = votes.get(focus, 0) + 1 / (d + 0.001)
        neighbors.append({"id": record["id"], "focus": focus, "distance": round(d, 4)})
    focus = max(votes, key=votes.get)
    advice = next(c["advice"] for c in closest if c["focus"] == focus)
    return {
        "method": "规则专家系统 + 三近邻工单检索", "focus": focus, "advice": advice,
        "neighbors": neighbors, "outside_fields": beyond, "sample_count": len(records),
        "scope": "合成工单仅提示复核重点，实物尺寸与质量须由工艺师核验。",
    }


def _alternatives(cfg, kind, factory_id, values):
    """只推荐原尺寸已符合全部限制的其他工坊。切换工坊仍需另建评估。"""
    candidates = []
    for shop in cfg["kinds"][kind]["factories"]:
        if shop["id"] == factory_id:
            continue
        if all(
            _meets(_measure(kind, r["field"], values), r["op"], decimal(r["value"]))
            for r in _active(cfg, kind, shop["id"])
        ):
            candidates.append(shop)
    return sorted(candidates, key=lambda shop: (shop["lead_days"], shop["id"]))


def evaluate(cfg, kind, factory_id, params):
    factory = factory_for(cfg, kind, factory_id)
    specs = _specs(cfg, kind)
    values = _validated(params, specs)
    active = _active(cfg, kind, factory_id)
    fixed = _repair(kind, active, specs, values)
    checks = []
    for rule in active:
        key, op, limit, unit = (rule[k] for k in ("field", "op", "value", "unit"))
        # 输入非负，差值仍可能为负。例如榫头厚于面板，须报告冲突并给出改法。
        measured = _measure(kind, key, values)
        passed = _meets(measured, op, decimal(limit))
        actual = number(measured)
        origin = rule.get("device", "工艺通则")
        reason = f"{origin}要求{rule['label']} {op} {limit} {unit}，输入为 {actual} {unit}"
        if not passed:
            reason += "，" + ("超出设备能力" if "device" in rule else rule["risk"])
        checks.append({
            "id": rule["id"], "source": "machine" if "device" in rule else "rule",
            "device": rule.get("device", ""), "process": rule["process"], "field": key,
            "label": rule["label"], "actual": actual, "op": op, "limit": limit, "unit": unit,
            "passed": passed, "reason": reason,
            "fix": "" if passed else _fix(kind, key, specs, values, fixed),
        })
    normalized = {k: number(v) for k, v in values.items()}
    issues = [check for check in checks if not check["passed"]]
    model = _model(cfg, kind, normalized)
    alternatives = _alternatives(cfg, kind, factory_id, values) if issues else []
    if issues:
        changes = [
            _fix(kind, key, specs, values, fixed) for key in values if values[key] != fixed[key]
        ]
        summary = f"{len(issues)} 项未通过。建议将{'，'.join(changes)}，再复测。"
        if alternatives:
            summary += f"保留原尺寸可改选{alternatives[0]['name']}。"
    else:
        summary = f"{len(checks)} 项通过，建议工艺师优先复核{model['focus']}。"
    return {
        "kind": kind, "factory_id": factory_id, "factory_name": factory["name"],
        "params": normalized, "result": "fail" if issues else "pass",
        "summary": summary, "checks": checks, "issues": issues,
        "suggested_params": {k: number(v) for k, v in fixed.items()}, "model": model,
        "alternatives": alternatives,
    }


def benchmark(cfg):
    """结论与未通过的规则集合必须同时命中，不能只碰巧判对正反例。"""
    rows = []
    for sample in cfg["samples"]:
        result = evaluate(cfg, sample["kind"], sample["factory_id"], sample["params"])
        failed = [check["id"] for check in result["issues"]]
        matched = (
            result["result"] == sample["expected"]
            and sorted(failed) == sorted(sample["failed_ids"])
        )
        rows.append({
            **sample, "actual": result["result"], "actual_failed_ids": failed, "matched": matched,
        })
    return {"passed": sum(row["matched"] for row in rows), "total": len(rows), "rows": rows}
