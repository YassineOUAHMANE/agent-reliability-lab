# Agent Reliability Lab

**A small, reproducible benchmark for tool-using agents under unreliable tools and hard budgets.**

Most agent demos show a successful run. This project makes the difficult cases visible: timeouts, malformed payloads, schema drift, stale/conflicting evidence, and a fixed per-task spend limit. It compares a one-shot low-cost baseline with a retry-and-cross-check policy and exports every tool call as JSON.

> **Scope:** this is a deterministic evaluation harness, not a production autonomous agent. Costs are simulated units, faults are controlled, and results only describe the included benchmark set.

## Animated walkthrough

![Illustrative animation of the resilient policy handling an injected tool timeout, retrying, cross-checking its answer, and staying within the task budget.](docs/agent-recovery-demo.gif)

This is a visual walkthrough of the synthetic scenario flow; the benchmark itself remains deterministic and API-key-free.

## Visual overview

![Agent Reliability Lab architecture: scenario fixtures flow through policy runners, a fault-injected tool sandbox and budget guard, then into metrics and JSON traces.](docs/architecture.svg)

![Example benchmark comparison on the six synthetic fixtures: the resilient policy recovers all injected failures at a higher simulated cost than the cheap baseline.](docs/benchmark-preview.svg)

## Run it

Requires Python 3.11+.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m agent_reliability_lab.cli --scenarios examples/scenarios.json --policy both --budget 0.15
```

The CLI prints per-policy success rate, abstention rate, mean cost, budget violations, and per-call traces. `make test` runs the unit suite.

## How it works

1. A version-controlled JSON fixture defines a task, expected answer, tool sources, simulated cost and reliability.
2. The harness injects one deterministic fault per affected source: timeout, malformed output, schema drift, or conflict.
3. `cheap` makes one call to the least expensive source. `resilient` retries recoverable tool errors once and cross-checks a second source when budget permits.
4. The evaluator reports exact-match task success and spend alongside traces. Budget checks happen before each call; the harness never spends beyond the task cap.

This makes comparisons repeatable without API keys, model nondeterminism, or hidden network dependencies. Extend the fixtures with a real agent adapter only after establishing a baseline.

## Current benchmark

`examples/scenarios.json` includes six small illustrative tasks. The numbers are synthetic and are **not** an empirical claim about commercial models. The fixture exists to exercise the scoring and failure paths; serious comparisons should add a larger, independently reviewed test set and publish its construction.

On this fixture only, the default 0.15-unit budget gives the one-call `cheap` baseline 2/6 exact matches at a mean simulated cost of 0.0183 units; `resilient` gets 6/6, recovers all 4 injected-fault tasks, and spends a mean 0.08 units. This is a smoke-test illustration of the quality/cost tradeoff, **not** evidence that real agents achieve those rates.

| Metric | Definition |
|---|---|
| Success rate | Exact final-answer match against the fixture's expected value |
| Abstention rate | Runs that could not obtain a valid answer |
| Mean cost | Sum of simulated tool-call costs divided by tasks |
| Recovery rate | Faulted runs that still end with the expected answer |
| Mean calls / retry calls | Tool calls per task and calls made after a recoverable error |
| Budget violations | Runs whose simulated spend exceeds the configured cap (target: zero) |
| Trace | Ordered tool, attempt, outcome, and per-call cost |

## Repository map

```text
src/agent_reliability_lab/   Benchmark, policy runner, fixture loader, CLI
examples/scenarios.json      Versioned deterministic scenarios
tests/                       Unit and invariant tests
```

## Research context

The design is informed by recent arXiv preprints on agents under tool unreliability and cost constraints. Their reported results are research findings, not production guarantees:

- [Beyond Function Calling: Benchmarking Tool-Using Agents under Tool-Environment Unreliability](https://arxiv.org/abs/2606.25819) (ToolBench-X, submitted 24 June 2026)
- [EcoAgent-Bench: Evaluating Economic Decision-Making in Budget-Constrained LLM Agents](https://arxiv.org/abs/2608.05519) (submitted 6 August 2026)
- [Efficient Benchmarking in Production: A Study of an Evolving LLM Agent](https://arxiv.org/abs/2609.21267) (submitted 18 September 2026)

## Roadmap

- Add a separately versioned larger dataset and confidence intervals.
- Add an adapter protocol for live model/tool agents without making the core benchmark depend on one provider.
- Add stratified sampling for lower-cost recurring regression runs.
- Report recovery precision and unnecessary-retry rate as separate metrics.

## License

MIT. See [LICENSE](LICENSE).
