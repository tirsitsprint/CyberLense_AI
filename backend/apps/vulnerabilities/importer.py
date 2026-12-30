"""Validated CSV and JSON import logic for authorized vulnerability findings."""

from __future__ import annotations

import csv
import io
from typing import Any

from django.db import transaction

from apps.assets.models import Asset

from .models import VulnerabilityFinding

VALID_SEVERITIES = {choice[0] for choice in VulnerabilityFinding.Severity.choices}
VALID_STATUSES = {choice[0] for choice in VulnerabilityFinding.Status.choices}
VALID_ASSET_TYPES = {choice[0] for choice in Asset.AssetType.choices}
VALID_ENVS = {choice[0] for choice in Asset.Environment.choices}


def parse_csv_rows(content: str) -> list[dict[str, Any]]:
    reader = csv.DictReader(io.StringIO(content.strip()))
    return [dict(row) for row in reader]


def validate_and_import_rows(
    rows: list[dict[str, Any]],
    source_type: str = VulnerabilityFinding.SourceType.CSV_IMPORT,
    user=None,
) -> dict[str, Any]:
    errors: list[dict[str, Any]] = []
    parsed: list[dict[str, Any]] = []

    if not rows:
        return {"created": 0, "updated": 0, "errors": [{"row": 0, "error": "No rows supplied."}]}

    for idx, raw in enumerate(rows, start=1):
        title = str(raw.get("title", "")).strip()
        asset_name = str(raw.get("asset_name", "")).strip()
        if not title:
            errors.append({"row": idx, "error": "Missing required field 'title'."})
            continue
        if not asset_name:
            errors.append({"row": idx, "error": "Missing required field 'asset_name'."})
            continue

        severity = str(raw.get("severity", "medium")).strip().lower()
        if severity not in VALID_SEVERITIES:
            errors.append({"row": idx, "error": f"Invalid severity '{severity}'."})
            continue

        status = str(raw.get("status", "open")).strip().lower() or "open"
        if status not in VALID_STATUSES:
            errors.append({"row": idx, "error": f"Invalid status '{status}'."})
            continue

        try:
            cvss = float(raw.get("cvss_like_score", 5.0))
            impact = float(raw.get("business_impact", 5.0))
            hours = float(raw.get("estimated_hours", 2.0))
            criticality = int(raw.get("criticality", 3))
        except (TypeError, ValueError):
            errors.append({"row": idx, "error": "Numeric fields (cvss_like_score, business_impact, estimated_hours, criticality) must be valid numbers."})
            continue

        if not (0.0 <= cvss <= 10.0):
            errors.append({"row": idx, "error": f"cvss_like_score {cvss} out of range [0, 10]."})
            continue
        if not (0.0 <= impact <= 10.0):
            errors.append({"row": idx, "error": f"business_impact {impact} out of range [0, 10]."})
            continue
        if hours <= 0:
            errors.append({"row": idx, "error": f"estimated_hours {hours} must be > 0."})
            continue
        if not (1 <= criticality <= 5):
            errors.append({"row": idx, "error": f"criticality {criticality} out of range [1, 5]."})
            continue

        asset_type = str(raw.get("asset_type", "server")).strip().lower()
        if asset_type not in VALID_ASSET_TYPES:
            asset_type = "other"
        env = str(raw.get("environment", "production")).strip().lower()
        if env not in VALID_ENVS:
            env = "production"

        parsed.append(
            {
                "external_ref": str(raw.get("external_ref", "")).strip(),
                "title": title,
                "asset_name": asset_name,
                "asset_type": asset_type,
                "environment": env,
                "criticality": criticality,
                "severity": severity,
                "cvss_like_score": cvss,
                "business_impact": impact,
                "estimated_hours": hours,
                "status": status,
                "depends_on_ref": str(raw.get("depends_on_ref", "")).strip(),
                "remediation_notes": str(raw.get("notes", raw.get("remediation_notes", ""))).strip(),
            }
        )

    if errors:
        return {"created": 0, "updated": 0, "errors": errors}

    created = 0
    updated = 0
    with transaction.atomic():
        for item in parsed:
            asset, _ = Asset.objects.get_or_create(
                name=item["asset_name"],
                defaults={
                    "asset_type": item["asset_type"],
                    "environment": item["environment"],
                    "criticality": item["criticality"],
                    "created_by": user,
                },
            )
            defaults = {
                "asset": asset,
                "title": item["title"],
                "severity": item["severity"],
                "cvss_like_score": item["cvss_like_score"],
                "business_impact": item["business_impact"],
                "estimated_hours": item["estimated_hours"],
                "status": item["status"],
                "source_type": source_type,
                "depends_on_ref": item["depends_on_ref"],
                "remediation_notes": item["remediation_notes"],
            }
            if item["external_ref"]:
                _, was_created = VulnerabilityFinding.objects.update_or_create(
                    external_ref=item["external_ref"], defaults=defaults
                )
            else:
                VulnerabilityFinding.objects.create(**defaults)
                was_created = True
            if was_created:
                created += 1
            else:
                updated += 1

    return {"created": created, "updated": updated, "errors": []}
