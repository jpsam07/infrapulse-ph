"""Command-line interface for InfraPulse PH."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import duckdb

from infrapulse.api import export_openapi_schema
from infrapulse.eval import (
    DEFAULT_BASELINE_PATH,
    DEFAULT_BLIND_SAMPLE_PATH,
    DEFAULT_EVAL_SET,
    check_eval_regression,
    run_evaluation,
    score_blind_sample,
    write_blind_sample,
    write_eval_report,
)
from infrapulse.export import export_bi_artifacts
from infrapulse.features import export_feature_snapshot
from infrapulse.fetch import SourceFetchError
from infrapulse.ingest_dlt import ingest_raw_batch_dlt
from infrapulse.lakehouse import compact_and_vacuum, export_lakehouse_delta_and_iceberg
from infrapulse.ml_risk import (
    DEFAULT_ML_BASELINE_PATH,
    check_ml_regression,
    train_and_evaluate_delay_risk,
)
from infrapulse.notebook_export import (
    DEFAULT_EVAL_BASELINE,
    DEFAULT_GOLD_WEB_DIR,
    DEFAULT_NOTEBOOK_SOURCE,
    DEFAULT_STAGING_DIR,
    DEFAULT_WASM_OUTPUT_DIR,
    export_wasm_notebook,
)
from infrapulse.refresh import ImplausibleChangeError, refresh_sources
from infrapulse.search import (
    DEFAULT_EVAL_CORPUS_PATH,
    DEFAULT_SEARCH_BASELINE_PATH,
    DEFAULT_SEARCH_MODE,
    DEFAULT_SEARCH_QUERIES_PATH,
    check_search_regression,
    fuse_hybrid_rankings,
    get_embedding_provider,
    load_documents_from_duckdb,
    rank_bm25,
    run_search_evaluation,
)
from infrapulse.semantic import (
    DEFAULT_FEEDBACK_JSONL_PATH,
    resolve_serving_relations,
    sync_human_review_feedback,
)
from infrapulse.templates import run_medallion_template
from infrapulse.triage import TriageInput, triage_project
from infrapulse.warehouse import build_warehouse

DEFAULT_RAW_DIR = Path("data/raw")
DEFAULT_DB_PATH = Path("data/warehouse/infrapulse.duckdb")
DEFAULT_EXPORT_DIR = Path("data/exports")
DEFAULT_LAKEHOUSE_DIR = Path("data/lakehouse")


def cmd_report(db_path: Path) -> None:
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        print("=== DATA QUALITY SUMMARY ===")
        for rule, sev, cnt in con.execute(
            "SELECT rule_name, severity, COUNT(*) FROM dq_findings GROUP BY 1, 2 ORDER BY 3 DESC"
        ).fetchall():
            print(f"  [{sev}] {rule}: {cnt}")

        print("\n=== SAMPLE REAL PSGC REGION/PROVINCE MISMATCHES ===")
        for row in con.execute(
            """
            SELECT contract_id, region_key, province_reported, psgc_expected_region_key,
                   LEFT(project_description, 75)
            FROM silver_flood_projects
            WHERE has_psgc_region_mismatch
            LIMIT 5
            """
        ).fetchall():
            print(f"  {row[0]} | Reported {row[1]} / {row[2]} (PSGC: {row[3]}) | {row[4]}")

        relations = resolve_serving_relations(con)
        print(f"\n=== TOP 5 REGIONS BY FLOOD CONTROL SPEND ({relations['semantic_source']}) ===")
        for row in con.execute(
            f"""
            SELECT spend_rank, region_key, project_count, total_contract_cost_php,
                   national_spend_share_pct, psgc_mismatch_count
            FROM {relations['regional_summary']}
            LIMIT 5
            """
        ).fetchall():
            print(
                f"  #{row[0]} {row[1]}: {row[2]} projects | PHP {row[3]:,.2f} "
                f"({row[4]}% share) | {row[5]} PSGC mismatches"
            )
    finally:
        con.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="InfraPulse PH CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_fetch = sub.add_parser("fetch", help="Download real public PH datasets into data/raw")
    p_fetch.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    p_fetch.add_argument(
        "--published",
        default=str(DEFAULT_EXPORT_DIR / "web"),
        help="Folder or URL with the last published summary.json and refresh.json, to compare with",
    )
    p_fetch.add_argument("--commit", default=None, help="Code version. A different published version needs a new build")
    p_fetch.add_argument("--accept-sha256", default=None, help="Accept an implausible change in the file with this hash")
    p_fetch.add_argument(
        "--allow-unreadable", action="store_true", help="Continue without comparing if the published data cannot be read"
    )
    p_fetch.add_argument("--always-build", action="store_true", help="Ask for a new build even if nothing changed")

    p_build = sub.add_parser("build", help="Build DuckDB Bronze/Silver/Gold warehouse with DQ gate")
    p_build.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    p_build.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    p_build.add_argument("--batch-id", default=None)
    p_build.add_argument("--enforce-sla", action="store_true", help="Fail build on blocking DQ SLA violations")
    p_build.add_argument(
        "--openlineage-path",
        type=Path,
        default=None,
        help="Optional JSONL path for runtime OpenLineage v2 events",
    )
    p_build.add_argument(
        "--use-dlt",
        action="store_true",
        help="Run dlt incremental merge ingestion before warehouse build",
    )

    p_tpl = sub.add_parser(
        "run-template",
        help="Execute a config-driven reusable medallion ETL template YAML specification",
    )
    p_tpl.add_argument(
        "--spec",
        type=Path,
        default=Path("contracts/pipelines/flood_control_medallion.yaml"),
    )
    p_tpl.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    p_tpl.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    p_tpl.add_argument("--lakehouse-dir", type=Path, default=None)
    p_tpl.add_argument("--openlineage-path", type=Path, default=None)
    p_tpl.add_argument("--batch-id", default=None)

    p_rep = sub.add_parser("report", help="Print Data Quality and Regional KPI summary")
    p_rep.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)

    p_exp = sub.add_parser("export-bi", help="Export partitioned Parquet, BI CSVs, lineage, and static web JSON")
    p_exp.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    p_exp.add_argument("--export-dir", type=Path, default=DEFAULT_EXPORT_DIR)
    p_exp.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    p_exp.add_argument(
        "--require-dbt",
        action="store_true",
        help="Fail if governed dbt Gold marts are not materialized",
    )

    p_sync = sub.add_parser(
        "sync-feedback",
        help="Reverse ETL resolved human-review labels into DuckDB Gold overrides and eval/feedback_labels.jsonl",
    )
    p_sync.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    p_sync.add_argument("--feedback-jsonl", type=Path, default=DEFAULT_FEEDBACK_JSONL_PATH)

    p_cmp = sub.add_parser(
        "compact-lakehouse",
        help="Compact small Parquet files and vacuum obsolete snapshots on a Delta Lake table",
    )
    p_cmp.add_argument("--delta-table", type=Path, required=True)
    p_cmp.add_argument("--retention-hours", type=int, default=168)
    p_cmp.add_argument("--dry-run", action="store_true")

    p_dlt = sub.add_parser("ingest-dlt", help="Ingest raw BetterGov CSV via dlt incremental merge state")
    p_dlt.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    p_dlt.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    p_dlt.add_argument("--batch-id", default=None)

    p_lh = sub.add_parser(
        "export-lakehouse",
        help="Export Bronze, Silver, and Gold tables to zero-JVM Delta Lake (delta-rs) + Iceberg metadata",
    )
    p_lh.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    p_lh.add_argument("--lakehouse-dir", type=Path, default=DEFAULT_LAKEHOUSE_DIR)
    p_lh.add_argument("--no-iceberg", action="store_true", help="Skip Iceberg metadata export")

    p_tri = sub.add_parser("triage", help="Classify a project description and evaluate HITL escalation")
    p_tri.add_argument("--description", required=True)
    p_tri.add_argument("--type-of-work", default="")
    p_tri.add_argument("--provider", default="offline")

    p_eval = sub.add_parser("eval", help="Run offline 150-row AI evaluation and optional regression check")
    p_eval.add_argument("--eval-set", type=Path, default=DEFAULT_EVAL_SET)
    p_eval.add_argument("--provider", default="offline")
    p_eval.add_argument("--write-baseline", type=Path, default=None)
    p_eval.add_argument("--check-baseline", type=Path, default=None)

    p_bs = sub.add_parser("blind-sample", help="Write an unlabeled random sample to label without model output")
    p_bs.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    p_bs.add_argument("--out", type=Path, default=DEFAULT_BLIND_SAMPLE_PATH)
    p_bs.add_argument("--size", type=int, default=150)

    p_sb = sub.add_parser("score-blind", help="Score the classifier against completed blind labels")
    p_sb.add_argument("--sample", type=Path, default=DEFAULT_BLIND_SAMPLE_PATH)
    p_sb.add_argument("--write-baseline", type=Path, default=None)

    p_es = sub.add_parser("eval-search", help="Run offline Hybrid Semantic Search IR eval (Recall@5, MRR, NDCG@5)")
    p_es.add_argument("--queries", type=Path, default=DEFAULT_SEARCH_QUERIES_PATH)
    p_es.add_argument("--corpus", type=Path, default=DEFAULT_EVAL_CORPUS_PATH)
    p_es.add_argument("--db-path", type=Path, default=None, help="Optional DuckDB path for full-corpus IR eval")
    p_es.add_argument("--provider", default="offline")
    p_es.add_argument("--write-baseline", type=Path, default=None)
    p_es.add_argument("--check-baseline", type=Path, default=None)

    p_eml = sub.add_parser(
        "eval-ml",
        help="Train and evaluate leakage-free Classical Tabular ML Severe Delay Risk model",
    )
    p_eml.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    p_eml.add_argument("--feature-parquet", type=Path, default=None)
    p_eml.add_argument("--write-baseline", type=Path, default=None)
    p_eml.add_argument("--check-baseline", type=Path, default=None)

    p_srch = sub.add_parser("search", help="Search DuckDB projects with BM25 (default) or hybrid BM25 + dense + RRF")
    p_srch.add_argument("--mode", choices=("bm25", "hybrid"), default=DEFAULT_SEARCH_MODE)
    p_srch.add_argument("--q", required=True)
    p_srch.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    p_srch.add_argument("--region-key", default=None)
    p_srch.add_argument("--limit", type=int, default=10)
    p_srch.add_argument("--provider", default="offline")

    p_feat = sub.add_parser("export-features", help="Export Delta-pinned ML feature snapshot with MLflow logging")
    p_feat.add_argument("--delta-table", type=Path, default=DEFAULT_LAKEHOUSE_DIR / "gold" / "fact_flood_projects")
    p_feat.add_argument("--out-dir", type=Path, default=Path("data/features"))
    p_feat.add_argument("--delta-version", type=int, default=None)
    p_feat.add_argument("--mlflow-receipt-path", type=Path, default=None)

    p_oas = sub.add_parser("export-openapi", help="Write FastAPI OpenAPI JSON schema")
    p_oas.add_argument("--out", type=Path, default=Path("docs/openapi.json"))

    p_nb = sub.add_parser(
        "export-notebook",
        help="Build browser-executed Marimo html-wasm notebook from verified Gold JSON exports",
    )
    p_nb.add_argument("--source", type=Path, default=DEFAULT_NOTEBOOK_SOURCE)
    p_nb.add_argument("--gold-web-dir", type=Path, default=DEFAULT_GOLD_WEB_DIR)
    p_nb.add_argument("--eval-path", type=Path, default=DEFAULT_EVAL_BASELINE)
    p_nb.add_argument("--staging-dir", type=Path, default=DEFAULT_STAGING_DIR)
    p_nb.add_argument("--output-dir", type=Path, default=DEFAULT_WASM_OUTPUT_DIR)

    args = parser.parse_args()
    if args.cmd == "fetch":
        try:
            refreshed = refresh_sources(
                args.raw_dir,
                args.published,
                commit=args.commit,
                accept_sha256=args.accept_sha256 or None,
                allow_unreadable=args.allow_unreadable,
                always_build=args.always_build,
            )
        except (SourceFetchError, ImplausibleChangeError, ValueError) as exc:
            raise SystemExit(f"infrapulse fetch FAILED, no file was changed. {exc}") from exc
        print(json.dumps(refreshed, indent=2))
    elif args.cmd == "build":
        summary = build_warehouse(
            args.raw_dir,
            args.db_path,
            batch_id=args.batch_id,
            enforce_sla=args.enforce_sla,
            openlineage_path=args.openlineage_path,
            use_dlt=args.use_dlt,
        )
        print(json.dumps(summary, indent=2))
    elif args.cmd == "run-template":
        result = run_medallion_template(
            args.spec,
            args.raw_dir,
            args.db_path,
            lakehouse_dir=args.lakehouse_dir,
            batch_id=args.batch_id,
            openlineage_path=args.openlineage_path,
        )
        print(json.dumps(result, indent=2))
    elif args.cmd == "report":
        cmd_report(args.db_path)
    elif args.cmd == "export-bi":
        result = export_bi_artifacts(
            args.db_path,
            args.export_dir,
            raw_dir=args.raw_dir,
            require_dbt=args.require_dbt,
        )
        print(json.dumps(result, indent=2))
    elif args.cmd == "sync-feedback":
        result = sync_human_review_feedback(
            args.db_path,
            feedback_jsonl_path=args.feedback_jsonl,
        )
        print(json.dumps(result, indent=2))
    elif args.cmd == "compact-lakehouse":
        result = compact_and_vacuum(
            args.delta_table,
            retention_hours=args.retention_hours,
            dry_run=args.dry_run,
        )
        print(json.dumps(result, indent=2))
    elif args.cmd == "ingest-dlt":
        result = ingest_raw_batch_dlt(args.raw_dir, args.db_path, batch_id=args.batch_id)
        print(json.dumps(result, indent=2))
    elif args.cmd == "export-lakehouse":
        result = export_lakehouse_delta_and_iceberg(
            args.db_path,
            args.lakehouse_dir,
            export_iceberg=not args.no_iceberg,
        )
        print(json.dumps(result, indent=2))
    elif args.cmd == "triage":
        res = triage_project(
            TriageInput(project_description=args.description, type_of_work=args.type_of_work),
            provider=args.provider,
        )
        print(res.model_dump_json(indent=2))
    elif args.cmd == "eval":
        report = run_evaluation(eval_path=args.eval_set, provider=args.provider)
        if args.write_baseline:
            write_eval_report(report, args.write_baseline)
        if args.check_baseline or DEFAULT_BASELINE_PATH.is_file():
            bpath = args.check_baseline or DEFAULT_BASELINE_PATH
            report["regression_check"] = check_eval_regression(report, baseline_path=bpath)
        print(json.dumps(report, indent=2))
    elif args.cmd == "blind-sample":
        written = write_blind_sample(args.db_path, args.out, size=args.size)
        print(json.dumps({"path": str(args.out), "rows": written}, indent=2))
    elif args.cmd == "score-blind":
        blind_report = score_blind_sample(args.sample)
        if args.write_baseline:
            write_eval_report(blind_report, args.write_baseline)
        print(json.dumps(blind_report, indent=2))
    elif args.cmd == "eval-search":
        report = run_search_evaluation(
            queries_path=args.queries,
            corpus_path=args.corpus,
            db_path=args.db_path,
            provider=args.provider,
        )
        if args.write_baseline:
            args.write_baseline.parent.mkdir(parents=True, exist_ok=True)
            args.write_baseline.write_text(json.dumps(report, indent=2), encoding="utf-8")
        if args.check_baseline or DEFAULT_SEARCH_BASELINE_PATH.is_file():
            bpath = args.check_baseline or DEFAULT_SEARCH_BASELINE_PATH
            report["regression_check"] = check_search_regression(report, baseline_path=bpath)
        print(json.dumps(report, indent=2))
    elif args.cmd == "eval-ml":
        ml_report = train_and_evaluate_delay_risk(
            db_path=None if args.feature_parquet else args.db_path,
            feature_parquet_path=args.feature_parquet,
        )
        payload = ml_report.model_dump()
        if args.write_baseline:
            args.write_baseline.parent.mkdir(parents=True, exist_ok=True)
            args.write_baseline.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        if args.check_baseline or DEFAULT_ML_BASELINE_PATH.is_file():
            bpath = args.check_baseline or DEFAULT_ML_BASELINE_PATH
            if bpath.is_file():
                payload["regression_check"] = check_ml_regression(ml_report, baseline_path=bpath)
        print(json.dumps(payload, indent=2))
    elif args.cmd == "search":
        docs = load_documents_from_duckdb(args.db_path)
        if args.region_key:
            docs = [d for d in docs if d.region_key == args.region_key]
        if args.mode == "hybrid":
            embedder = get_embedding_provider(args.provider)
            doc_embs = embedder.embed_batch([d.searchable_text() for d in docs])
            hits = fuse_hybrid_rankings(args.q, docs, doc_embs, embedder.embed(args.q), limit=args.limit)
        else:
            hits = rank_bm25(args.q, docs, limit=args.limit)
        print(json.dumps({"query": args.q, "mode": args.mode, "count": len(hits), "items": [h.model_dump() for h in hits]}, indent=2))
    elif args.cmd == "export-features":
        receipt = export_feature_snapshot(
            args.delta_table,
            args.out_dir,
            delta_version=args.delta_version,
            mlflow_receipt_path=args.mlflow_receipt_path,
        )
        print(receipt.model_dump_json(indent=2))
    elif args.cmd == "export-openapi":
        out = export_openapi_schema(args.out)
        print(json.dumps({"openapi_path": str(out)}, indent=2))
    elif args.cmd == "export-notebook":
        result = export_wasm_notebook(
            source_notebook=args.source,
            gold_web_dir=args.gold_web_dir,
            eval_path=args.eval_path,
            staging_dir=args.staging_dir,
            output_dir=args.output_dir,
        )
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
