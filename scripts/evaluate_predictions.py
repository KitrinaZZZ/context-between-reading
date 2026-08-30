#!/usr/bin/env python3
import argparse, csv, json
from collections import Counter
from pathlib import Path

LABELS = ["B1","F1","C1","T1","E1","P1","D1","U1","H1","X0"]
def load(path):
    rows = [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
    return {r["record_id"]: r for r in rows}

p = argparse.ArgumentParser()
p.add_argument("--gold", required=True); p.add_argument("--pred", required=True); p.add_argument("--out", required=True)
a = p.parse_args(); gold, pred = load(a.gold), load(a.pred)
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
missing = sorted(set(gold) - set(pred)); extra = sorted(set(pred) - set(gold))
paired = [(rid, gold[rid], pred[rid]) for rid in sorted(set(gold) & set(pred))]
correct = sum(g["primary_code"] == p_["primary_code"] for _, g, p_ in paired)
scores = {}
for label in LABELS:
    tp = sum(g["primary_code"] == label and p_["primary_code"] == label for _, g, p_ in paired)
    fp = sum(g["primary_code"] != label and p_["primary_code"] == label for _, g, p_ in paired)
    fn = sum(g["primary_code"] == label and p_["primary_code"] != label for _, g, p_ in paired)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    scores[label] = {"precision": precision, "recall": recall, "f1": f1, "support": tp + fn}
active = [v["f1"] for v in scores.values() if v["support"]]
report = {"paired": len(paired), "missing_ids": missing, "extra_ids": extra, "primary_accuracy": correct / len(paired) if paired else 0.0, "macro_f1": sum(active)/len(active) if active else 0.0, "per_label": scores}
(out / "metrics.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
with (out / "disagreement.csv").open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(["record_id","gold_primary","pred_primary","confidence","pred_rationale","pred_evidence"])
    for rid, g, p_ in paired:
        if g["primary_code"] != p_["primary_code"] or float(p_.get("confidence", 0)) < .70:
            w.writerow([rid, g["primary_code"], p_["primary_code"], p_.get("confidence"), p_.get("rationale",""), p_.get("evidence_excerpt","")])
with (out / "confusion_matrix.csv").open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(["gold\\pred", *LABELS])
    counts = Counter((g["primary_code"], p_["primary_code"]) for _, g, p_ in paired)
    for gl in LABELS: w.writerow([gl, *[counts[(gl, pl)] for pl in LABELS]])
print(json.dumps({"primary_accuracy": report["primary_accuracy"], "macro_f1": report["macro_f1"], "paired": len(paired), "missing": len(missing)}, ensure_ascii=False))
