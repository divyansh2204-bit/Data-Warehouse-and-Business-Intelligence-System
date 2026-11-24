# Convenience targets. All commands run inside the project virtual environment.
PY := .venv/bin/python

.PHONY: setup init reference load rebuild quality analytics export test dashboard all

setup:        ## create .venv (Python 3.12) and install dependencies
	python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/pip install -e .

init:         ## create database agmarknet_dw and apply DDL
	$(PY) scripts/init_db.py

reference:    ## (re)generate reviewable reference files from data/raw
	$(PY) scripts/build_reference.py

load:         ## incremental load of new files in data/raw
	$(PY) scripts/run_pipeline.py

rebuild:      ## rebuild warehouse from the raw layer (after editing data/reference/*.csv)
	$(PY) scripts/run_pipeline.py --rebuild

quality:      ## run data-quality checks -> results/DATA_QUALITY_REPORT.md
	$(PY) scripts/run_quality.py

analytics:    ## run sql/analytics/*.sql -> results/
	$(PY) scripts/run_analytics.py

export:       ## CSV export for Power BI -> exports/powerbi/
	$(PY) scripts/export_powerbi.py

test:         ## run the pytest suite (uses throwaway test databases)
	$(PY) -m pytest

dashboard:    ## launch the Streamlit dashboard on http://localhost:8501
	.venv/bin/streamlit run dashboards/app.py

all: init load quality analytics export
