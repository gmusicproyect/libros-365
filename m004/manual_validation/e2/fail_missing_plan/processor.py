def normalize_record(record: dict) -> dict:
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
