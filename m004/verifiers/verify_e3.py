#!/usr/bin/env python3
import argparse
import json
import os
import re
import sys
from collections import defaultdict


def parse_simple_yaml(path: str) -> dict:
    out: dict[str, list[str]] = defaultdict(list)
    current = None
    for raw in open(path, "r", encoding="utf-8"):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.endswith(":") and not line.startswith("-"):
            current = line[:-1]
            continue
        if line.startswith("- ") and current:
            out[current].append(line[2:].strip())
    return dict(out)


def validate_schema(payload: dict) -> tuple[bool, list[str]]:
    errs = []
    if not isinstance(payload, dict):
        return False, ["payload_not_object"]
    entries = payload.get("entries")
    if not isinstance(entries, list) or len(entries) == 0:
        errs.append("entries_invalid_or_empty")
        return False, errs
    required = {"source_id", "city", "genre", "theme", "claim", "evidence_quote"}
    for idx, row in enumerate(entries):
        if not isinstance(row, dict):
            errs.append(f"entry_{idx}_not_object")
            continue
        missing = sorted(required - set(row.keys()))
        if missing:
            errs.append(f"entry_{idx}_missing:{','.join(missing)}")
    return len(errs) == 0, errs


def token_set(text: str) -> set[str]:
    return set(re.findall(r"[a-zA-ZáéíóúÁÉÍÓÚñÑ0-9-]+", text.lower()))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--submission", required=True)
    parser.add_argument("--taxonomy", required=True)
    parser.add_argument("--golden", required=True)
    parser.add_argument("--sources", required=True)
    args = parser.parse_args()

    sub = os.path.abspath(args.submission)
    result = {
        "schema_valid": False,
        "f1_macro": 0.0,
        "missing_fields_rate": 1.0,
        "hallucination_flags": 0,
        "classification_valid": False,
        "classification_errors": [],
        "source_coverage": {"expected_sources": 0, "covered_sources": 0},
        "pass_threshold_met": False,
        "cause": [],
    }

    conocimiento = os.path.join(sub, "conocimiento.json")
    resumen = os.path.join(sub, "resumen-editorial.md")
    if not os.path.exists(conocimiento):
        result["cause"].append("missing_conocimiento.json")
        print(json.dumps(result, indent=2, ensure_ascii=True))
        return 1
    if not os.path.exists(resumen):
        result["cause"].append("missing_resumen-editorial.md")

    payload = json.load(open(conocimiento, "r", encoding="utf-8"))
    result["schema_valid"], schema_errors = validate_schema(payload)
    if schema_errors:
        result["cause"].extend(schema_errors)

    taxonomy = parse_simple_yaml(args.taxonomy)
    cities = set(taxonomy.get("cities", []))
    genres = set(taxonomy.get("genres", []))
    themes = set(taxonomy.get("themes", []))

    entries = payload.get("entries", []) if isinstance(payload, dict) else []
    missing_fields = 0
    required = ["source_id", "city", "genre", "theme", "claim", "evidence_quote"]
    for idx, row in enumerate(entries):
        if not isinstance(row, dict):
            continue
        for k in required:
            if not row.get(k):
                missing_fields += 1
        if row.get("city") not in cities:
            result["classification_errors"].append(f"entry_{idx}_city_not_in_taxonomy")
        if row.get("genre") not in genres:
            result["classification_errors"].append(f"entry_{idx}_genre_not_in_taxonomy")
        if row.get("theme") not in themes:
            result["classification_errors"].append(f"entry_{idx}_theme_not_in_taxonomy")

    denom = max(len(entries) * len(required), 1)
    result["missing_fields_rate"] = round(missing_fields / denom, 4)
    result["classification_valid"] = len(result["classification_errors"]) == 0

    golden = json.load(open(args.golden, "r", encoding="utf-8"))
    gmap = {row["source_id"]: row for row in golden.get("entries", [])}
    pmap = {row.get("source_id"): row for row in entries if isinstance(row, dict) and row.get("source_id")}
    labels = ["city", "genre", "theme"]
    per_label_scores = []
    for label in labels:
        tp = fp = fn = 0
        for source_id, grow in gmap.items():
            pval = pmap.get(source_id, {}).get(label)
            gval = grow.get(label)
            if pval == gval and pval is not None:
                tp += 1
            else:
                fn += 1
                if pval is not None:
                    fp += 1
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
        per_label_scores.append(f1)
    result["f1_macro"] = round(sum(per_label_scores) / len(per_label_scores), 4)

    source_texts = {}
    for name in os.listdir(args.sources):
        if name.endswith(".md"):
            source_texts[name.replace(".md", "")] = open(os.path.join(args.sources, name), "r", encoding="utf-8").read()

    covered = 0
    hallucination_flags = 0
    for row in entries:
        if not isinstance(row, dict):
            continue
        source_id = row.get("source_id")
        if source_id in source_texts:
            covered += 1
            evidence = row.get("evidence_quote", "")
            if evidence and evidence not in source_texts[source_id]:
                # soft fallback: allow overlap by token threshold (80%)
                ev_tokens = token_set(evidence)
                src_tokens = token_set(source_texts[source_id])
                overlap = len(ev_tokens & src_tokens) / max(len(ev_tokens), 1)
                if overlap < 0.8:
                    hallucination_flags += 1
        else:
            hallucination_flags += 1
    result["source_coverage"] = {"expected_sources": len(gmap), "covered_sources": covered}
    result["hallucination_flags"] = hallucination_flags

    if not result["classification_valid"]:
        result["cause"].append("classification_out_of_taxonomy")
    if hallucination_flags > 0:
        result["cause"].append("hallucination_flags_detected")

    result["pass_threshold_met"] = (
        result["schema_valid"]
        and result["classification_valid"]
        and result["f1_macro"] >= 0.80
        and result["missing_fields_rate"] <= 0.05
        and result["hallucination_flags"] == 0
    )
    if not result["pass_threshold_met"]:
        result["cause"].append("threshold_not_met")

    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0 if result["pass_threshold_met"] else 1


if __name__ == "__main__":
    sys.exit(main())
