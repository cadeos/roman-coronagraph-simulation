"""Detection probability with honest intervals, under two readings of the drift (see drift_check.py).

Panels: 10 h; 100 h if the drift repeats (frozen: 20 epochs in all); 100 h if it keeps changing (ongoing: 200 epochs).
Intervals resample whole dark holes, null threshold included, so they hold the spread between optical systems.
Writes results/detect.json. Usage: python -m sim.detect
"""
import json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from . import config as C, science as S
from .run import load_holes, NW

CASES = {'10h': (10., 1), '100h frozen': (100., 1), '100h ongoing': (100., 10)}
N0, N1 = 1280, 50          # per hole: planet-free observations, planets per cell


def job(a):
    case, ih = a
    hours, scale = CASES[case]
    S.NEP = 20 * scale; S.BLOCK = np.repeat(np.arange(4 * scale), 5); S.IS_REF = S.BLOCK % 2 == 0
    rng = np.random.default_rng([12, list(CASES).index(case), ih])
    h = load_holes()[ih]; out = {}
    libs = {s: S.psf_library(s)[0] for s in C.SEPS}
    null = {s: [] for s in C.SEPS}
    for _ in range(N0 // 20):
        r, Z = S.klip(*S.observe(rng, h, 20, hours, chunk=20))
        for s in C.SEPS:
            for _ in range(2):     # two positions per observation
                null[s].append(S.matched_filter(r, Z, libs[s][rng.integers(0, 9, 20)]))
    for s in C.SEPS:
        out[s, 0.] = np.concatenate(null[s])
        for c in C.CONTRASTS:
            P = libs[s][rng.integers(0, 9, N1)]
            r, Z = S.klip(*S.observe(rng, h, N1, hours, planet=c * P, chunk=25))
            out[s, c] = S.matched_filter(r, Z, P)
    return out


if __name__ == '__main__':
    J = [(c, i) for c in ('100h ongoing', '10h', '100h frozen') for i in range(C.N_HOLES)]
    with ProcessPoolExecutor(min(NW, 5)) as ex:
        R = dict(zip(J, ex.map(job, J)))
    cells = []
    rng = np.random.default_rng(13)
    for case in CASES:
        D = [R[case, i] for i in range(C.N_HOLES)]
        for s in C.SEPS:
            thr = lambda pick: np.quantile(np.concatenate([D[i][s, 0.] for i in pick]), 1 - C.FPR)
            all_ = np.arange(len(D)); t0 = thr(all_)
            picks = [rng.integers(0, len(D), len(D)) for _ in range(400)]; ts = [thr(p) for p in picks]
            for c in C.CONTRASTS:
                p = np.mean([(d[s, c] > t0).mean() for d in D])
                b = [np.mean([(D[i][s, c] > t).mean() for i in q]) for q, t in zip(picks, ts)]
                cells.append(dict(case=case, sep=s, contrast=c, p=float(p), lo=float(np.quantile(b, .025)), hi=float(np.quantile(b, .975)),
                                  n=N1 * len(D), n_null=2 * N0 * len(D)))
    json.dump(dict(fpr=C.FPR, cells=cells), open('results/detect.json', 'w'), indent=1)
    for case in CASES:
        print(case)
        for c in C.CONTRASTS:
            print('  %.0e' % c, *['%3.0f (%.0f-%.0f)' % tuple(100 * x[k] for k in ('p', 'lo', 'hi')) for x in cells if x['case'] == case and x['contrast'] == c], sep='  ')
