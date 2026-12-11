import json

import pytest

from agent_reliability_lab.benchmark import Fault, Scenario, Source, evaluate, run_scenario
from agent_reliability_lab.scenarios import load_scenarios


def test_resilient_policy_recovers_from_transient_timeout():
    scenario = Scenario(
        "timeout",
        "question",
        "right",
        (Source("tool", "right", 0.02, fault=Fault.TIMEOUT),),
    )
    outcome = run_scenario(scenario, "resilient", budget=0.05)
    assert outcome.success
    assert [call.result for call in outcome.calls] == ["timeout", "ok"]


def test_hard_budget_prevents_calls_and_cost_never_exceeds_limit():
    scenario = Scenario("budget", "question", "right", (Source("tool", "right", 0.1),))
    outcome = run_scenario(scenario, "resilient", budget=0.05)
    assert outcome.abstained
    assert outcome.cost == 0
    assert outcome.cost <= outcome.budget


def test_cheap_policy_uses_one_lowest_cost_source():
    scenario = Scenario(
        "cheap",
        "question",
        "right",
        (Source("expensive", "right", 0.05), Source("cheap", "right", 0.01)),
    )
    outcome = run_scenario(scenario, "cheap", budget=0.2)
    assert outcome.success
    assert [call.source for call in outcome.calls] == ["cheap"]


def test_resilient_policy_does_not_repeat_a_successful_call():
    scenario = Scenario("clean", "question", "right", (Source("tool", "right", 0.01),))
    outcome = run_scenario(scenario, "resilient", budget=0.2)
    assert outcome.success
    assert len(outcome.calls) == 1


def test_unknown_policy_is_reported():
    scenario = Scenario("x", "q", "a", (Source("s", "a", 0.01),))
    with pytest.raises(ValueError, match="Unknown policy"):
        run_scenario(scenario, "mystery", 0.1)


def test_example_scenarios_load_and_evaluation_is_reproducible():
    scenarios = load_scenarios("examples/scenarios.json")
    first = evaluate(scenarios, "resilient", 0.15)
    second = evaluate(scenarios, "resilient", 0.15)
    assert len(scenarios) >= 6
    assert first == second
    assert first["budget_violations"] == 0
    assert first["recovery_rate"] == 1
    assert json.dumps(first)


def test_invalid_scenario_cost_is_rejected(tmp_path):
    path = tmp_path / "scenarios.json"
    path.write_text(
        '[{"id":"bad","question":"q","expected":"a","sources":[{"name":"s","answer":"a","cost":-1}]}]'
    )
    with pytest.raises(ValueError, match="invalid cost"):
        load_scenarios(path)
