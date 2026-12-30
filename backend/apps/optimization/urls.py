from django.urls import path

from .views import RemediationPlanDetailView, RemediationPlanListView, RunOptimizationView

urlpatterns = [
    path("plans/", RemediationPlanListView.as_view(), name="optimization-plans"),
    path("plans/<uuid:pk>/", RemediationPlanDetailView.as_view(), name="optimization-plan-detail"),
    path("run/", RunOptimizationView.as_view(), name="optimization-run"),
]
