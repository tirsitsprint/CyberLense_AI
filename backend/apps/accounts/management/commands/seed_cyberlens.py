"""Idempotent local demo seed command for CyberLens AI.

Creates demo accounts (local educational use only), imports synthetic sample
vulnerabilities, ingests approved sample knowledge docs, loads Phase 1 & 2
ML experiment reports (if present), and creates one initial GA remediation plan.
"""

from __future__ import annotations

import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from apps.accounts.models import User
from apps.anomalies.models import AnomalyRecord, MLExperiment
from apps.knowledge_assistant.models import KnowledgeDocument
from apps.knowledge_assistant.rag_service import index_document
from apps.optimization.ga_optimizer import CandidateFinding, optimize_remediation_plan
from apps.optimization.models import RemediationPlan, RemediationPlanItem
from apps.vulnerabilities.importer import parse_csv_rows, validate_and_import_rows
from apps.vulnerabilities.models import VulnerabilityFinding

DOC_TYPE_MAP = {
    "access_control_policy.md": ("Access Control Policy (Sample v1.0)", KnowledgeDocument.DocType.POLICY),
    "incident_response_guide.md": ("Incident Response Quick Guide (Sample v1.0)", KnowledgeDocument.DocType.INCIDENT_GUIDE),
    "vulnerability_management_policy.md": ("Vulnerability Management Policy (Sample v1.0)", KnowledgeDocument.DocType.VULN_GUIDANCE),
    "anomaly_monitoring_guidelines.md": ("Anomaly Monitoring & Autoencoder Guide (Sample v1.0)", KnowledgeDocument.DocType.ML_GUIDE),
}


