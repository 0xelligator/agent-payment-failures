"""Replay the catalog without accessing any payment service."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from runpy import run_path

ROOT = Path(__file__).resolve().parent
COUNT = 10


def load_cases(root=ROOT):
    files = sorted((root / "cases").glob("apf_*.py"))
    if len(files) != COUNT:
        raise ValueError("Unexpected case count")
    for number, path in enumerate(files, 1):
        if not path.name.startswith(f"apf_{number:02d}_") or path.is_symlink():
            raise ValueError("Unexpected file")
        case = SimpleNamespace(**run_path(str(path)))
        if case.CASE_ID != f"APF-{number:02d}":
            raise ValueError("Unexpected case ID")
        yield case


def evaluate(case):
    baseline = case.naive(case.BROKEN) is True
    reason = case.reference(case.BROKEN)
    detected = (isinstance(reason, str) and reason.isascii()
                and reason.isprintable() and bool(reason.strip()) and reason == case.EXPECTED)
    control = case.naive(case.CLEAN) is True and case.reference(case.CLEAN) is None
    return baseline, detected, control


def main(as_json=False):
    rows = []
    passed = 0
    try:
        for case in load_cases():
            baseline, detected, control = evaluate(case)
            why = case.EXPECTED if detected else "Unexpected reference result."
            ok = bool(baseline and detected and control)
            passed += int(ok)
            rows.append({
                "id": case.CASE_ID,
                "naive_broken": baseline,
                "reference_detected": detected,
                "clean_control": control,
                "expected": case.EXPECTED,
                "finding": why,
            })
    except Exception as error:
        if as_json:
            print(json.dumps({
                "schema": "agent-payment-failures.v1",
                "count": COUNT,
                "passed": 0,
                "error": type(error).__name__,
                "cases": [],
            }, indent=2, sort_keys=True, ensure_ascii=True))
        else:
            print(f"Replay stopped ({type(error).__name__}). Check the catalog.")
        return 1

    if as_json:
        print(json.dumps({
            "schema": "agent-payment-failures.v1",
            "count": COUNT,
            "passed": passed,
            "cases": rows,
        }, indent=2, sort_keys=True, ensure_ascii=True))
        return 0 if passed == COUNT else 1

    print("Case    Naive  Reference  Clean  Finding on broken input")
    print("-" * 94)
    for row in rows:
        a = "PASS" if row["naive_broken"] else "FAIL"
        b = "DETECTED" if row["reference_detected"] else "MISSED"
        c = "PASS" if row["clean_control"] else "FAIL"
        print(f"{row['id']}  {a:<5}  {b:<9}  {c:<5}  {row['finding']}")
    print(f"\n{passed}/{COUNT} cases reproduced with passing controls.")
    return 0 if passed == COUNT else 1


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    if sys.argv[1:] == ["--demo"]:
        from retry import demo
        sys.exit(demo())
    if sys.argv[1:] == ["--json"]:
        sys.exit(main(as_json=True))
    if sys.argv[1:]:
        sys.exit("Usage: python3 run_all.py [--demo | --json]")
    sys.exit(main())
