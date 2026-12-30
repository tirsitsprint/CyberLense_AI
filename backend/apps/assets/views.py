from django.db.models import Count, Q
from rest_framework import serializers, viewsets

from apps.accounts.permissions import IsAnalystOrAdmin

from .models import Asset


class AssetSerializer(serializers.ModelSerializer):
    open_findings_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Asset
        fields = [
            "id",
            "name",
            "asset_type",
            "environment",
            "criticality",
            "owner_group",
            "notes",
            "open_findings_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "open_findings_count", "created_at", "updated_at"]


class AssetViewSet(viewsets.ModelViewSet):
    serializer_class = AssetSerializer
    permission_classes = [IsAnalystOrAdmin]

    def get_queryset(self):
        qs = Asset.objects.annotate(
            open_findings_count=Count("findings", filter=Q(findings__status__in=["open", "in_progress"]))
        )
        asset_type = self.request.query_params.get("asset_type")
        environment = self.request.query_params.get("environment")
        criticality = self.request.query_params.get("criticality")
        search = self.request.query_params.get("search")
        if asset_type:
            qs = qs.filter(asset_type=asset_type)
        if environment:
            qs = qs.filter(environment=environment)
        if criticality:
            qs = qs.filter(criticality=criticality)
        if search:
            qs = qs.filter(name__icontains=search)
        return qs

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