class Command(BaseCommand):
    help = "Seed CyberLens AI with local educational demo data."

    def handle(self, *args, **options):
        repo_root = Path(settings.REPO_ROOT)

        # 1. Demo accounts
        admin_user, _ = User.objects.get_or_create(
            username="admin", defaults={"email": "admin@cyberlens.local", "role": User.Role.ADMIN, "is_staff": True, "is_superuser": True}
        )
        if not admin_user.has_usable_password():
            admin_user.set_password("AdminDemo123!")
            admin_user.save()

        analyst_user, created_a = User.objects.get_or_create(
            username="analyst", defaults={"email": "analyst@cyberlens.local", "role": User.Role.ANALYST}
        )
        if created_a or not analyst_user.has_usable_password():
            analyst_user.set_password("AnalystDemo123!")
            analyst_user.save()

        viewer_user, created_v = User.objects.get_or_create(
            username="viewer", defaults={"email": "viewer@cyberlens.local", "role": User.Role.VIEWER}
        )
        if created_v or not viewer_user.has_usable_password():
            viewer_user.set_password("ViewerDemo123!")
            viewer_user.save()

        # Always ensure known local demo password for freshly created admin
        if not User.objects.get(username="admin").check_password("AdminDemo123!"):
            admin_user.set_password("AdminDemo123!")
            admin_user.save()

        self.stdout.write(self.style.SUCCESS("Seeded demo accounts (admin / analyst / viewer)."))

        # 2. Sample synthetic vulnerabilities
        csv_path = repo_root / "data" / "sample" / "sample_vulnerabilities.csv"
        if csv_path.exists():
            rows = parse_csv_rows(csv_path.read_text(encoding="utf-8"))
            res = validate_and_import_rows(rows, source_type=VulnerabilityFinding.SourceType.SYNTHETIC_SAMPLE, user=analyst_user)
            self.stdout.write(self.style.SUCCESS(f"Imported sample findings: created={res['created']}, updated={res['updated']}"))

        # 3. Sample approved knowledge docs
        docs_dir = repo_root / "data" / "sample" / "knowledge_docs"
        if docs_dir.exists():
            for md_file in sorted(docs_dir.glob("*.md")):
                title, doc_type = DOC_TYPE_MAP.get(md_file.name, (md_file.stem.replace("_", " ").title(), KnowledgeDocument.DocType.OTHER))
                doc, _ = KnowledgeDocument.objects.update_or_create(
                    source_name=md_file.name,
                    defaults={
                        "title": title,
                        "doc_type": doc_type,
                        "version_label": "1.0",
                        "content": md_file.read_text(encoding="utf-8"),
                        "is_approved": True,
                        "uploaded_by": admin_user,
                    },
                )
                n_chunks = index_document(doc)
                self.stdout.write(f"  Indexed '{doc.title}' ({n_chunks} chunks).")

        # 4. Ingest Phase 1 digits autoencoder report
        p1_path = repo_root / "reports" / "evaluations" / "phase1_digits_autoencoder.json"
        if p1_path.exists():
            p1 = json.loads(p1_path.read_text(encoding="utf-8"))
            for run in p1.get("runs", []):
                exp_name = f"digits_ae_b{run['bottleneck_size']}"
                MLExperiment.objects.update_or_create(
                    name=exp_name,
                    defaults={
                        "experiment_type": MLExperiment.ExperimentType.AUTOENCODER_DIGITS,
                        "dataset_name": "digits_autoencoder.csv",
                        "dataset_version": p1.get("dataset_source", "v1")[:64],
                        "random_seed": p1["config"]["seed"],
                        "bottleneck_size": run["bottleneck_size"],
                        "sparsity_config": {"dropout": 0.0, "l1_lambda": 0.0},
                        "parameter_count": run["parameter_count"],
                        "threshold_value": None,
                        "threshold_method": "n/a (foundation reconstruction exercise)",
                        "metrics": {
                            "best_epoch": run["best_epoch"],
                            "best_val_mse": run["best_val_mse"],
                            "test_mse": run["test_mse"],
                            "test_mae": run["test_mae"],
                        },
                        "train_seconds": run["train_seconds"],
                        "inference_ms": run["inference_ms_per_sample"],
                        "disclaimer": p1.get("disclaimer", ""),
                    },
                )
            self.stdout.write(self.style.SUCCESS("Ingested Phase 1 digits autoencoder experiments."))

        # 5. Ingest Phase 2 cybersecurity anomaly & sparsity reports
        p2_path = repo_root / "reports" / "evaluations" / "phase2_anomaly_experiments.json"
        if p2_path.exists():
            p2 = json.loads(p2_path.read_text(encoding="utf-8"))
            for run in p2.get("runs", []):
                exp, _ = MLExperiment.objects.update_or_create(
                    name=run["name"],
                    defaults={
                        "experiment_type": run["experiment_type"],
                        "dataset_name": p2.get("dataset_name", "synthetic_network_activity_v1"),
                        "dataset_version": "v1",
                        "random_seed": p2.get("random_seed", 42),
                        "bottleneck_size": run["bottleneck_size"],
                        "sparsity_config": run["sparsity_config"],
                        "parameter_count": run["parameter_count"],
                        "threshold_value": run["threshold_value"],
                        "threshold_method": run["threshold_method"],
                        "metrics": run["metrics"],
                        "train_seconds": run["train_seconds"],
                        "inference_ms": run["inference_ms_per_sample"],
                        "disclaimer": p2.get("disclaimer", ""),
                    },
                )
                for rec in run.get("sample_records", []):
                    AnomalyRecord.objects.update_or_create(
                        experiment=exp,
                        record_ref=rec["record_ref"],
                        defaults={
                            "reconstruction_error": rec["reconstruction_error"],
                            "is_flagged": rec["is_flagged"],
                            "ground_truth_label": rec["ground_truth_label"],
                            "feature_summary": rec["feature_summary"],
                        },
                    )
            self.stdout.write(self.style.SUCCESS("Ingested Phase 2 anomaly & sparsity experiments."))

        # 6. Initial sample remediation plan (if none exist yet)
        if not RemediationPlan.objects.exists():
            findings = list(VulnerabilityFinding.objects.select_related("asset").filter(status="open"))
            if findings:
                candidates = [
                    CandidateFinding(
                        id=str(f.id),
                        external_ref=f.external_ref,
                        title=f.title,
                        severity=f.severity,
                        cvss_like_score=f.cvss_like_score,
                        asset_criticality=f.asset.criticality,
                        business_impact=f.business_impact,
                        estimated_hours=f.estimated_hours,
                        depends_on_ref=f.depends_on_ref,
                    )
                    for f in findings
                ]
                res = optimize_remediation_plan(candidates, budget_hours=20.0, random_seed=42)
                plan = RemediationPlan.objects.create(
                    name="Initial 20h Sprint Plan (Sample)",
                    strategy="genetic_algorithm",
                    budget_hours=20.0,
                    fitness_weights=res["fitness_weights"],
                    ga_config=res["ga_config"],
                    random_seed=42,
                    total_fitness=res["total_fitness"],
                    baseline_severity_fitness=res["baselines"]["greedy_severity"]["fitness"],
                    baseline_ratio_fitness=res["baselines"]["greedy_risk_effort"]["fitness"],
                    total_hours_used=res["total_hours_used"],
                    assumptions_summary=res["assumptions_summary"],
                    created_by=analyst_user,
                )
                by_id = {str(f.id): f for f in findings}
                RemediationPlanItem.objects.bulk_create(
                    [
                        RemediationPlanItem(
                            plan=plan,
                            finding=by_id[it["finding_id"]],
                            selected=it["selected"],
                            execution_order=it["execution_order"],
                            risk_value=it["risk_value"],
                            rationale=it["rationale"],
                        )
                        for it in res["items"]
                    ]
                )
                self.stdout.write(self.style.SUCCESS("Created initial sample GA remediation plan."))
