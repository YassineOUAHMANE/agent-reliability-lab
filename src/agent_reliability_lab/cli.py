from __future__ import annotations

import argparse
import json

from .benchmark import evaluate
from .scenarios import load_scenarios


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate tool-using policies on reproducible fault scenarios.")
    parser.add_argument("--scenarios", default="examples/scenarios.json")
    parser.add_argument("--budget", type=float, default=0.15, help="Maximum simulated spend per scenario")
    parser.add_argument("--policy", choices=("cheap", "resilient", "both"), default="both")
    args = parser.parse_args()
    scenarios = load_scenarios(args.scenarios)
    policies = ("cheap", "resilient") if args.policy == "both" else (args.policy,)
    print(json.dumps([evaluate(scenarios, policy, args.budget) for policy in policies], indent=2))


if __name__ == "__main__":
    main()
