"""Offline evaluation harness for InfraPulse PH 6-class work-type triage."""

from __future__ import annotations

import csv
import datetime as dt
import json
import random
from collections import Counter
from pathlib import Path
from typing import Any

from scipy.stats import binomtest
from sklearn.model_selection import StratifiedKFold, StratifiedShuffleSplit

from infrapulse.search import load_documents_from_duckdb
from infrapulse.triage import (
    CONFIDENCE_THRESHOLD,
    WORK_TYPE_CLASSES,
    SupervisedNlpWorkTypeClassifier,
    TriageInput,
    classify_offline,
    triage_project,
)

DEFAULT_EVAL_SET = Path("eval/labeled_projects.jsonl")
DEFAULT_BASELINE_PATH = Path("eval/baseline.json")
DEFAULT_BLIND_SAMPLE_PATH = Path("eval/blind_sample.csv")
DEFAULT_BLIND_REPORT_PATH = Path("eval/blind_baseline.json")
BLIND_LABEL_COLUMNS = ("label", "labeled_by", "label_note")

# The 150 stored labels follow the same keyword logic as Tier 0, so scores measure agreement, not accuracy.
LABEL_PROVENANCE = "rule_derived_not_independently_verified"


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

    report = {
        "evaluated_at_utc": dt.datetime.now(dt.UTC).isoformat(),
        "eval_dataset": str(eval_path),
        "label_provenance": LABEL_PROVENANCE,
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
    if provider in ("offline", "heuristic_rules") and total >= 30:
        report["three_tier_ladder"] = run_three_tier_evaluation(eval_path=eval_path)
    return report


def _compute_classification_summary(
    y_true: list[str],
    y_pred: list[str],
    confidences: list[float],
) -> dict[str, Any]:
    labels = list(WORK_TYPE_CLASSES)
    tp: Counter[str] = Counter()
    fp: Counter[str] = Counter()
    fn: Counter[str] = Counter()
    support: Counter[str] = Counter()
    correct = 0
    for gold, pred in zip(y_true, y_pred, strict=True):
        support[gold] += 1
        if pred == gold:
            correct += 1
            tp[gold] += 1
        else:
            fp[pred] += 1
            fn[gold] += 1
    total = len(y_true)
    per_class: dict[str, dict[str, Any]] = {}
    f1s: list[float] = []
    wf1 = 0.0
    for lbl in labels:
        p = tp[lbl] / (tp[lbl] + fp[lbl]) if (tp[lbl] + fp[lbl]) > 0 else 0.0
        r = tp[lbl] / (tp[lbl] + fn[lbl]) if (tp[lbl] + fn[lbl]) > 0 else 0.0
        f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0
        per_class[lbl] = {"precision": round(p, 4), "recall": round(r, 4), "f1": round(f1, 4), "support": support[lbl]}
        f1s.append(f1)
        wf1 += f1 * support[lbl]

    bins = [(0.0, 0.6), (0.6, 0.7), (0.7, 0.8), (0.8, 0.9), (0.9, 1.01)]
    ece = 0.0
    for lo, hi in bins:
        b = [
            (c, 1 if p == g else 0)
            for c, p, g in zip(confidences, y_pred, y_true, strict=True)
            if lo <= c < hi
        ]
        if b and total > 0:
            ece += (len(b) / total) * abs(sum(y for _, y in b) / len(b) - sum(c for c, _ in b) / len(b))

    return {
        "total_samples": total,
        "accuracy": round(correct / total, 4) if total else 0.0,
        "macro_f1": round(sum(f1s) / len(labels), 4) if labels else 0.0,
        "weighted_f1": round(wf1 / total, 4) if total else 0.0,
        "expected_calibration_error": round(ece, 4),
        "per_class": per_class,
    }


def run_three_tier_evaluation(
    eval_path: Path = DEFAULT_EVAL_SET,
    *,
    n_splits: int = 5,
    test_size: float = 0.30,
) -> dict[str, Any]:
    """Evaluate Tier 0 Heuristic vs Tier 1 Offline Supervised NLP (strict out-of-sample) vs Tier 2 LLM scope."""
    rows = load_eval_dataset(eval_path)
    texts = [
        SupervisedNlpWorkTypeClassifier.compose_text(
            str(r["project_description"]),
            str(r.get("type_of_work", "")),
        )
        for r in rows
    ]
    y_true = [str(r["gold_label"]) for r in rows]
    contract_ids = [str(r.get("contract_id") or r.get("global_id") or idx) for idx, r in enumerate(rows)]

    # Tier 0: Heuristic regex baseline
    t0_preds: list[str] = []
    t0_confs: list[float] = []
    for r in rows:
        res = triage_project(
            TriageInput(
                global_id=r.get("global_id"),
                contract_id=r.get("contract_id"),
                project_description=str(r["project_description"]),
                type_of_work=str(r.get("type_of_work", "")),
            ),
            provider="heuristic_rules",
        )
        t0_preds.append(res.predicted_class)
        t0_confs.append(res.confidence)
    tier0_metrics = _compute_classification_summary(y_true, t0_preds, t0_confs)

    # Tier 1a: Strict 5-fold StratifiedKFold out-of-fold evaluation (zero train-test overlap per fold)
    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)
    oof_preds = [""] * len(rows)
    oof_confs = [0.0] * len(rows)
    fold_disjoint_verified = True
    for train_idx, val_idx in skf.split(texts, y_true):
        train_cids = {contract_ids[i] for i in train_idx}
        val_cids = {contract_ids[i] for i in val_idx}
        if not train_cids.isdisjoint(val_cids):
            fold_disjoint_verified = False
        clf = SupervisedNlpWorkTypeClassifier().fit(
            [texts[i] for i in train_idx],
            [y_true[i] for i in train_idx],
        )
        for i in val_idx:
            pred, conf, _, _ = clf.predict_one(
                str(rows[i]["project_description"]),
                str(rows[i].get("type_of_work", "")),
            )
            oof_preds[i] = pred
            oof_confs[i] = conf

    tier1_cv_metrics = _compute_classification_summary(y_true, oof_preds, oof_confs)

    # Tier 1b: Explicit 70/30 held-out stratified split receipt
    sss = StratifiedShuffleSplit(n_splits=1, test_size=test_size, random_state=42)
    tr_idx, te_idx = next(sss.split(texts, y_true))
    holdout_train_ids = {contract_ids[i] for i in tr_idx}
    holdout_test_ids = {contract_ids[i] for i in te_idx}
    holdout_clf = SupervisedNlpWorkTypeClassifier().fit(
        [texts[i] for i in tr_idx],
        [y_true[i] for i in tr_idx],
    )
    holdout_preds: list[str] = []
    holdout_confs: list[float] = []
    for i in te_idx:
        pred, conf, _, _ = holdout_clf.predict_one(
            str(rows[i]["project_description"]),
            str(rows[i].get("type_of_work", "")),
        )
        holdout_preds.append(pred)
        holdout_confs.append(conf)
    tier1_holdout_metrics = _compute_classification_summary(
        [y_true[i] for i in te_idx],
        holdout_preds,
        holdout_confs,
    )

    # Full-fit top predictive terms for interpretability
    full_clf = SupervisedNlpWorkTypeClassifier().fit(texts, y_true)
    top_terms = {lbl: full_clf.top_terms_for_class(lbl, top_n=6) for lbl in WORK_TYPE_CLASSES}

    # Tier 2: LLM Escalation scope (ambiguous or low-confidence rows from Tier 1 OOF)
    tier2_escalated = sum(
        1
        for pred, conf in zip(oof_preds, oof_confs, strict=True)
        if conf < CONFIDENCE_THRESHOLD or pred == "multi_scope_unclear"
    )

    return {
        "tier_0_heuristic_rules": {
            "label": "Tier 0: Rule-Based Heuristic Baseline (Regex, Non-ML)",
            **tier0_metrics,
        },
        "tier_1_supervised_nlp_ml": {
            "label": "Tier 1: Offline Supervised NLP (TF-IDF word+char n-grams + Logistic Regression)",
            "cv_folds": n_splits,
            "label_provenance": LABEL_PROVENANCE,
            "zero_train_test_overlap_verified": fold_disjoint_verified and holdout_train_ids.isdisjoint(holdout_test_ids),
            "out_of_fold_metrics": tier1_cv_metrics,
            "holdout_split": {
                "train_size": len(tr_idx),
                "test_size": len(te_idx),
                "disjoint_contract_ids": holdout_train_ids.isdisjoint(holdout_test_ids),
                **tier1_holdout_metrics,
            },
            "top_predictive_terms": top_terms,
        },
        "tier_2_llm_escalation": {
            "label": "Tier 2: Optional Pluggable LLM Adapter (Ollama / Gemini / Anthropic)",
            "routing_rule": f"confidence < {CONFIDENCE_THRESHOLD:.2f} or predicted_class == 'multi_scope_unclear'",
            "escalated_from_tier1_count": tier2_escalated,
            "escalated_from_tier1_pct": round(100.0 * tier2_escalated / max(len(rows), 1), 2),
            "prompt_injection_guard": "strict JSON schema + 6-class taxonomy whitelist + human_review_queue fallback",
        },
    }


