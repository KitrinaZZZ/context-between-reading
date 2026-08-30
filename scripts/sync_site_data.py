#!/usr/bin/env python3
"""Copy publishable JSON data into site/public/data/ so the site is portable.

The site reads data at runtime via fetch("./data/...json"), which works both in
`vite dev` and on GitHub Pages with a relative base. Run this after any change
to data/public/ so the site copy stays in sync with the frozen dataset.
"""

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "public"
DEST = ROOT / "site" / "public" / "data"

FILES = [
    "comments.v0.2.json",
    "summary.v0.2.json",
    "source_manifest.v0.2.json",
    "timeline.v0.2.json",
]


def main() -> None:
    DEST.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        src = SRC / name
        dst = DEST / name
        if not src.exists():
            raise SystemExit(f"missing source file: {src}")
        # Re-serialize with stable ordering to keep the public copy clean.
        payload = json.loads(src.read_text(encoding="utf-8"))
        dst.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"synced {name} -> {dst.relative_to(ROOT)}")

    # The AI audit file is optional and generated after Day 2 evaluation.
    audit_src = ROOT / "data" / "public" / "ai_audit.v1.0.json"
    if audit_src.exists():
        shutil.copy(audit_src, DEST / "ai_audit.v1.0.json")
        print("synced ai_audit.v1.0.json")
    else:
        print("ai_audit.v1.0.json not generated yet; site AUDIT shows placeholder.")


if __name__ == "__main__":
    main()
