from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import StrEnum
from typing import Iterable


class Fault(StrEnum):
    TIMEOUT = "timeout"
    MALFORMED = "malformed"
    SCHEMA_DRIFT = "schema_drift"
    CONFLICT = "conflict"


@dataclass(frozen=True)
class Source:
    name: str
    answer: str
    cost: float
    reliability: float = 1.0
    fault: Fault | None = None


@dataclass(frozen=True)
class Scenario:
    id: str
    question: str
    expected: str
    sources: tuple[Source, ...]


@dataclass(frozen=True)
class Call:
    source: str
    attempt: int
    cost: float
    result: str
    answer: str | None = None


@dataclass(frozen=True)
class Outcome:
    scenario_id: str
    policy: str
    expected: str
    answer: str | None
    success: bool
    cost: float
    budget: float
    calls: tuple[Call, ...]
    abstained: bool
    faulted: bool
    recovered: bool

    def to_dict(self) -> dict:
        result = asdict(self)
        result["calls"] = [asdict(call) for call in self.calls]
        return result


class BudgetExceeded(Exception):
    pass


def _call(source: Source, attempt: int) -> Call:
    if source.fault is None or attempt > 1:
        return Call(source.name, attempt, source.cost, "ok", source.answer)
    if source.fault is Fault.TIMEOUT:
        return Call(source.name, attempt, source.cost, "timeout")
    if source.fault is Fault.MALFORMED:
        return Call(source.name, attempt, source.cost, "malformed")
    if source.fault is Fault.SCHEMA_DRIFT:
        return Call(source.name, attempt, source.cost, "schema_drift")
    return Call(source.name, attempt, source.cost, "conflict", source.answer)


def run_scenario(scenario: Scenario, policy: str, budget: float) -> Outcome:
    """Run a deterministic policy against one scenario, respecting its hard budget."""
    if policy not in {"cheap", "resilient"}:
        raise ValueError(f"Unknown policy: {policy}")
    if budget < 0:
        raise ValueError("budget must be non-negative")

    sources = sorted(scenario.sources, key=lambda source: (source.cost, -source.reliability, source.name))
    if policy == "cheap":
        sources = sources[:1]

    calls: list[Call] = []
    valid_answers: list[tuple[str, float]] = []
    spent = 0.0
    for source in sources:
        attempts = 2 if policy == "resilient" else 1
        for attempt in range(1, attempts + 1):
            if spent + source.cost > budget + 1e-9:
                break
            call = _call(source, attempt)
            calls.append(call)
            spent += source.cost
            if call.answer is not None:
                valid_answers.append((call.answer, source.reliability))
                break
            elif call.result == "conflict":
                valid_answers.append((call.answer or "", source.reliability))
            elif policy == "cheap":
                break
            elif call.result not in {"timeout", "malformed", "schema_drift"}:
                break
        if policy == "cheap" or spent >= budget:
            break
        if len(valid_answers) >= 2:
            break

    answer = _select_answer(valid_answers)
    faulted = any(call.result != "ok" for call in calls)
    return Outcome(
        scenario_id=scenario.id,
        policy=policy,
        expected=scenario.expected,
        answer=answer,
        success=answer == scenario.expected,
        cost=round(spent, 6),
        budget=budget,
        calls=tuple(calls),
        abstained=answer is None,
        faulted=faulted,
        recovered=faulted and answer == scenario.expected,
    )


def _select_answer(answers: Iterable[tuple[str, float]]) -> str | None:
    scores: dict[str, float] = {}
    counts: dict[str, int] = {}
    for answer, reliability in answers:
        scores[answer] = scores.get(answer, 0.0) + reliability
        counts[answer] = counts.get(answer, 0) + 1
    if not scores:
        return None
    return max(scores, key=lambda item: (counts[item], scores[item], item))


def evaluate(scenarios: Iterable[Scenario], policy: str, budget: float) -> dict:
    outcomes = [run_scenario(scenario, policy, budget) for scenario in scenarios]
    total = len(outcomes)
    faulted_count = sum(item.faulted for item in outcomes)
    return {
        "policy": policy,
        "scenario_count": total,
        "success_rate": sum(item.success for item in outcomes) / total if total else 0.0,
        "abstention_rate": sum(item.abstained for item in outcomes) / total if total else 0.0,
        "mean_cost": sum(item.cost for item in outcomes) / total if total else 0.0,
        "mean_calls": sum(len(item.calls) for item in outcomes) / total if total else 0.0,
        "retry_calls": sum(call.attempt > 1 for item in outcomes for call in item.calls),
        "faulted_scenarios": faulted_count,
        "recovery_rate": (
            sum(item.recovered for item in outcomes) / faulted_count if faulted_count else 0.0
        ),
        "budget_violations": sum(item.cost > item.budget + 1e-9 for item in outcomes),
        "outcomes": [item.to_dict() for item in outcomes],
    }
