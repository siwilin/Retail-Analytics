.PHONY: bootstrap pipeline verify test lint dashboard

bootstrap:
	PYTHONPATH=src python scripts/bootstrap_db.py

pipeline:
	PYTHONPATH=src python scripts/run_pipeline.py

verify:
	PYTHONPATH=src python scripts/verify.py

test:
	python -m pytest

lint:
	python -m ruff check src scripts dashboard tests

dashboard:
	streamlit run dashboard/app.py
