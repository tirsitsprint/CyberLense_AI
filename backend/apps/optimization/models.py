import uuid

from django.conf import settings
from django.db import models

from apps.vulnerabilities.models import VulnerabilityFinding


class RemediationPlan(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=160)
    strategy = models.CharField(max_length=40, default="genetic_algorithm")
    budget_hours = models.FloatField()
    fitness_weights = models.JSONField(default=dict)
    ga_config = models.JSONField(default=dict)
    random_seed = models.IntegerField(default=42)
    total_fitness = models.FloatField(default=0.0)
    baseline_severity_fitness = models.FloatField(default=0.0)
    baseline_ratio_fitness = models.FloatField(default=0.0)
    total_hours_used = models.FloatField(default=0.0)
    assumptions_summary = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="remediation_plans"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class RemediationPlanItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plan = models.ForeignKey(RemediationPlan, on_delete=models.CASCADE, related_name="items")
    finding = models.ForeignKey(VulnerabilityFinding, on_delete=models.CASCADE, related_name="plan_items")
    selected = models.BooleanField(default=False)
    execution_order = models.IntegerField(null=True, blank=True)
    risk_value = models.FloatField(default=0.0)
    rationale = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        ordering = ["-selected", "execution_order", "-risk_value"]
        unique_together = ("plan", "finding")
