import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Asset(models.Model):
    class AssetType(models.TextChoices):
        SERVER = "server", "Server"
        WORKSTATION = "workstation", "Workstation"
        NETWORK_DEVICE = "network_device", "Network Device"
        WEB_APP = "web_app", "Web Application"
        DATABASE = "database", "Database"
        OTHER = "other", "Other"

    class Environment(models.TextChoices):
        PRODUCTION = "production", "Production"
        STAGING = "staging", "Staging"
        LAB = "lab", "Lab"
        ACADEMIC = "academic", "Academic"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120, unique=True)
    asset_type = models.CharField(max_length=32, choices=AssetType.choices, default=AssetType.SERVER)
    environment = models.CharField(max_length=32, choices=Environment.choices, default=Environment.PRODUCTION)
    criticality = models.IntegerField(default=3, validators=[MinValueValidator(1), MaxValueValidator(5)])
    owner_group = models.CharField(max_length=120, blank=True, default="IT Security")
    notes = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="managed_assets"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-criticality", "name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.asset_type}, crit={self.criticality})"
