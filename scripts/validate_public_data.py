#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
path = ROOT / "data" / "public" / "comments.v0.2.json"
payload = json.loads(path.read_text(encoding="utf-8"))
records = payload.get("records", [])
allowed = {"B1","F1","C1","T1","E1","P1","D1","U1","H1","X0"}
seen = set()
errors = []
for i, row in enumerate(records, start=1):
    rid = row.get("record_id")
    if not rid or rid in seen: errors.append(f"row {i}: missing/duplicate record_id")
    seen.add(rid)
    if row.get("primary_code") not in allowed: errors.append(f"{rid}: invalid primary_code")
    if "source_url" in row or "comment_text" in row: errors.append(f"{rid}: restricted field leaked")
    if not row.get("excerpt"): errors.append(f"{rid}: missing excerpt")
if errors:
    raise SystemExit("VALIDATION FAILED\n" + "\n".join(errors))
print(f"OK: {len(records)} public records; no restricted fields detected")
