"""Explainable Genetic Algorithm (GA) Vulnerability Remediation Optimizer.

Chromosome: binary vector of length N (1 = include finding in remediation plan).
Constraints:
  - Total estimated_hours <= budget_hours
  - Dependencies: if item B depends_on item A (and A is in the candidate set),
    selecting B requires A to be selected too.

Also provides two deterministic baselines (severity-first greedy and
risk-to-effort ratio greedy) for fair comparison.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

SEVERITY_SCORE = {"critical": 1.0, "high": 0.78, "medium": 0.5, "low": 0.25}

DEFAULT_WEIGHTS = {
    "severity": 0.40,
    "asset_criticality": 0.30,
    "business_impact": 0.30,
}


@dataclass(frozen=True)
class CandidateFinding:
    id: str
    external_ref: str
    title: str
    severity: str
    cvss_like_score: float
    asset_criticality: int
    business_impact: float
    estimated_hours: float
    depends_on_ref: str = ""


def normalize_weights(weights: dict[str, float] | None) -> dict[str, float]:
    w = {**DEFAULT_WEIGHTS, **(weights or {})}
    total = sum(max(float(v), 0.0) for v in w.values())
    if total <= 0:
        return DEFAULT_WEIGHTS.copy()
    return {k: max(float(v), 0.0) / total for k, v in w.items()}


def item_risk_value(item: CandidateFinding, weights: dict[str, float]) -> float:
    sev_norm = 0.5 * SEVERITY_SCORE.get(item.severity, 0.5) + 0.5 * (max(0.0, min(item.cvss_like_score, 10.0)) / 10.0)
    crit_norm = max(1, min(item.asset_criticality, 5)) / 5.0
    imp_norm = max(0.0, min(item.business_impact, 10.0)) / 10.0
    return (
        weights["severity"] * sev_norm
        + weights["asset_criticality"] * crit_norm
        + weights["business_impact"] * imp_norm
    ) * 100.0


def _dependency_map(items: list[CandidateFinding]) -> dict[int, int]:
    ref_to_idx = {it.external_ref: idx for idx, it in enumerate(items) if it.external_ref}
    deps: dict[int, int] = {}
    for idx, it in enumerate(items):
        if it.depends_on_ref and it.depends_on_ref in ref_to_idx and ref_to_idx[it.depends_on_ref] != idx:
            deps[idx] = ref_to_idx[it.depends_on_ref]
    return deps


def _closure(idx: int, deps: dict[int, int]) -> list[int]:
    """Return [prerequisite..., idx] in execution order, guarding against cycles."""
    chain = []
    seen = set()
    cur: int | None = idx
    while cur is not None and cur not in seen:
        seen.add(cur)
        chain.append(cur)
        cur = deps.get(cur)
    chain.reverse()
    return chain


def repair_chromosome(
    chrom: list[int],
    items: list[CandidateFinding],
    values: list[float],
    budget_hours: float,
    deps: dict[int, int],
) -> list[int]:
    """Enforce dependency closure and hard budget constraint."""
    repaired = chrom[:]

    # 1. Include prerequisites for any selected item
    for i, bit in enumerate(repaired):
        if bit == 1:
            for req in _closure(i, deps):
                repaired[req] = 1

    # 2. If over budget, drop lowest value/hour leaf items until feasible
    def total_hrs(vec: list[int]) -> float:
        return sum(items[i].estimated_hours for i, b in enumerate(vec) if b == 1)

    while total_hrs(repaired) > budget_hours + 1e-9:
        selected = [i for i, b in enumerate(repaired) if b == 1]
        if not selected:
            break
        # Find items that are not required by another currently selected item
        required_by_other = {deps[i] for i in selected if i in deps}
        removable = [i for i in selected if i not in required_by_other] or selected
        worst = min(removable, key=lambda i: values[i] / max(items[i].estimated_hours, 1e-6))
        repaired[worst] = 0

    return repaired


def evaluate_chromosome(chrom: list[int], items: list[CandidateFinding], values: list[float], budget_hours: float, deps: dict[int, int]) -> tuple[float, float, bool]:
    hours = sum(items[i].estimated_hours for i, b in enumerate(chrom) if b == 1)
    fitness = sum(values[i] for i, b in enumerate(chrom) if b == 1)
    deps_ok = all((chrom[dep] == 1) for i, dep in deps.items() if chrom[i] == 1)
    feasible = (hours <= budget_hours + 1e-9) and deps_ok
    if not feasible:
        fitness -= 1000.0 * max(0.0, hours - budget_hours)
        if not deps_ok:
            fitness -= 500.0
    return fitness, hours, feasible


def run_greedy_baseline(
    items: list[CandidateFinding],
    values: list[float],
    budget_hours: float,
    mode: str,
) -> dict[str, Any]:
    deps = _dependency_map(items)
    if mode == "severity":
        order = sorted(range(len(items)), key=lambda i: (SEVERITY_SCORE.get(items[i].severity, 0), items[i].cvss_like_score, values[i]), reverse=True)
    else:
        order = sorted(range(len(items)), key=lambda i: values[i] / max(items[i].estimated_hours, 1e-6), reverse=True)

    selected = [0] * len(items)
    used_hours = 0.0
    for idx in order:
        if selected[idx] == 1:
            continue
        needed = [req for req in _closure(idx, deps) if selected[req] == 0]
        bundle_hours = sum(items[r].estimated_hours for r in needed)
        if used_hours + bundle_hours <= budget_hours + 1e-9:
            for r in needed:
                selected[r] = 1
            used_hours += bundle_hours

    fitness, hours, feasible = evaluate_chromosome(selected, items, values, budget_hours, deps)
    return {
        "strategy": f"greedy_{mode}",
        "chromosome": selected,
        "fitness": round(fitness, 3),
        "hours_used": round(hours, 2),
        "feasible": feasible,
    }


def _execution_order(selected: list[int], items: list[CandidateFinding], values: list[float], deps: dict[int, int]) -> list[int]:
    """Topological-friendly order putting prerequisites before dependents."""
    ordered: list[int] = []
    chosen = [i for i, b in enumerate(selected) if b == 1]
    remaining = set(chosen)
    while remaining:
        ready = [i for i in remaining if (i not in deps or deps[i] not in remaining)]
        if not ready:
            ready = list(remaining)
        best = max(ready, key=lambda i: values[i])
        ordered.append(best)
        remaining.remove(best)
    return ordered


def optimize_remediation_plan(
    items: list[CandidateFinding],
    budget_hours: float,
    weights: dict[str, float] | None = None,
    population_size: int = 40,
    generations: int = 60,
    mutation_rate: float = 0.08,
    crossover_rate: float = 0.85,
    random_seed: int = 42,
) -> dict[str, Any]:
    w = normalize_weights(weights)
    if not items or budget_hours <= 0:
        return {
            "fitness_weights": w,
            "ga_config": {
                "population_size": population_size,
                "generations": generations,
                "mutation_rate": mutation_rate,
                "crossover_rate": crossover_rate,
            },
            "random_seed": random_seed,
            "budget_hours": max(0.0, float(budget_hours)),
            "total_fitness": 0.0,
            "total_hours_used": 0.0,
            "feasible": True,
            "baselines": {
                "greedy_severity": {"strategy": "greedy_severity", "fitness": 0.0, "hours_used": 0.0, "feasible": True},
                "greedy_risk_effort": {"strategy": "greedy_risk_effort", "fitness": 0.0, "hours_used": 0.0, "feasible": True},
            },
            "items": [],
            "assumptions_summary": "No open findings or zero available remediation hours supplied.",
        }

    rng = random.Random(random_seed)
    n = len(items)
    values = [item_risk_value(it, w) for it in items]
    deps = _dependency_map(items)

    # Seed population with random feasible chromosomes plus one heuristic seed
    greedy_ratio = run_greedy_baseline(items, values, budget_hours, "ratio")
    greedy_sev = run_greedy_baseline(items, values, budget_hours, "severity")

    population: list[list[int]] = []
    for _ in range(population_size):
        raw = [1 if rng.random() < 0.5 else 0 for _ in range(n)]
        population.append(repair_chromosome(raw, items, values, budget_hours, deps))

    def tournament() -> list[int]:
        pool = rng.sample(population, k=min(3, len(population)))
        return max(pool, key=lambda c: evaluate_chromosome(c, items, values, budget_hours, deps)[0])[:]

    best_chrom = population[0][:]
    best_fit = -1e9
    for _ in range(generations):
        scored = sorted(
            population,
            key=lambda c: evaluate_chromosome(c, items, values, budget_hours, deps)[0],
            reverse=True,
        )
        cur_best_fit = evaluate_chromosome(scored[0], items, values, budget_hours, deps)[0]
        if cur_best_fit > best_fit:
            best_fit = cur_best_fit
            best_chrom = scored[0][:]

        # Elitism: preserve top 2 candidates
        next_pop = [scored[0][:], scored[1][:]] if len(scored) >= 2 else [scored[0][:]]
        while len(next_pop) < population_size:
            p1, p2 = tournament(), tournament()
            if n > 1 and rng.random() < crossover_rate:
                cut = rng.randint(1, n - 1)
                c1 = p1[:cut] + p2[cut:]
                c2 = p2[:cut] + p1[cut:]
            else:
                c1, c2 = p1[:], p2[:]
            for child in (c1, c2):
                mutated = [1 - b if rng.random() < mutation_rate else b for b in child]
                next_pop.append(repair_chromosome(mutated, items, values, budget_hours, deps))
                if len(next_pop) >= population_size:
                    break
        population = next_pop

    final_fit, final_hours, feasible = evaluate_chromosome(best_chrom, items, values, budget_hours, deps)
    exec_order = _execution_order(best_chrom, items, values, deps)
    order_pos = {idx: pos + 1 for pos, idx in enumerate(exec_order)}

    item_results = []
    for i, it in enumerate(items):
        is_sel = best_chrom[i] == 1
        dep_note = f" (requires {it.depends_on_ref})" if i in deps else ""
        if is_sel:
            rationale = f"Selected (order #{order_pos[i]}): risk score {values[i]:.1f} for {it.estimated_hours:.1f}h{dep_note}."
        elif it.estimated_hours > budget_hours:
            rationale = f"Deferred: effort ({it.estimated_hours:.1f}h) exceeds total budget ({budget_hours:.1f}h)."
        else:
            rationale = f"Deferred: lower risk-reduction priority under {budget_hours:.1f}h constraint{dep_note}."
        item_results.append(
            {
                "finding_id": it.id,
                "external_ref": it.external_ref,
                "title": it.title,
                "selected": is_sel,
                "execution_order": order_pos.get(i),
                "risk_value": round(values[i], 2),
                "estimated_hours": it.estimated_hours,
                "rationale": rationale,
            }
        )

    assumptions = (
        f"Suggested plan optimizes weighted risk score "
        f"(severity={w['severity']:.0%}, asset_criticality={w['asset_criticality']:.0%}, "
        f"business_impact={w['business_impact']:.0%}) within a {budget_hours:.1f}h capacity limit "
        f"using seed={random_seed}, population={population_size}, generations={generations}. "
        "This is a decision-support suggestion — human review is required before making any change."
    )

    return {
        "fitness_weights": {k: round(v, 4) for k, v in w.items()},
        "ga_config": {
            "population_size": population_size,
            "generations": generations,
            "mutation_rate": mutation_rate,
            "crossover_rate": crossover_rate,
        },
        "random_seed": random_seed,
        "budget_hours": float(budget_hours),
        "total_fitness": round(final_fit, 3),
        "total_hours_used": round(final_hours, 2),
        "feasible": feasible,
        "baselines": {
            "greedy_severity": {k: v for k, v in greedy_sev.items() if k != "chromosome"},
            "greedy_risk_effort": {k: v for k, v in greedy_ratio.items() if k != "chromosome"},
        },
        "items": item_results,
        "assumptions_summary": assumptions,
    }
