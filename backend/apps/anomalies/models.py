import uuid

from django.db import models


class MLExperiment(models.Model):
    class ExperimentType(models.TextChoices):
        AUTOENCODER_DIGITS = "autoencoder_digits", "Digits Autoencoder (Foundation)"
        ANOMALY_DENSE = "anomaly_dense", "Cyber Anomaly (Dense)"
        ANOMALY_SPARSE = "anomaly_sparse", "Cyber Anomaly (Sparse / Regularized)"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120, unique=True)
    experiment_type = models.CharField(max_length=32, choices=ExperimentType.choices)
    dataset_name = models.CharField(max_length=120)
    dataset_version = models.CharField(max_length=64, default="v1")
    random_seed = models.IntegerField(default=42)
    bottleneck_size = models.IntegerField()
    sparsity_config = models.JSONField(default=dict)
    parameter_count = models.IntegerField(default=0)
    threshold_value = models.FloatField(null=True, blank=True)
    threshold_method = models.CharField(max_length=80, blank=True, default="")
    metrics = models.JSONField(default=dict)
    train_seconds = models.FloatField(default=0.0)
    inference_ms = models.FloatField(default=0.0)
    disclaimer = models.TextField(
        default="An anomaly score is a statistical deviation from training baseline, NOT proof of an attack."
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["experiment_type", "name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.dataset_name})"


class AnomalyRecord(models.Model):
    class ReviewStatus(models.TextChoices):
        UNREVIEWED = "unreviewed", "Unreviewed"
        BENIGN = "benign", "Confirmed Benign"
        NEEDS_INVESTIGATION = "needs_investigation", "Needs Investigation"
        ESCALATED = "escalated", "Escalated"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    experiment = models.ForeignKey(MLExperiment, on_delete=models.CASCADE, related_name="records")
    record_ref = models.CharField(max_length=64)
    reconstruction_error = models.FloatField()
    is_flagged = models.BooleanField(default=False)
    ground_truth_label = models.CharField(max_length=32, blank=True, default="")
    feature_summary = models.JSONField(default=dict)
    review_status = models.CharField(max_length=32, choices=ReviewStatus.choices, default=ReviewStatus.UNREVIEWED)
    analyst_notes = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-reconstruction_error"]
        unique_together = ("experiment", "record_ref")
