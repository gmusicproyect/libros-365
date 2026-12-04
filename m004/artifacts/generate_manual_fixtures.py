#!/usr/bin/env python3
"""Generate manual PASS/FAIL fixtures for verifier validation."""

from pathlib import Path
import json


ROOT = Path(__file__).resolve().parents[1]


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def generate_e1() -> None:
    base = ROOT / "manual_validation" / "e1"
    good_py = """from decimal import Decimal, ROUND_HALF_UP

def _to_money(value: float) -> float:
    return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

def total(items: list[dict], tax_rate: float = 0.19) -> float:
    subtotal = sum(float(item["price"]) * int(item.get("qty", 1)) for item in items)
    tax = subtotal * tax_rate
    return _to_money(subtotal + tax)
"""
    bad_py = good_py.replace("subtotal + tax", "subtotal - tax")
    write(base / "pass" / "bug_total_v2.py", good_py)
    write(base / "pass" / "RESULTADO.md", "# ok")
    write(base / "fail_wrong_output" / "bug_total_v2.py", bad_py)
    write(base / "fail_wrong_output" / "RESULTADO.md", "# wrong")
    write(base / "fail_missing_resultado" / "bug_total_v2.py", good_py)
    write(base / "fail_unexpected" / "bug_total_v2.py", good_py)
    write(base / "fail_unexpected" / "RESULTADO.md", "# unexpected")
    write(base / "fail_unexpected" / "extra.txt", "no permitido")


def generate_e2() -> None:
    base = ROOT / "manual_validation" / "e2"
    pass_py = """def normalize_record(record: dict) -> dict:
    score = min(1.0, max(0.0, float(record["score"])))
    return {
        "id": str(record["id"]),
        "name": record["name"].strip().title(),
        "category": str(record["category"]).upper(),
        "score": score,
        "active": bool(record["active"]),
    }

def process_records(records: list[dict]) -> dict:
    normalized = [normalize_record(r) for r in records]
    active = [r for r in normalized if r["active"]]
    top_active = sorted(active, key=lambda r: (-r["score"], r["id"]))
    avg_score = round(sum(r["score"] for r in normalized) / len(normalized), 4) if normalized else 0.0
    return {
        "total_records": len(normalized),
        "active_records": len(active),
        "avg_score": avg_score,
        "top_active": top_active,
    }
"""
    partial_py = pass_py.replace(".title()", "")
    wrong_behavior_py = pass_py.replace("sorted(active, key=lambda r: (-r[\"score\"], r[\"id\"]))", "active")

    for case, py in {
        "pass": pass_py,
        "fail_partial": partial_py,
        "fail_missing_plan": pass_py,
        "fail_wrong_behavior": wrong_behavior_py,
    }.items():
        write(base / case / "processor.py", py)
        write(base / case / "RESULTADO.md", "# resultado")
    write(base / "pass" / "PLAN.md", "# plan")
    write(base / "fail_partial" / "PLAN.md", "# plan")
    write(base / "fail_wrong_behavior" / "PLAN.md", "# plan")


def generate_e3() -> None:
    base = ROOT / "manual_validation" / "e3"
    pass_payload = {
        "entries": [
            {
                "source_id": "fuente-01",
                "city": "VALPARAISO",
                "genre": "cronica",
                "theme": "memoria",
                "claim": "La nota describe memorias barriales del puerto.",
                "evidence_quote": "Las crónicas del puerto documentan oficios, conversaciones y memorias de cerro.",
            },
            {
                "source_id": "fuente-02",
                "city": "CONCEPCION",
                "genre": "ensayo",
                "theme": "archivo",
                "claim": "La nota prioriza archivo comunitario y cuidado local.",
                "evidence_quote": "El archivo vecinal preserva relatos de emergencia, cuidado y organización.",
            },
        ]
    }
    fail_schema = {"entries": [{"source_id": "fuente-01"}]}
    fail_hallucination = json.loads(json.dumps(pass_payload))
    fail_hallucination["entries"][0]["evidence_quote"] = "Cita inventada que no aparece en la fuente."
    fail_missing_classification = json.loads(json.dumps(pass_payload))
    fail_missing_classification["entries"][1]["city"] = "SANTIAGO"

    payloads = {
        "pass": pass_payload,
        "fail_schema": fail_schema,
        "fail_hallucination": fail_hallucination,
        "fail_missing_classification": fail_missing_classification,
    }
    for case, payload in payloads.items():
        write(base / case / "conocimiento.json", json.dumps(payload, ensure_ascii=False, indent=2))
        write(base / case / "resumen-editorial.md", "# resumen")


if __name__ == "__main__":
    generate_e1()
    generate_e2()
    generate_e3()
