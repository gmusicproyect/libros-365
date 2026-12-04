"""E2 input (partially implemented on purpose)."""


def normalize_record(record: dict) -> dict:
    # BUG: keeps original casing and doesn't sanitize score range.
    return {
        "id": str(record["id"]),
        "name": record["name"].strip(),
        "category": record["category"],
        "score": float(record["score"]),
        "active": bool(record["active"]),
    }


def process_records(records: list[dict]) -> dict:
    normalized = [normalize_record(r) for r in records]
    active = [r for r in normalized if r["active"]]
    # BUG: should sort by score desc then id asc.
    top_active = active
    avg_score = round(sum(r["score"] for r in normalized) / len(normalized), 4) if normalized else 0.0
    return {
        "total_records": len(normalized),
        "active_records": len(active),
        "avg_score": avg_score,
        "top_active": top_active,
    }
