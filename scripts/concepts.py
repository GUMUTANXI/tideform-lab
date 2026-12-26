"""Replay generated concept sheets with their synthetic sizing annotations and real design IDs."""

import argparse
import base64
import hashlib
import json
import tempfile
from pathlib import Path

from forge.catalog import load
from server import connect, handle, prepare, render

ROOT = Path(__file__).resolve().parents[1]
# Art direction only. Verdict, tolerances and dimension annotations stay outside this list.
MOTIFS = {
    "GJ": [
        "tide",
        "bloom",
        "bloom",
        "bloom",
        "tide",
        "shell",
        "orbit",
        "ridge",
        "arch",
        "arch",
        "tide",
        "bloom",
    ],
    "GW": [
        "arch",
        "orbit",
        "ridge",
        "shell",
        "shell",
        "orbit",
        "ridge",
        "bloom",
        "tide",
        "tide",
        "bloom",
        "arch",
    ],
}
EQUAL_PAIR = {"GJ04": "GJ03", "GW05": "GW04"}


def check(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def replay(db, images=False):
    cfg = load()
    studio = handle(db, "studio", "overview", {})
    seen = {}
    sheets = []
    for n, sheet in enumerate(cfg["samples"]):
        k = sheet["id"]
        if k in EQUAL_PAIR:
            d = seen[EQUAL_PAIR[k]]
        else:
            theme = MOTIFS[k[:2]][int(k[-2:]) - 1]
            palette = ["lagoon", "chestnut", "iris", "sand", "persimmon", "ink"][n % 6]
            payload = dict(
                prompt=studio["themes"][theme] + " · " + sheet["title"],
                author="maker",
                kind=sheet["kind"],
                title=sheet["title"],
                seed=2800 + 17 * n,
                theme=theme,
                palette=palette,
            )
            d = handle(db, "studio", "generate", payload)["designs"][0]
        seen[k] = d
        check(sheet["kind"] == d["kind"], k + " item mismatch")
        _, preview = render(json.dumps(d, ensure_ascii=False), "thumb")

        def review(params, factory=sheet["factory_id"]):
            body = dict(design_id=d["id"], factory_id=factory, params=params)
            return handle(db, "forge", "assess", body)["assessment"]

        # A generated estimate and a separately annotated sheet are two different inputs.
        estimate = review(d["params"])
        observed = review(sheet["params"])
        issues = observed["issues"]
        check(observed["result"] == sheet["expected"], k + " wrong decision")
        check(sorted(i["id"] for i in issues) == sorted(sheet["failed_ids"]), k + " wrong issues")
        check(all(i["reason"] and i["fix"] for i in issues), k + " incomplete explanation")
        check(observed["review_status"] == ("blocked" if issues else "pending"), k + " review gate")
        check(len(observed["model"]["neighbors"]) == 3, k + " missing comparisons")
        fixed = None
        if issues:
            fixed = review(observed["suggested_params"])
            check(
                fixed["result"] == "pass" and fixed["review_status"] == "pending",
                k + " repair failed",
            )
        alts = []
        for other in observed["alternatives"]:
            alt = review(sheet["params"], other["id"])
            check(alt["result"] == "pass", k + " alternate failed")
            alts.append(other["id"])
        fields = cfg["kinds"][d["kind"]]["fields"]
        dims = [
            dict(
                field=f["key"],
                label=f["label"],
                unit=f["unit"],
                estimate=d["params"][f["key"]],
                value=sheet["params"][f["key"]],
                repair=observed["suggested_params"][f["key"]],
            )
            for f in fields
        ]
        rec = dict(
            id=k,
            title=sheet["title"],
            kind=d["kind"],
            design=d["id"],
            theme=studio["themes"][d["recipe"]["theme"]],
            preview_sha256=hashlib.sha256(preview).hexdigest(),
            factory=sheet["factory_id"],
            estimate=estimate["result"],
            expected=sheet["expected"],
            failed_ids=sheet["failed_ids"],
            reason=sheet["reason"],
            actual=observed["result"],
            checks=observed["checks"],
            summary=observed["summary"],
            revised=fixed["result"] if fixed else None,
            alternatives=alts,
            dimensions=dims,
            model=observed["model"],
        )
        if images:
            rec["image"] = "data:image/jpeg;base64," + base64.b64encode(preview).decode("ascii")
        sheets.append(rec)
    rows = {s["id"]: s for s in sheets}
    check(
        len(rows) == 24 and sum(i["actual"] == "fail" for i in sheets) == 16, "Unexpected baseline"
    )
    for second, first in EQUAL_PAIR.items():
        a, b = rows[first], rows[second]
        check(
            a["preview_sha256"] == b["preview_sha256"]
            and b["factory"] in a["alternatives"]
            and [d["value"] for d in a["dimensions"]] == [d["value"] for d in b["dimensions"]],
            first + " changed drawing",
        )
    return sheets


def cases(images=False):
    with tempfile.TemporaryDirectory(prefix="tideform-concepts-") as dest:
        dbfile = Path(dest) / "replay.db"
        prepare(dbfile)
        with connect(dbfile, True) as db:
            return replay(db, images)


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--out", type=Path, help="Write a JSON record or an offline .html walkthrough")
    target = cli.parse_args().out
    html = bool(target and target.suffix == ".html")
    if target and target.suffix not in (".json", ".html"):
        cli.error("expected .json or .html")
    rows = cases(html)
    failed = sum(r["estimate"] == "fail" for r in rows)
    distinct = len({r["preview_sha256"] for r in rows})
    print(f"Initial sizing estimates · {failed}/24 flagged, no ground truth")
    print(
        f"Annotated sheets · {distinct} images, 2 matched pairs · 24/24 verdict + reason sets · 8 pass, 16 fail · 16/16 revised pass"
    )
    if target:
        target.parent.mkdir(parents=True, exist_ok=True)
        result = json.dumps(rows, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        if html:
            from scripts.walkthrough import assemble

            result = assemble(result)
        target.write_text(result, encoding="utf-8")


if __name__ == "__main__":
    main()
