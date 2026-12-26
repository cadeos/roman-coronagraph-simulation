# roman-coronagraph-simulation

Code, data and results behind the simulated figures of the story *The Telescope That Carries Its Own Eclipse*, about the coronagraph on NASA's Nancy Grace Roman Space Telescope.

**This is a teaching model. It is not Roman's design, and it does not show that Roman works.** NASA's observations do that. The model asks a narrower question: which assumption decides whether a faint planet can be found? Independent work, not affiliated with NASA, JPL or the Roman team. An AI assistant wrote the code.

![Planets found by brightness and distance: 10 hours, 100 hours if speckles repeat, 100 hours if they change](assets/fig-04-detection-probability.png)

*Simplified model. The two panels for 100 hours differ in one assumption, and the model cannot say which is right.*

## The story

On Medium: **TODO: add the story link when published.**

## What it found

* Correcting the light with one flexible mirror makes the starlight in the dark hole about 70 times weaker.
* Going from 10 to 100 hours lowers the noise 1.03 to 1.20 times if the speckles repeat, and 3.4 to 3.6 times if they keep changing. **Quote both or neither.**
* In a fair comparison, a small neural network did not beat the classical filter: 14% of planets found (9 to 22) against 21% (19 to 25), at one false alarm in 1,000.

Two earlier conclusions were wrong and were corrected. They are described in [notes/about_the_simulation.md](notes/about_the_simulation.md).

## Read this before you quote a number

* [notes/about_the_simulation.md](notes/about_the_simulation.md): one page on purpose, assumptions and mistakes.
* [notes/what_this_cannot_tell_you.md](notes/what_this_cannot_tell_you.md): every limit we know of.
* [notes/numbers_sheet.md](notes/numbers_sheet.md): each number with its source, checked on 24 December 2026.

## What is inside

```
sim/           the teaching model: optics, dark hole, detector, detection, neural network
planA/         one case with the official public tools, corgisim and corgidrp
data/          inputs: planet table, published contrast curves, stored corgisim output
results/       every number behind the figures (JSON, committed)
assets/        figures and the script that draws them
predictions/   six dated predictions about Roman's first detailed results, and an addendum
tests/         14 checks on optics, detector and statistics
```

## Rebuild

Needs `uv`, `make` and about 1 GB for the Python environment.

```bash
make
```

This installs the pinned environment, runs the tests and every stage of the teaching model, and draws the figures. It takes about 15 minutes on a 10 core Mac. `WORKERS=4 make` limits the parallel processes. Just the tests:

```bash
make test
```

The official simulator case is separate: about 1 GB more, with pinned downloads and checksums. Its small outputs are already in `data/planA/`, so `make` does not need it.

```bash
make planA WORK=$HOME/roman-planA
```

corgidrp creates a small configuration folder, `~/.corgidrp`, the first time it is imported.

## Predictions

Six predictions, tagged `prereg-2026-12-24`, to be scored by 30 June 2028. They were written after NASA had announced that the requirement was met, so that is not one of them. [predictions/README.md](predictions/README.md) explains what the dates and hashes can and cannot prove.

## Versions

| Tool | Version | Commit or source |
|---|---|---|
| corgisim | main | 5e1b819bb4f031f350453a590422b449859f37c2 |
| corgidrp | 5.1.2 (PyPI) | repository head seen that day: 1b0854981f46118323b3214dd2137772fca9543c |
| cgi-eetc | main | 20e73abb0ce0f90b49e4eb15e97a7eb8fcea5ae2 |
| cgi_noise (parameters only) | main | 597dbfbcdbd9bc694a6ff4ed183f2dd6bcd38fec |
| DI-flux-ratio-plot | main | f217bad5f7289f5715299c595a7dc36852c0f1a4 |
| PROPER, cgisim, roman_preflight_proper | 3.3.7, 4.1, 3.0 | SourceForge, checksums in `planA/setup.sh` |
| emccd_detect | 2.6.2 | see `planA/requirements.lock` |

Python 3.12. Everything else is pinned in `requirements.lock` and `planA/requirements.lock`.

## Data and license

* Code, text, figures and results: MIT, see [LICENSE](LICENSE).
* `data/official/`: contrast curves from [DI-flux-ratio-plot](https://github.com/nasavbailey/DI-flux-ratio-plot), Apache 2.0, license included in the folder.
* `data/exoplanet_archive_*.csv`: NASA Exoplanet Archive, PSCompPars table, downloaded 24 December 2026.
* No Roman flight data were downloaded or used.
