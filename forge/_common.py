"""公共输入约束。所有金额用分，所有工艺比较用十进制定点数。"""

from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal
import json
import re
import unicodedata


def fields(body, required=(), optional=()):
    if type(body) is not dict:
        raise ValueError("请提交一个表单对象")
    allowed = set(required) | set(optional)
    if set(body) - allowed:
        raise ValueError("表单含未支持的字段")
    if set(required) - set(body):
        raise ValueError("请补齐所需字段")


def phrase(value, label, limit, *, required=True):
    if type(value) is not str:
        raise ValueError(f"{label}应为文本")
    value = value.strip()
    if required and not value:
        raise ValueError(f"请填写{label}")
    if len(value) > limit or any(
        unicodedata.category(char) in {"Cc", "Cs"} and char not in "\n\t"
        for char in value
    ):
        raise ValueError(f"{label}过长或含控制字符")
    return value


def choose(value, choices, label):
    if type(value) is not str or value not in choices:
        raise ValueError(f"请选择有效的{label}")
    return value


def decimal(value):
    if type(value) not in {str, int, float}:
        raise ValueError("参数须填写有限的非负十进制数")
    if type(value) is int and not 0 <= value <= 999999:
        raise ValueError("参数超出可输入范围")
    raw = str(value).strip()
    if not re.fullmatch(r"[0-9]{1,6}(\.[0-9]{1,4})?", raw):
        raise ValueError("参数须为非负数，最多四位小数")
    return Decimal(raw)


def number(value):
    """在 JSON 交界处转成普通数值，计算处再用 decimal 还原。"""
    return int(value) if value == int(value) else float(value)


def dumps(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def identifier(prefix, value):
    return f"{prefix}{value:05d}"


def sequence(prefix, value):
    if type(value) is not str or not re.fullmatch(prefix + r"[0-9]{5,16}", value):
        raise ValueError("记录编号格式不正确")
    n = int(value[1:])
    if n <= 0 or identifier(prefix, n) != value:
        raise ValueError("记录编号格式不正确")
    return n


@contextmanager
def snapshot(db):
    """多次查询共用一个读视图，避免跨表读取到不同提交。"""
    db.execute("SAVEPOINT f_snapshot")
    try:
        yield
    finally:
        db.execute("RELEASE f_snapshot")


@contextmanager
def atomic(db):
    """锁定写事务后再读状态。保存点只回滚本次动作，提交权留给外层。"""
    if not db.in_transaction:
        db.execute("BEGIN IMMEDIATE")
    db.execute("SAVEPOINT f_operation")
    try:
        db.execute("UPDATE f_catalog SET revision=revision WHERE singleton=1")
        yield
    except BaseException:
        db.execute("ROLLBACK TO f_operation")
        raise
    finally:
        db.execute("RELEASE f_operation")
