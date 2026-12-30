"""Automated tests covering auth/RBAC, assets, vulnerability import validation,
RAG grounding & abstention, anomaly review API, and GA optimizer constraints.
"""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.anomalies.models import AnomalyRecord, MLExperiment
from apps.assets.models import Asset
from apps.knowledge_assistant.models import KnowledgeDocument
from apps.knowledge_assistant.rag_service import answer_question, index_document
from apps.optimization.ga_optimizer import CandidateFinding, optimize_remediation_plan
from apps.vulnerabilities.models import VulnerabilityFinding


@pytest.fixture
def users(db):
    admin = User.objects.create_user(username="t_admin", password="Password123!", role=User.Role.ADMIN)
    analyst = User.objects.create_user(username="t_analyst", password="Password123!", role=User.Role.ANALYST)
    viewer = User.objects.create_user(username="t_viewer", password="Password123!", role=User.Role.VIEWER)
    return {"admin": admin, "analyst": analyst, "viewer": viewer}


@pytest.mark.django_db
def test_auth_required_and_rbac(users):
    client = APIClient()
    # Unauthenticated blocked
    assert client.get("/api/assets/").status_code == 401

    # Viewer can read but cannot create assets
    client.force_authenticate(user=users["viewer"])
    assert client.get("/api/assets/").status_code == 200
    assert client.post("/api/assets/", {"name": "srv-1"}).status_code == 403

    # Analyst can create assets
    client.force_authenticate(user=users["analyst"])
    r = client.post("/api/assets/", {"name": "srv-1", "asset_type": "server", "environment": "lab", "criticality": 4})
    assert r.status_code == 201
    assert Asset.objects.filter(name="srv-1").exists()


@pytest.mark.django_db
def test_vulnerability_import_validation(users):
    client = APIClient()
    client.force_authenticate(user=users["analyst"])

    bad_csv = "title,asset_name,severity,cvss_like_score,business_impact,estimated_hours,criticality\nBadItem,host-a,extreme,15,5,2,3\n"
    r_bad = client.post("/api/vulnerabilities/import/", {"csv_text": bad_csv}, format="json")
    assert r_bad.status_code == 400
    assert len(r_bad.data["errors"]) == 1
    assert VulnerabilityFinding.objects.count() == 0

    good_csv = (
        "external_ref,title,asset_name,asset_type,environment,criticality,severity,cvss_like_score,business_impact,estimated_hours,status\n"
        "V-1,Outdated TLS,portal-1,web_app,production,4,high,7.8,8.0,3.0,open\n"
        "V-2,Weak SSH,jump-1,server,production,5,critical,9.1,9.0,4.0,open\n"
    )
    r_good = client.post("/api/vulnerabilities/import/", {"csv_text": good_csv}, format="json")
    assert r_good.status_code == 201
    assert r_good.data["created"] == 2
    assert VulnerabilityFinding.objects.count() == 2


@pytest.mark.django_db
def test_anomaly_record_human_review_flow(users):
    exp = MLExperiment.objects.create(
        name="test_ae",
        experiment_type=MLExperiment.ExperimentType.ANOMALY_DENSE,
        dataset_name="synthetic_v1",
        bottleneck_size=8,
        threshold_value=1.25,
        threshold_method="val_p97",
    )
    rec = AnomalyRecord.objects.create(
        experiment=exp,
        record_ref="NET-001",
        reconstruction_error=2.8,
        is_flagged=True,
        ground_truth_label="normal",
        feature_summary={"scenario": "benign_backup"},
    )
    client = APIClient()
    client.force_authenticate(user=users["analyst"])
    r = client.patch(
        f"/api/anomalies/records/{rec.id}/",
        {"review_status": "benign", "analyst_notes": "Confirmed scheduled nightly backup."},
        format="json",
    )
    assert r.status_code == 200
    rec.refresh_from_db()
    assert rec.review_status == "benign"
    assert "backup" in rec.analyst_notes


@pytest.mark.django_db
def test_rag_grounded_and_unsupported_abstention(users):
    doc = KnowledgeDocument.objects.create(
        title="Access Control Policy",
        doc_type=KnowledgeDocument.DocType.POLICY,
        source_name="ac.md",
        content=(
            "## Multi-Factor Authentication\n"
            "MFA is mandatory for all administrative dashboards, VPN portals, and privileged SSH remote access.\n\n"
            "## Offboarding\n"
            "Departing staff accounts must be disabled within 24 hours of offboarding.\n"
        ),
        is_approved=True,
        uploaded_by=users["admin"],
    )
    assert index_document(doc) >= 2

    grounded = answer_question("When is MFA mandatory for administrative dashboards and SSH?")
    assert grounded["grounded"] is True
    assert len(grounded["citations"]) >= 1
    assert grounded["citations"][0]["document_title"] == "Access Control Policy"

    unsupported = answer_question("What is the cafeteria lunch schedule on Fridays?")
    assert unsupported["grounded"] is False
    assert unsupported["citations"] == []
    assert "do not contain enough supporting evidence" in unsupported["answer"]

    # Non-admin cannot upload new knowledge documents
    client = APIClient()
    client.force_authenticate(user=users["analyst"])
    r = client.post("/api/knowledge/documents/", {"title": "Unapproved", "content": "test"})
    assert r.status_code == 403


def test_ga_optimizer_constraints_and_repeatability():
    items = [
        CandidateFinding("1", "R1", "Runtime upgrade", "high", 7.4, 3, 6.5, 6.0, ""),
        CandidateFinding("2", "R2", "App library patch", "medium", 6.8, 3, 6.0, 3.0, "R1"),
        CandidateFinding("3", "R3", "MFA on admin", "critical", 9.0, 5, 9.5, 5.0, ""),
        CandidateFinding("4", "R4", "Low banner fix", "low", 3.5, 1, 2.0, 1.0, ""),
        CandidateFinding("5", "R5", "DB patch", "high", 8.2, 5, 9.0, 7.0, ""),
    ]
    res1 = optimize_remediation_plan(items, budget_hours=12.0, random_seed=42)
    res2 = optimize_remediation_plan(items, budget_hours=12.0, random_seed=42)
    assert res1["total_fitness"] == res2["total_fitness"]
    assert res1["total_hours_used"] <= 12.0 + 1e-6
    assert res1["feasible"] is True

    by_ref = {it["external_ref"]: it for it in res1["items"]}
    # If dependent R2 is selected, prerequisite R1 MUST also be selected
    if by_ref["R2"]["selected"]:
        assert by_ref["R1"]["selected"] is True

    # Edge case: zero budget
    zero = optimize_remediation_plan(items, budget_hours=0.0)
    assert zero["total_hours_used"] == 0.0
    assert zero["total_fitness"] == 0.0
