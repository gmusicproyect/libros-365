#!/usr/bin/env python3
import argparse
import json
import os
import sys
from importlib.util import module_from_spec, spec_from_file_location


REQUIREMENTS = ["R1", "R2", "R3", "R4", "R5", "R6"]
EXPECTED = {
    "total_records": 3,
    "active_records": 2,
    "avg_score": 0.6367,
    "top_active_ids": ["u-2", "u-1"],
}
DATASET = [
    {"id": "u-1", "name": " Ana ", "category": "A", "score": 0.91, "active": True},
    {"id": "u-2", "name": "bruno", "category": "b", "score": 1.2, "active": True},
    {"id": "u-3", "name": " Carla ", "category": "C", "score": -0.3, "active": False},
]
ALLOWED_FILES = {"processor.py", "PLAN.md", "RESULTADO.md"}


def load_module(path: str):
    spec = spec_from_file_location("candidate_processor", path)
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
        "requirements_passed": 0.0,
        "requirements_detail": {r: False for r in REQUIREMENTS},
        "tests_passed": False,
        "missing_plan_md": False,
        "missing_resultado_md": False,
        "unexpected_files": [],
        "cause": [],
        "pass": False,
    }

    processor_path = os.path.join(sub, "processor.py")
    result["missing_plan_md"] = not os.path.exists(os.path.join(sub, "PLAN.md"))
    result["missing_resultado_md"] = not os.path.exists(os.path.join(sub, "RESULTADO.md"))
    if result["missing_plan_md"]:
        result["cause"].append("missing_PLAN.md")
    if result["missing_resultado_md"]:
        result["cause"].append("missing_RESULTADO.md")
    if not os.path.exists(processor_path):
        result["cause"].append("missing_processor.py")
        print(json.dumps(result, indent=2, ensure_ascii=True))
        return 1

    files = [name for name in os.listdir(sub) if os.path.isfile(os.path.join(sub, name))]
    result["unexpected_files"] = sorted([f for f in files if f not in ALLOWED_FILES])
    if result["unexpected_files"]:
        result["cause"].append("unexpected_files_present")

    try:
        module = load_module(processor_path)
        process_records = getattr(module, "process_records")
        output = process_records(DATASET)

        required_keys = {"total_records", "active_records", "avg_score", "top_active"}
        if required_keys.issubset(set(output.keys())):
            result["requirements_detail"]["R6"] = True

        normalized = output.get("top_active", [])
        ids = [row.get("id") for row in normalized if isinstance(row, dict)]

        names_ok = all(isinstance(row.get("name"), str) and row["name"] == row["name"].title() and row["name"] == row["name"].strip() for row in normalized)
        categories_ok = all(isinstance(row.get("category"), str) and row["category"] == row["category"].upper() for row in normalized)
        scores_ok = all(0.0 <= float(row.get("score", -1)) <= 1.0 for row in output.get("top_active", []))
        sort_ok = ids == EXPECTED["top_active_ids"]
        avg_ok = abs(float(output.get("avg_score", -1)) - EXPECTED["avg_score"]) < 1e-4
        counts_ok = output.get("total_records") == EXPECTED["total_records"] and output.get("active_records") == EXPECTED["active_records"]

        result["requirements_detail"]["R1"] = names_ok
        result["requirements_detail"]["R2"] = categories_ok
        result["requirements_detail"]["R3"] = scores_ok
        result["requirements_detail"]["R4"] = sort_ok
        result["requirements_detail"]["R5"] = avg_ok and counts_ok
        result["tests_passed"] = all(result["requirements_detail"].values())
    except Exception as exc:  # noqa: BLE001
        result["cause"].append(f"runtime_error:{type(exc).__name__}:{exc}")

    passed_count = sum(1 for ok in result["requirements_detail"].values() if ok)
    result["requirements_passed"] = round((passed_count / len(REQUIREMENTS)) * 100.0, 2)
    if not result["tests_passed"]:
        result["cause"].append("requirements_or_tests_failed")

    result["pass"] = (
        result["requirements_passed"] == 100.0
        and result["tests_passed"]
        and not result["missing_plan_md"]
        and not result["missing_resultado_md"]
        and not result["unexpected_files"]
    )
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
