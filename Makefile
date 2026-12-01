.PHONY: install run run-offline test dbt-docs clean

install:
	pip install -r requirements.txt

run:            ## live World Bank API (falls back to snapshot if offline)
	PYTHONPATH=src python -m sa_pipeline.pipeline

run-offline:    ## fully reproducible run from the committed snapshot
	PYTHONPATH=src python -m sa_pipeline.pipeline --offline

test:
	python -m pytest -q

dbt-docs:       ## browse lineage graph at http://localhost:8080
	cd dbt && WAREHOUSE_PATH=../data/warehouse.duckdb dbt docs generate --profiles-dir . && dbt docs serve --profiles-dir .

clean:
	rm -rf data/warehouse.duckdb data/raw dbt/target dbt/logs
