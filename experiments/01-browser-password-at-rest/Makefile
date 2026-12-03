PY := .venv/bin/python
UV := uv

.PHONY: setup test smoke canary bench analyze clean

setup:
	@test -d .venv || $(UV) venv .venv
	$(UV) pip install --python $(PY) -r requirements.txt
	$(UV) pip install --python $(PY) -e .

test:
	$(PY) -m pytest -q

smoke: test
	$(PY) -m vault_audit demo --out results/demo/demo.json
	$(PY) -m vault_audit canary --out data --seed 20261203

canary:
	$(PY) -m vault_audit canary --out data --seed 20261203

bench:
	$(PY) scripts/run_matrix.py --matrix matrices/windows.json

analyze:
	$(PY) scripts/analyze.py

clean:
	rm -rf results/demo results/processed
	rm -f results/raw/*.json
