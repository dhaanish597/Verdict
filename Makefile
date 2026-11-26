.PHONY: check test validate eval

check:
	ruff check .
	pytest -q
	python3 tools/check_limits.py
	skills-ref validate skills/flagsmith-experiment

test:
	pytest -q

validate:
	python3 tools/check_limits.py
	skills-ref validate skills/flagsmith-experiment

eval:
	python3 evals/run_eval.py
