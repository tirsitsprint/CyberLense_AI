import uuid

from django.conf import settings
from django.db import models


class KnowledgeDocument(models.Model):
    class DocType(models.TextChoices):
        POLICY = "policy", "Security Policy"
        INCIDENT_GUIDE = "incident_guide", "Incident Response Guide"
        VULN_GUIDANCE = "vuln_guidance", "Vulnerability Management"
        ML_GUIDE = "ml_guide", "Monitoring / ML Guide"
        OTHER = "other", "Other"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200)
    doc_type = models.CharField(max_length=32, choices=DocType.choices, default=DocType.OTHER)
    source_name = models.CharField(max_length=200, blank=True, default="")
    version_label = models.CharField(max_length=40, default="1.0")
    content = models.TextField()
    is_approved = models.BooleanField(default=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="uploaded_docs"
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["title"]

    def __str__(self) -> str:
        return f"{self.title} (v{self.version_label})"


class DocumentChunk(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    document = models.ForeignKey(KnowledgeDocument, on_delete=models.CASCADE, related_name="chunks")
    chunk_index = models.IntegerField()
    section = models.CharField(max_length=200, blank=True, default="")
    content = models.TextField()
    metadata = models.JSONField(default=dict)

    class Meta:
        ordering = ["document", "chunk_index"]
        unique_together = ("document", "chunk_index")
