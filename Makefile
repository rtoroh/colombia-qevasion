.PHONY: install install-ml test demo clean check-env

install:
	python -m pip install -e ".[dev]"

install-ml:
	python -m pip install -e ".[dev,ml,asr,llm]"

test:
	python -m pytest -q

demo:
	python -m colombia_qevasion.cli demo --out data/processed/demo

check-env:
	python scripts/check_environment.py

clean:
	python -c "import shutil,pathlib; [shutil.rmtree(p, ignore_errors=True) for p in pathlib.Path('.').glob('**/__pycache__')]"
