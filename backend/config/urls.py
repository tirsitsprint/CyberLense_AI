"""URL configuration for CyberLens AI API."""

from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def health_check(_request):
    return JsonResponse({"status": "ok", "service": "cyberlens-ai-api"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health_check, name="health"),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/assets/", include("apps.assets.urls")),
    path("api/vulnerabilities/", include("apps.vulnerabilities.urls")),
    path("api/anomalies/", include("apps.anomalies.urls")),
    path("api/knowledge/", include("apps.knowledge_assistant.urls")),
    path("api/optimization/", include("apps.optimization.urls")),
]
