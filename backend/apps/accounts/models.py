import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Instructor / Admin"
        ANALYST = "analyst", "Security Analyst / Student"
        VIEWER = "viewer", "Reviewer (Read-Only)"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.VIEWER)

    @property
    def can_write(self) -> bool:
        return self.role in {self.Role.ADMIN, self.Role.ANALYST} or self.is_superuser

    @property
    def is_admin_role(self) -> bool:
        return self.role == self.Role.ADMIN or self.is_superuser