def write_blind_sample(
    db_path: Path,
    out_path: Path = DEFAULT_BLIND_SAMPLE_PATH,
    *,
    eval_path: Path = DEFAULT_EVAL_SET,
    size: int = 150,
    seed: int = 42,
) -> int:
    """Write a simple random sample with empty label columns and no model output to bias the reader."""
    if out_path.exists():
        raise FileExistsError(f"{out_path} already exists. Move it first so human labels are never overwritten.")
    seen = {str(r.get("contract_id")) for r in load_eval_dataset(eval_path)}
    docs = [d for d in load_documents_from_duckdb(db_path) if d.contract_id not in seen]
    sample = random.Random(seed).sample(docs, min(size, len(docs)))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["contract_id", "project_description", "type_of_work", *BLIND_LABEL_COLUMNS])
        writer.writerows([d.contract_id, d.project_description, d.type_of_work, "", "", ""] for d in sample)
    return len(sample)


def score_blind_sample(
    sample_path: Path = DEFAULT_BLIND_SAMPLE_PATH,
    *,
    eval_path: Path = DEFAULT_EVAL_SET,
) -> dict[str, Any]:
    """Score Tier 0 and Tier 1 against labels added without model output, and report who or what labeled each row."""
    with sample_path.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    blank = [r["contract_id"] for r in rows if not (r["label"].strip() and r["labeled_by"].strip())]
    if blank or not rows:
        raise ValueError(f"{len(blank)} of {len(rows)} rows have no label or labeled_by. Complete them before scoring.")
    y_true = [r["label"].strip() for r in rows]
    unknown = sorted(set(y_true) - set(WORK_TYPE_CLASSES))
    if unknown:
        raise ValueError(f"Unknown label values: {unknown}. Use one of {list(WORK_TYPE_CLASSES)}.")

    train = load_eval_dataset(eval_path)
    tier1 = SupervisedNlpWorkTypeClassifier().fit(
        [
            SupervisedNlpWorkTypeClassifier.compose_text(str(r["project_description"]), str(r.get("type_of_work", "")))
            for r in train
        ],
        [str(r["gold_label"]) for r in train],
    )
    t0 = [classify_offline(r["project_description"], r["type_of_work"]) for r in rows]
    t1 = [tier1.predict_one(r["project_description"], r["type_of_work"]) for r in rows]

    def summarize(predictions: list[tuple[str, float]]) -> dict[str, Any]:
        summary = _compute_classification_summary(y_true, [p[0] for p in predictions], [p[1] for p in predictions])
        hits = sum(p[0] == y for p, y in zip(predictions, y_true, strict=True))
        ci = binomtest(hits, len(rows)).proportion_ci(method="wilson")
        return {**summary, "accuracy_ci_95": [round(ci.low, 4), round(ci.high, 4)]}

    return {
        "label_provenance": "blind_" + "_and_".join(sorted({r["labeled_by"].split(":")[0].strip() for r in rows})),
        "labeled_by": dict(Counter(r["labeled_by"].strip() for r in rows)),
        "sample_size": len(rows),
        "tier_0_heuristic_rules": summarize([(p[0], p[1]) for p in t0]),
        "tier_1_supervised_nlp_ml": summarize([(p[0], p[1]) for p in t1]),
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
