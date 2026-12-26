.PHONY: setup data index lint test quick claims paper website app pictures clean

setup:
	pip install -r requirements.txt

data:
	python -m src.data.build_dataset

index:
	python -m src.data.build_index
	python -m src.data.calibration

lint:
	python -m pyflakes src app || true

test:
	python -m pytest -q

quick:
	python -m src.simulation.quick_check

claims:
	python -m src.checks.claims_check

paper:
	python -m src.visualization.paper_figures
	python -m src.visualization.build_pdf

website:
	python -m src.site.build --serve

app:
	streamlit run app/streamlit_app.py

pictures:
	python -m src.dashboard.pictures

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	rm -rf .pytest_cache
