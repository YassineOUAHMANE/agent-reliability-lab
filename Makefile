.PHONY: test demo

test:
	python -m pytest

demo:
	python -m agent_reliability_lab.cli --scenarios examples/scenarios.json --policy both
