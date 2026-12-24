"""Does 'waiting longer hardly helps' follow from the physics, or from how the drift is written?

frozen     the registered model: 20 drift epochs whatever the exposure, so 10 h and 100 h see the same few patterns
ongoing    each epoch lasts EPOCH_H hours, so a longer exposure sees more independent patterns
Both are run for three drift amplitudes. Writes results/drift_check.json. Usage: python -m sim.drift_check
"""
import json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from . import config as C, science as S
from .run import load_holes, NW

EPOCH_H = 1.0    # h of target time per epoch (10 target epochs in 10 h, as in the registered model)
N = 60           # simulated observations per dark hole


def one(a):
    kind, sigma, hours = a
    scale = max(1, int(round(hours / 10))) if kind == 'ongoing' else 1
    S.NEP = 20 * scale
    S.BLOCK = np.repeat(np.arange(4 * scale), 5); S.IS_REF = S.BLOCK % 2 == 0
    rng = np.random.default_rng([11, int(sigma), int(hours)])
    libs = {s: S.psf_library(s)[0] for s in C.SEPS}
    x = {s: [] for s in C.SEPS}
    for h in load_holes():
        r, Z = S.klip(*S.observe(rng, h, N, hours, sigma, chunk=20))
        for s in C.SEPS:
            x[s].append(S.matched_filter(r, Z, libs[s][rng.integers(0, 9, N)]))
    out = []
    for s in C.SEPS:
        v = np.array(x[s])                                     # hole x observation
        b = [v[rng.integers(0, len(v), len(v))].std() for _ in range(300)]   # resample whole dark holes
        out.append(dict(kind=kind, sigma_pm=sigma, hours=hours, sep=s, noise=float(v.std()),
                        within=float(np.sqrt(v.var(1).mean())), between=float(v.mean(1).std()),
                        lo=float(np.quantile(b, .025)), hi=float(np.quantile(b, .975))))
    return out


if __name__ == '__main__':
    jobs = [(k, s, h) for s in (30., 100., 300.) for h in (10., 100.) for k in ('frozen', 'ongoing') if not (k == 'ongoing' and h == 10.)]
    with ProcessPoolExecutor(min(NW, 5)) as ex:
        R = [r for rows in ex.map(one, jobs) for r in rows]
    json.dump(dict(epoch_h=EPOCH_H, rows=R), open('results/drift_check.json', 'w'), indent=1)
    g = lambda k, s, h, q: next(r for r in R if (r['kind'], r['sigma_pm'], r['hours'], r['sep']) == (k, s, h, q))
    for s in (30., 100., 300.):
        for q in C.SEPS:
            a, f, o = g('frozen', s, 10., q), g('frozen', s, 100., q), g('ongoing', s, 100., q)
            print(s, q, f"10h {a['noise']:.2e} | gain frozen {a['noise']/f['noise']:.2f} ongoing {a['noise']/o['noise']:.2f} | within {a['within']:.1e}->{o['within']:.1e} between {a['between']:.1e}->{o['between']:.1e}")
