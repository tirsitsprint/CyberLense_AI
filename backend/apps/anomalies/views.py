from rest_framework import generics, serializers

from apps.accounts.permissions import IsAnalystOrAdmin

from .models import AnomalyRecord, MLExperiment


class MLExperimentSerializer(serializers.ModelSerializer):
    flagged_count = serializers.IntegerField(source="records.count", read_only=True)

    class Meta:
        model = MLExperiment
        fields = [
            "id",
            "name",
            "experiment_type",
            "dataset_name",
            "dataset_version",
            "random_seed",
            "bottleneck_size",
            "sparsity_config",
            "parameter_count",
            "threshold_value",
            "threshold_method",
            "metrics",
            "train_seconds",
            "inference_ms",
            "disclaimer",
            "flagged_count",
            "created_at",
        ]


class AnomalyRecordSerializer(serializers.ModelSerializer):
    experiment_name = serializers.CharField(source="experiment.name", read_only=True)
    threshold_value = serializers.FloatField(source="experiment.threshold_value", read_only=True)

    class Meta:
        model = AnomalyRecord
        fields = [
            "id",
            "experiment",
            "experiment_name",
            "threshold_value",
            "record_ref",
            "reconstruction_error",
            "is_flagged",
            "ground_truth_label",
            "feature_summary",
            "review_status",
            "analyst_notes",
        ]
        read_only_fields = [
            "id",
            "experiment",
            "experiment_name",
            "threshold_value",
            "record_ref",
            "reconstruction_error",
            "is_flagged",
            "ground_truth_label",
            "feature_summary",
        ]


class MLExperimentListView(generics.ListAPIView):
    queryset = MLExperiment.objects.all()
    serializer_class = MLExperimentSerializer


class AnomalyRecordListView(generics.ListAPIView):
    serializer_class = AnomalyRecordSerializer

    def get_queryset(self):
        qs = AnomalyRecord.objects.select_related("experiment")
        experiment = self.request.query_params.get("experiment")
        flagged = self.request.query_params.get("is_flagged")
        review_status = self.request.query_params.get("review_status")
        if experiment:
            qs = qs.filter(experiment_id=experiment)
        if flagged in {"true", "false"}:
            qs = qs.filter(is_flagged=(flagged == "true"))
        if review_status:
            qs = qs.filter(review_status=review_status)
        return qs


class AnomalyRecordDetailView(generics.RetrieveUpdateAPIView):
    queryset = AnomalyRecord.objects.select_related("experiment")
    serializer_class = AnomalyRecordSerializer
    permission_classes = [IsAnalystOrAdmin]
