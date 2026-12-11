from __future__ import annotations

import json
from pathlib import Path

from .benchmark import Fault, Scenario, Source


def load_scenarios(path: str | Path) -> list[Scenario]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("scenario file must contain a JSON array")
    scenarios = []
    for item in raw:
        if not isinstance(item, dict) or not item.get("id") or not item.get("sources"):
            raise ValueError("each scenario needs an id and at least one source")
        sources = tuple(
            Source(
                name=source["name"],
                answer=source["answer"],
                cost=float(source["cost"]),
                reliability=float(source.get("reliability", 1.0)),
                fault=Fault(source["fault"]) if source.get("fault") else None,
            )
            for source in item["sources"]
        )
        if any(source.cost < 0 or not 0 <= source.reliability <= 1 for source in sources):
            raise ValueError(f"invalid cost or reliability in scenario {item['id']}")
        scenarios.append(
            Scenario(
                id=item["id"],
                question=item["question"],
                expected=item["expected"],
                sources=sources,
            )
        )
    return scenarios
