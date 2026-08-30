#!/usr/bin/env python3
"""Build the publishable AI-audit JSON from evaluation metrics.

Reads runs/evaluation/pass1/metrics.json and pass2/metrics.json from the
agent workspace and writes a public-safe summary with no full comment text.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT.parent / "agent-workspace"
OUT = ROOT / "data" / "public" / "ai_audit.v1.0.json"


def load(pass_name: str) -> dict:
    p = WORK / "runs" / "evaluation" / pass_name / "metrics.json"
    return json.loads(p.read_text(encoding="utf-8"))


def main() -> None:
    p1, p2 = load("pass1"), load("pass2")
    audit = {
        "dataset_version": "v1.0",
        "generated_at": "2026-08-30",
        "evaluation_note": "53 paired records (60 included minus 7 leak-excluded); gold labels from the mentor-reviewed Excel v(2).",
        "pass1": {
            "paired": p1["paired"],
            "missing_ids": p1["missing_ids"],
            "primary_accuracy": p1["primary_accuracy"],
            "macro_f1": p1["macro_f1"],
            "per_label": p1["per_label"],
        },
        "pass2": {
            "paired": p2["paired"],
            "missing_ids": p2["missing_ids"],
            "primary_accuracy": p2["primary_accuracy"],
            "macro_f1": p2["macro_f1"],
            "per_label": p2["per_label"],
        },
        "notes": [
            "人工金标中 H1=0、X0=18；模型 H1=10、X0=4，H1 精确率为 0，X0 召回率 0.11，是最大分歧源。",
            "E1 最稳定（F1 0.78，召回 1.00）；T1 偏弱（F1 0.36–0.50），讽刺类比被模型误判为跨域连接。",
            "第二轮批判性复核未改善整体指标（macro-F1 0.683→0.677），并将 CMT-022 误改（金标 T1）。",
            "分歧与低置信记录见受限文件 runs/evaluation/disagreement_review.csv，学生需填写最终决定。",
        ],
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote public AI audit -> {OUT}")


if __name__ == "__main__":
    main()
