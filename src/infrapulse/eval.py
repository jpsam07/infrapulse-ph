"""Offline evaluation harness for InfraPulse PH 6-class work-type triage."""

from __future__ import annotations

import datetime as dt
import json
from collections import Counter
from pathlib import Path
from typing import Any

from infrapulse.triage import WORK_TYPE_CLASSES, TriageInput, triage_project

DEFAULT_EVAL_SET = Path("eval/labeled_projects.jsonl")
DEFAULT_BASELINE_PATH = Path("eval/baseline.json")


def load_eval_dataset(eval_path: Path = DEFAULT_EVAL_SET) -> list[dict[str, Any]]:
    """Load the stratified 150-row real-project JSONL evaluation set."""
    rows: list[dict[str, Any]] = []
    for line in eval_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def run_evaluation(
    eval_path: Path = DEFAULT_EVAL_SET,
    provider: str = "offline",
) -> dict[str, Any]:
    """Run triage across the labeled evaluation set and compute full classification metrics."""
    rows = load_eval_dataset(eval_path)
    labels: list[str] = list(WORK_TYPE_CLASSES)
    label_to_idx = {lbl: idx for idx, lbl in enumerate(labels)}
    matrix: list[list[int]] = [[0 for _ in labels] for _ in labels]

    tp: Counter[str] = Counter()
    fp: Counter[str] = Counter()
    fn: Counter[str] = Counter()
    support: Counter[str] = Counter()
    escalation_triggers: Counter[str] = Counter()

    correct = 0
    escalated_count = 0
    confidence_records: list[tuple[float, int]] = []
    errors: list[dict[str, Any]] = []

    for row in rows:
        gold = str(row["gold_label"])
        inp = TriageInput(
            global_id=row.get("global_id"),
            contract_id=row.get("contract_id"),
            project_description=str(row["project_description"]),
            type_of_work=str(row.get("type_of_work", "")),
            region_key=str(row.get("region_key", "UNKNOWN")),
            abc_php=row.get("abc_php"),
            contract_cost_php=row.get("contract_cost_php"),
            has_psgc_region_mismatch=bool(row.get("has_psgc_region_mismatch", False)),
        )
        res = triage_project(inp, provider=provider)
        pred = res.predicted_class

        support[gold] += 1
        matrix[label_to_idx[gold]][label_to_idx[pred]] += 1

        is_correct = 1 if pred == gold else 0
        confidence_records.append((res.confidence, is_correct))

        if pred == gold:
            correct += 1
            tp[gold] += 1
        else:
            fp[pred] += 1
            fn[gold] += 1
            errors.append(
                {
                    "global_id": row.get("global_id"),
                    "contract_id": row.get("contract_id"),
                    "gold_label": gold,
                    "predicted_class": pred,
                    "confidence": res.confidence,
                    "project_description": row.get("project_description"),
                    "rationale": res.rationale,
                }
            )

        if res.needs_human_review:
            escalated_count += 1
            for reason in res.escalation_reasons:
                key = reason.split(" ", 1)[0]
                escalation_triggers[key] += 1

    total = len(rows)
    accuracy = round(correct / total, 4) if total > 0 else 0.0

    per_class: dict[str, dict[str, Any]] = {}
    f1_scores: list[float] = []
    weighted_f1_sum = 0.0
    for lbl in labels:
        p = tp[lbl] / (tp[lbl] + fp[lbl]) if (tp[lbl] + fp[lbl]) > 0 else 0.0
        r = tp[lbl] / (tp[lbl] + fn[lbl]) if (tp[lbl] + fn[lbl]) > 0 else 0.0
        f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0
        per_class[lbl] = {
            "precision": round(p, 4),
            "recall": round(r, 4),
            "f1": round(f1, 4),
            "support": support[lbl],
        }
        f1_scores.append(f1)
        weighted_f1_sum += f1 * support[lbl]

    macro_f1 = round(sum(f1_scores) / len(labels), 4) if labels else 0.0
    weighted_f1 = round(weighted_f1_sum / total, 4) if total > 0 else 0.0

    # Expected Calibration Error (5 bins across [0.5, 1.0])
    bins = [(0.0, 0.6), (0.6, 0.7), (0.7, 0.8), (0.8, 0.9), (0.9, 1.01)]
    ece = 0.0
    calibration_bins: list[dict[str, Any]] = []
    for lo, hi in bins:
        bucket = [(c, y) for c, y in confidence_records if lo <= c < hi]
        if bucket:
            avg_conf = sum(c for c, _ in bucket) / len(bucket)
            emp_acc = sum(y for _, y in bucket) / len(bucket)
            ece += (len(bucket) / total) * abs(emp_acc - avg_conf)
            calibration_bins.append(
                {
                    "range": f"{lo:.1f}-{min(hi, 1.0):.1f}",
                    "count": len(bucket),
                    "avg_confidence": round(avg_conf, 4),
                    "empirical_accuracy": round(emp_acc, 4),
                }
            )

    return {
        "evaluated_at_utc": dt.datetime.now(dt.UTC).isoformat(),
        "eval_dataset": str(eval_path),
        "provider": "offline_deterministic" if provider == "offline" else f"llm_{provider}",
        "total_samples": total,
        "accuracy": accuracy,
        "macro_f1": macro_f1,
        "weighted_f1": weighted_f1,
        "expected_calibration_error": round(ece, 4),
        "escalation_count": escalated_count,
        "escalation_rate_pct": round((100.0 * escalated_count / total), 2) if total > 0 else 0.0,
        "escalation_triggers": dict(escalation_triggers),
        "per_class": per_class,
        "confusion_matrix": {"labels": labels, "matrix": matrix},
        "calibration_bins": calibration_bins,
        "error_count": len(errors),
        "error_samples": errors[:25],
    }


def check_eval_regression(
    report: dict[str, Any],
    baseline_path: Path = DEFAULT_BASELINE_PATH,
    tolerance: float = 0.01,
) -> dict[str, Any]:
    """Compare current eval metrics against eval/baseline.json and report pass/fail."""
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    macro_delta = round(float(report["macro_f1"]) - float(baseline["macro_f1"]), 4)
    weighted_delta = round(float(report["weighted_f1"]) - float(baseline["weighted_f1"]), 4)
    passed = (macro_delta >= -tolerance) and (weighted_delta >= -tolerance)
    return {
        "passed": passed,
        "tolerance": tolerance,
        "baseline_macro_f1": baseline["macro_f1"],
        "current_macro_f1": report["macro_f1"],
        "macro_f1_delta": macro_delta,
        "baseline_weighted_f1": baseline["weighted_f1"],
        "current_weighted_f1": report["weighted_f1"],
        "weighted_f1_delta": weighted_delta,
    }


def write_eval_report(report: dict[str, Any], out_path: Path) -> Path:
    """Persist an evaluation report JSON file."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return out_path
