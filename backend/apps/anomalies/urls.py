from django.urls import path

from .views import AnomalyRecordDetailView, AnomalyRecordListView, MLExperimentListView

urlpatterns = [
    path("experiments/", MLExperimentListView.as_view(), name="anomaly-experiments"),
    path("records/", AnomalyRecordListView.as_view(), name="anomaly-records"),
    path("records/<uuid:pk>/", AnomalyRecordDetailView.as_view(), name="anomaly-record-detail"),
]
