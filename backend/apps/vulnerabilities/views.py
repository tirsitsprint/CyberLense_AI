from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.accounts.permissions import IsAnalystOrAdmin

from .importer import parse_csv_rows, validate_and_import_rows
from .models import VulnerabilityFinding


class VulnerabilityFindingSerializer(serializers.ModelSerializer):
    asset_name = serializers.CharField(source="asset.name", read_only=True)
    asset_criticality = serializers.IntegerField(source="asset.criticality", read_only=True)

    class Meta:
        model = VulnerabilityFinding
        fields = [
            "id",
            "asset",
            "asset_name",
            "asset_criticality",
            "external_ref",
            "title",
            "severity",
            "cvss_like_score",
            "business_impact",
            "estimated_hours",
            "status",
            "source_type",
            "depends_on_ref",
            "remediation_notes",
            "imported_at",
            "updated_at",
            "reviewed_by",
        ]
        read_only_fields = ["id", "asset_name", "asset_criticality", "imported_at", "updated_at", "reviewed_by"]


class VulnerabilityFindingViewSet(viewsets.ModelViewSet):
    serializer_class = VulnerabilityFindingSerializer
    permission_classes = [IsAnalystOrAdmin]

    def get_queryset(self):
        qs = VulnerabilityFinding.objects.select_related("asset")
        severity = self.request.query_params.get("severity")
        status_param = self.request.query_params.get("status")
        asset = self.request.query_params.get("asset")
        if severity:
            qs = qs.filter(severity=severity)
        if status_param:
            qs = qs.filter(status=status_param)
        if asset:
            qs = qs.filter(asset_id=asset)
        return qs

    def perform_update(self, serializer):
        serializer.save(reviewed_by=self.request.user)

    @action(detail=False, methods=["post"], url_path="import")
    def import_findings(self, request):
        if "file" in request.FILES:
            uploaded = request.FILES["file"]
            text = uploaded.read().decode("utf-8-sig")
            if uploaded.name.lower().endswith(".csv"):
                rows = parse_csv_rows(text)
                source_type = VulnerabilityFinding.SourceType.CSV_IMPORT
            else:
                return Response({"detail": "Only .csv file upload or JSON 'records' payload is supported."}, status=400)
        elif "csv_text" in request.data:
            rows = parse_csv_rows(str(request.data["csv_text"]))
            source_type = VulnerabilityFinding.SourceType.CSV_IMPORT
        elif isinstance(request.data.get("records"), list):
            rows = request.data["records"]
            source_type = VulnerabilityFinding.SourceType.JSON_IMPORT
        else:
            return Response({"detail": "Provide 'file' (.csv), 'csv_text', or 'records' (JSON list)."}, status=400)

        result = validate_and_import_rows(rows, source_type=source_type, user=request.user)
        status_code = 400 if result["errors"] else 201
        return Response(result, status=status_code)
