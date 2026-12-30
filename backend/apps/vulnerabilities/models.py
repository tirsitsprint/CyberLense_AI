import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.assets.models import Asset


class VulnerabilityFinding(models.Model):
    class Severity(models.TextChoices):
        CRITICAL = "critical", "Critical"
        HIGH = "high", "High"
        MEDIUM = "medium", "Medium"
        LOW = "low", "Low"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        IN_PROGRESS = "in_progress", "In Progress"
        MITIGATED = "mitigated", "Mitigated"
        ACCEPTED_RISK = "accepted_risk", "Accepted Risk"
        FALSE_POSITIVE = "false_positive", "False Positive"

    class SourceType(models.TextChoices):
        MANUAL = "manual", "Manual Entry"
        CSV_IMPORT = "csv_import", "CSV Import"
        JSON_IMPORT = "json_import", "JSON Import"
        SYNTHETIC_SAMPLE = "synthetic_sample", "Synthetic Sample"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name="findings")
    external_ref = models.CharField(max_length=80, blank=True, default="")
    title = models.CharField(max_length=200)
    severity = models.CharField(max_length=16, choices=Severity.choices, default=Severity.MEDIUM)
    cvss_like_score = models.FloatField(default=5.0, validators=[MinValueValidator(0.0), MaxValueValidator(10.0)])
    business_impact = models.FloatField(default=5.0, validators=[MinValueValidator(0.0), MaxValueValidator(10.0)])
    estimated_hours = models.FloatField(default=2.0, validators=[MinValueValidator(0.25)])
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    source_type = models.CharField(max_length=24, choices=SourceType.choices, default=SourceType.MANUAL)
    depends_on_ref = models.CharField(max_length=80, blank=True, default="")
    remediation_notes = models.TextField(blank=True, default="")
    imported_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_findings"
    )

    class Meta:
        ordering = ["-cvss_like_score", "title"]

    def __str__(self) -> str:
        return f"[{self.severity.upper()}] {self.title} ({self.asset.name})"
