#!/usr/bin/env python3
import argparse, json
from pathlib import Path

ALLOWED = {"B1","F1","C1","T1","E1","P1","D1","U1","H1","X0"}
p = argparse.ArgumentParser(); p.add_argument("--input", required=True); a = p.parse_args()
seen, errors = set(), []
for n, line in enumerate(Path(a.input).read_text(encoding="utf-8").splitlines(), start=1):
    if not line.strip(): continue
    try: row = json.loads(line)
    except json.JSONDecodeError as e:
        errors.append(f"line {n}: invalid JSON: {e}"); continue
    rid = row.get("record_id")
    if not rid or rid in seen: errors.append(f"line {n}: missing/duplicate record_id")
    seen.add(rid)
    if row.get("primary_code") not in ALLOWED: errors.append(f"{rid}: invalid primary_code")
    if not isinstance(row.get("confidence"), (int, float)) or not 0 <= row["confidence"] <= 1: errors.append(f"{rid}: invalid confidence")
    if not isinstance(row.get("secondary_codes"), list) or len(row["secondary_codes"]) > 2: errors.append(f"{rid}: invalid secondary_codes")
if errors: raise SystemExit("VALIDATION FAILED\n" + "\n".join(errors))
print(f"OK: {len(seen)} valid predictions")
