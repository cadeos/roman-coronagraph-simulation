# Roman coronagraph: evidence base for a Medium story

Simulation, figures, registered predictions and writer notes. The story itself is not here: the author writes it.

**Start with** `OUTLINE.md` and `notes/simulation_for_the_editor.md`, then `notes/numbers_sheet.md`, `notes/draft_notes.md`, `notes/figure_captions.md` and `notes/what_this_cannot_tell_you.md`.

## Two simulations

* **Plan A** (`planA/`): one end-to-end case with the community tools, corgisim (optics and detector) and corgidrp (bias subtraction, photon counting).
* **Plan B** (`sim/`): a teaching sandbox. It is **not** Roman's design. The differences are listed in `notes/what_this_cannot_tell_you.md`.

## Rebuild

Needs `uv`, `make` and about 1 GB for the Python environment.

```bash
make
```

This installs the pinned environment, runs the tests, all sandbox stages and draws every figure. `WORKERS=4 make` limits the parallel processes. It takes about 15 minutes on a 10 core Mac. Plan A's small outputs are stored in `data/planA/`, so `make` needs neither the official simulator nor its data.

To recompute Plan A from zero (about 1 GB more, pinned downloads with checksums):

```bash
make planA WORK=$HOME/roman-planA
```

corgidrp creates a small configuration folder, `~/.corgidrp`, the first time it is imported.

## Versions

| Tool | Version | Commit or source |
|---|---|---|
| corgisim | main | 5e1b819bb4f031f350453a590422b449859f37c2 |
| corgidrp | 5.1.2 (PyPI) | repository head seen that day: 1b0854981f46118323b3214dd2137772fca9543c |
| cgi-eetc | main | 20e73abb0ce0f90b49e4eb15e97a7eb8fcea5ae2 |
| cgi_noise (parameters only) | main | 597dbfbcdbd9bc694a6ff4ed183f2dd6bcd38fec |
| DI-flux-ratio-plot (curves in `data/official/`, license included) | main | f217bad5f7289f5715299c595a7dc36852c0f1a4 |
| PROPER, cgisim, roman_preflight_proper | 3.3.7, 4.1, 3.0 | SourceForge, checksums in `planA/setup.sh` |
| emccd_detect | 2.6.2 | see `planA/requirements.lock` |

Python 3.12. Everything else is pinned in `requirements.lock` and `planA/requirements.lock`.

Of the community material, corgisim's installation test and its first tutorial (`examples/tutorial1_corgisim.ipynb`, cells exported to a script) were run, both without errors. The other notebooks and the Data Challenge were not.

## Predictions

`predictions/PREREG_2026-12-24.md` and its JSON twin, tagged `prereg-2026-12-24`. `make` never rewrites them. `predictions/make_prereg.py` is the script that produced the JSON.

A later review found that one of our own results was circular: see `predictions/ADDENDUM_2026-12-24.md`.

## Data

Planet table: NASA Exoplanet Archive, PSCompPars, downloaded 2026-12-24. No Roman flight data were downloaded or opened.
