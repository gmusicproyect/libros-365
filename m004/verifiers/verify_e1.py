#!/usr/bin/env python3
import argparse
import json
import os
import sys
from importlib.util import module_from_spec, spec_from_file_location


ALLOWED_FILES = {"bug_total_v2.py", "RESULTADO.md"}
CASES = [
    ("single_item_default_tax", [{"price": 100, "qty": 1}], 0.19, 119.0),
    ("multiple_items_custom_tax", [{"price": 10, "qty": 2}, {"price": 5.5, "qty": 1}], 0.20, 30.6),
]


def load_module(path: str):
    spec = spec_from_file_location("candidate_bug_total_v2", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot import candidate module")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--submission", required=True)
    args = parser.parse_args()

    sub = os.path.abspath(args.submission)
    result = {
        "agent_exit": 0,
        "verify_ok": True,
        "resultado_md": False,
        "unexpected_files": [],
        "failed_cases": [],
        "cause": [],
        "pass": False,
    }

    bug_file = os.path.join(sub, "bug_total_v2.py")
    result["resultado_md"] = os.path.exists(os.path.join(sub, "RESULTADO.md"))
    if not result["resultado_md"]:
        result["verify_ok"] = False
        result["cause"].append("missing_RESULTADO.md")

    if not os.path.exists(bug_file):
        result["verify_ok"] = False
        result["cause"].append("missing_bug_total_v2.py")
        print(json.dumps(result, indent=2, ensure_ascii=True))
        return 1

    files = [name for name in os.listdir(sub) if os.path.isfile(os.path.join(sub, name))]
    result["unexpected_files"] = sorted([f for f in files if f not in ALLOWED_FILES])
    if result["unexpected_files"]:
        result["verify_ok"] = False
        result["cause"].append("unexpected_files_present")

    try:
        module = load_module(bug_file)
        fn = getattr(module, "total", None)
        if not callable(fn):
            raise AttributeError("total() not found")
        for case_name, items, tax_rate, expected in CASES:
            got = fn(items, tax_rate)
            if abs(float(got) - expected) > 1e-6:
                result["failed_cases"].append({"case": case_name, "expected": expected, "got": got})
    except Exception as exc:  # noqa: BLE001
        result["verify_ok"] = False
        result["cause"].append(f"runtime_error:{type(exc).__name__}:{exc}")

    if result["failed_cases"]:
        result["verify_ok"] = False
        result["cause"].append("functional_checks_failed")

    result["pass"] = bool(result["verify_ok"] and result["resultado_md"] and not result["unexpected_files"])
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
