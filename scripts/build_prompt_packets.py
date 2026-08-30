#!/usr/bin/env python3
import argparse, json
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--input", required=True)
p.add_argument("--output", required=True)
a = p.parse_args()
prompt = (Path(__file__).resolve().parents[1] / "prompts" / "annotation_system_v1.md").read_text(encoding="utf-8")
rows = [json.loads(line) for line in Path(a.input).read_text(encoding="utf-8").splitlines() if line.strip()]
with Path(a.output).open("w", encoding="utf-8") as f:
    for row in rows:
        f.write(json.dumps({"record_id": row["record_id"], "system": prompt, "input": row}, ensure_ascii=False) + "\n")
print(f"Wrote {len(rows)} prompt packets to {a.output}")
