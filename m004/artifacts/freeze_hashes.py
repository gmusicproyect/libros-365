#!/usr/bin/env python3
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


REPO = Path(__file__).resolve().parents[2]
STORE = Path("/cursor/stores/bc-2b9ac5b6-c7d3-4b92-a853-37eaecca8c9e")

TARGETS = [
    REPO / "m004/e1/bug_total_v2.py",
    REPO / "m004/e1/INSTRUCCIONES.md",
    REPO / "m004/e1/expected_ref.json",
    REPO / "m004/e2/processor.py",
    REPO / "m004/e2/dataset.json",
    REPO / "m004/e2/SPEC.md",
    REPO / "m004/e2/expected_ref.json",
    REPO / "m004/e3/schema-conocimiento.json",
    REPO / "m004/e3/taxonomia-ciudad-editorial.yaml",
    REPO / "m004/e3/fuentes/fuente-01.md",
    REPO / "m004/e3/fuentes/fuente-02.md",
    REPO / "m004/verifiers/verify_e1.py",
    REPO / "m004/verifiers/verify_e2.py",
    REPO / "m004/verifiers/verify_e3.py",
    REPO / "m004/prompts/m004-no-fable-v1.txt",
    REPO / "m004/prompts/m004-fable-v1.txt",
    REPO / "m004/rubrics/m004-thresholds.json",
    STORE / "internal/m004/golden/e3-golden.json",
]


def main() -> None:
    created_utc = datetime.now(timezone.utc).isoformat()
    rows = []
    for target in TARGETS:
        rows.append(
            {
                "path": str(target),
                "sha256": sha256(target),
            }
        )
    payload = {"frozen_at_utc": created_utc, "algorithm": "sha256", "artifacts": rows}
    out = REPO / "m004/artifacts/hash-ledger.json"
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
