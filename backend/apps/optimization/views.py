from django.db import transaction
from rest_framework import generics, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAnalystOrAdmin
from apps.vulnerabilities.models import VulnerabilityFinding

from .ga_optimizer import CandidateFinding, optimize_remediation_plan
from .models import RemediationPlan, RemediationPlanItem


class RemediationPlanItemSerializer(serializers.ModelSerializer):
    finding_title = serializers.CharField(source="finding.title", read_only=True)
    external_ref = serializers.CharField(source="finding.external_ref", read_only=True)
    severity = serializers.CharField(source="finding.severity", read_only=True)
    asset_name = serializers.CharField(source="finding.asset.name", read_only=True)
    estimated_hours = serializers.FloatField(source="finding.estimated_hours", read_only=True)

    class Meta:
        model = RemediationPlanItem
        fields = [
            "id",
            "finding",
            "external_ref",
            "finding_title",
            "asset_name",
            "severity",
            "estimated_hours",
            "selected",
            "execution_order",
            "risk_value",
            "rationale",
        ]


class RemediationPlanSerializer(serializers.ModelSerializer):
    items = RemediationPlanItemSerializer(many=True, read_only=True)

    class Meta:
        model = RemediationPlan
        fields = [
            "id",
            "name",
            "strategy",
            "budget_hours",
            "fitness_weights",
            "ga_config",
            "random_seed",
            "total_fitness",
            "baseline_severity_fitness",
            "baseline_ratio_fitness",
            "total_hours_used",
            "assumptions_summary",
            "created_at",
            "items",
        ]


class RemediationPlanListView(generics.ListAPIView):
    queryset = RemediationPlan.objects.prefetch_related("items__finding__asset")
    serializer_class = RemediationPlanSerializer


class RemediationPlanDetailView(generics.RetrieveDestroyAPIView):
    queryset = RemediationPlan.objects.prefetch_related("items__finding__asset")
    serializer_class = RemediationPlanSerializer
    permission_classes = [IsAnalystOrAdmin]


class RunOptimizationView(APIView):
    permission_classes = [IsAnalystOrAdmin]

    def post(self, request):
        try:
            budget_hours = float(request.data.get("budget_hours", 20.0))
            seed = int(request.data.get("random_seed", 42))
            population_size = max(10, min(int(request.data.get("population_size", 40)), 200))
            generations = max(10, min(int(request.data.get("generations", 60)), 300))
        except (TypeError, ValueError):
            return Response({"detail": "Invalid numeric optimization parameters."}, status=400)

        weights = request.data.get("fitness_weights") if isinstance(request.data.get("fitness_weights"), dict) else None
        plan_name = str(request.data.get("name", "")).strip() or f"GA Plan ({budget_hours:.1f}h budget)"

        finding_ids = request.data.get("finding_ids")
        qs = VulnerabilityFinding.objects.select_related("asset").filter(status__in=["open", "in_progress"])
        if isinstance(finding_ids, list) and finding_ids:
            qs = qs.filter(id__in=finding_ids)
        findings = list(qs)

        candidates = [
            CandidateFinding(
                id=str(f.id),
                external_ref=f.external_ref,
                title=f.title,
                severity=f.severity,
                cvss_like_score=f.cvss_like_score,
                asset_criticality=f.asset.criticality,
                business_impact=f.business_impact,
                estimated_hours=f.estimated_hours,
                depends_on_ref=f.depends_on_ref,
            )
            for f in findings
        ]

        result = optimize_remediation_plan(
            items=candidates,
            budget_hours=budget_hours,
            weights=weights,
            population_size=population_size,
            generations=generations,
            random_seed=seed,
        )

        with transaction.atomic():
            plan = RemediationPlan.objects.create(
                name=plan_name,
                strategy="genetic_algorithm",
                budget_hours=budget_hours,
                fitness_weights=result["fitness_weights"],
                ga_config=result["ga_config"],
                random_seed=result["random_seed"],
                total_fitness=result["total_fitness"],
                baseline_severity_fitness=result["baselines"]["greedy_severity"]["fitness"],
                baseline_ratio_fitness=result["baselines"]["greedy_risk_effort"]["fitness"],
                total_hours_used=result["total_hours_used"],
                assumptions_summary=result["assumptions_summary"],
                created_by=request.user,
            )
            by_id = {str(f.id): f for f in findings}
            plan_items = [
                RemediationPlanItem(
                    plan=plan,
                    finding=by_id[it["finding_id"]],
                    selected=it["selected"],
                    execution_order=it["execution_order"],
                    risk_value=it["risk_value"],
                    rationale=it["rationale"],
                )
                for it in result["items"]
            ]
            RemediationPlanItem.objects.bulk_create(plan_items)

        return Response(
            {**RemediationPlanSerializer(plan).data, "baselines": result["baselines"]},
            status=status.HTTP_201_CREATED,
        )
