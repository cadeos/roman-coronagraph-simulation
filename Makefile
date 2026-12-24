# One-command rebuild of the sandbox, tests and figures:   make
# The official-simulator case is separate (1 GB of downloads):   make planA WORK=/some/folder
PY := .venv/bin/python
WORK ?= $(HOME)/roman-planA
export VECLIB_MAXIMUM_THREADS = 2
export OPENBLAS_NUM_THREADS = 2

all: test figures

.venv/ok: requirements.lock
	uv venv -q --allow-existing --python 3.12 .venv
	uv pip install -q --python $(PY) -r requirements.lock
	touch $@

# frozen input, rebuilt only if missing (see sim/apodizer.py)
data/apodizer.npz: | .venv/ok
	$(PY) -m sim.apodizer

test: .venv/ok data/apodizer.npz
	$(PY) -m pytest -q tests

results: .venv/ok data/apodizer.npz
	mkdir -p results
	$(PY) -m sim.run holes
	$(PY) -m sim.run steps
	$(PY) -m sim.run grid
	$(PY) -m sim.run curve
	$(PY) -m sim.drift_check
	$(PY) -m sim.detect
	$(PY) -m sim.run cnn
	$(PY) -m sim.planets
	$(PY) planA/reduce.py

figures: results
	$(PY) -W ignore assets/charts.py

planA:
	sh planA/setup.sh $(WORK)
	for w in target ref flat open; do $(WORK)/env/bin/python planA/run_corgisim.py optics $(WORK)/out $$w; done
	for w in target ref dark darkref; do $(WORK)/env/bin/python planA/run_corgisim.py frames $(WORK)/out $$w; done
	mkdir -p data/planA && cp $(WORK)/out/*.npz data/planA/
	$(PY) planA/reduce.py

.PHONY: all test results figures planA
