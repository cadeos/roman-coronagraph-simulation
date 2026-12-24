"""python -m sim.run STAGE  (steps | holes | grid | curve | cnn). Every stage is seeded and writes results/."""
import json, os, sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from . import config as C, optics as O, efc, science as S

RES = 'results/'
NW = int(os.environ.get('WORKERS', 5))


def dump(name, obj):
    json.dump(obj, open(RES + name + '.json', 'w'), indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else float(o))


def ann(I, a, b):
    return float(I[(O.RF >= a) & (O.RF < b)].mean())


# ------------------------------------------------------------------ steps 1-4
def _case(args):
    name, waves, kw = args
    r = efc.dig(efc.Controller(waves), 3, n_iter=24, keep=name == 'full', **kw)
    return name, r


def steps():
    lay = O.LYOT
    # step 1: clear obscured aperture, no mask at all
    pk = (O.OPEN.sum() * O.DX ** 2) ** 2
    none = np.mean([np.abs(O.to_focal(O.OPEN, w)) ** 2 / (pk / w ** 2) for w in C.WAVES], 0)
    # step 2: perfect optics with apodiser + occulter + Lyot stop
    ideal = np.mean([np.abs(O.star_field(0 * O.X, 0, w)) ** 2 for w in C.WAVES], 0)
    # step 3: realistic aberrations and their drift
    opd, la = O.aberrations(np.random.default_rng(3))
    ab = np.mean([np.abs(O.star_field(opd, la, w)) ** 2 for w in C.WAVES], 0)
    r = np.arange(.5, 11, .25)
    prof = lambda I: [ann(I, max(0, a - .25), a + .25) for a in r]
    mono = (1.0,)
    cases = [('perfect model, one wavelength', mono, dict(noise=False, model_error=False, eval_waves=mono)),
             ('+ photon noise', mono, dict(noise=True, model_error=False, eval_waves=mono)),
             ('+ model error', mono, dict(noise=True, model_error=True, eval_waves=mono)),
             ('full', tuple(C.WAVES), {}),
             ('perfect model, 10% band', tuple(C.WAVES), dict(noise=False, model_error=False))]
    with ProcessPoolExecutor(NW) as ex:
        out = dict(ex.map(_case, cases))
    full = out['full']
    # time variability of the speckles inside the hole and before the hole
    h1 = S.Hole(full['opd'], full['logamp'], S.drift_modes())
    h0 = S.Hole(opd, la, S.drift_modes())
    a = S.drifts(np.random.default_rng(5), 200, C.SIGMA_PM)
    var = {k: float((h.images(a).std(1)).mean()) for k, h in (('before', h0), ('after', h1))}
    m = O.DH
    dump('steps', dict(r=r, prof_none=prof(none), prof_ideal=prof(ideal), prof_aberrated=prof(ab),
         mean_3_9=dict(none=ann(none, 3, 9), ideal=ann(ideal, 3, 9), aberrated=ann(ab, 3, 9)),
         hole=dict(before=float(ab[m].mean()), after=float(full['hist'].min())),
         hole_6_9=float(full['images'][int(full['hist'].argmin())][m & (O.RF >= 6) & (O.RF <= 9)].mean()),
         efc={k: v['hist'] .tolist() for k, v in out.items()}, speckle_rms_over_time=var,
         planet_throughput={s: float(O.planet_psf(s, 0).max()) for s in C.SEPS}))
    np.savez_compressed(RES + 'steps_images.npz', none=none, ideal=ideal, aberrated=ab,
                        efc=np.array(full['images'], np.float32), psf6=O.planet_psf(6.5, 0))


# ------------------------------------------------------------------ dark-hole ensemble
def _hole(seed):
    r = efc.dig(efc.Controller(C.WAVES), 100 + seed, n_iter=14)
    return r['opd'].astype(np.float32), r['logamp'].astype(np.float32), float(r['hist'].min()), float(r['hist'][0])


def holes():
    with ProcessPoolExecutor(NW) as ex:
        R = list(ex.map(_hole, range(C.N_HOLES)))
    np.savez_compressed(RES + 'holes.npz', opd=[r[0] for r in R], la=[r[1] for r in R])
    dump('holes', dict(contrast=[r[2] for r in R], start=[r[3] for r in R]))


def load_holes(modes=None):
    d = np.load(RES + 'holes.npz')
    modes = S.drift_modes() if modes is None else modes
    return [S.Hole(o.astype(float), l.astype(float), modes) for o, l in zip(d['opd'], d['la'])]


# ------------------------------------------------------------------ step 7: injection-recovery grid
def _grid(ih):
    hours = C.HOURS[ih]
    H, libs = load_holes(), {s: S.psf_library(s)[0] for s in C.SEPS}
    rng = np.random.default_rng([7, ih])
    null = {s: [] for s in C.SEPS}
    per = C.N_NULL // len(H)
    for h in H:
        for _ in range(per // 250):
            r, Z = S.klip(*S.observe(rng, h, 250, hours))
            for s in C.SEPS:
                null[s].append(S.matched_filter(r, Z, libs[s][rng.integers(0, 9, 250)]))
    null = {s: np.concatenate(v) for s, v in null.items()}
    rows = []
    for s in C.SEPS:
        x = null[s]
        thr = np.quantile(x, 1 - C.FPR)
        boot = [np.quantile(rng.choice(x, x.size), 1 - C.FPR) for _ in range(60)]
        for c in C.CONTRASTS:
            det = 0
            for h in H:
                n = C.N_INJ // len(H)
                P = libs[s][rng.integers(0, 9, n)]
                r, Z = S.klip(*S.observe(rng, h, n, hours, planet=c * P))
                det += int((S.matched_filter(r, Z, P) > thr).sum())
            lo, hi = S.wilson(det, C.N_INJ)
            rows.append(dict(hours=hours, sep=s, contrast=c, p=det / C.N_INJ, lo=lo, hi=hi, n=C.N_INJ))
        rows.append(dict(hours=hours, sep=s, noise_1sigma=float(x.std()), bias=float(x.mean()), threshold=float(thr),
                         thr_lo=float(np.quantile(boot, .025)), thr_hi=float(np.quantile(boot, .975)), n_null=x.size))
    return rows


def grid():
    with ProcessPoolExecutor(NW) as ex:
        R = [r for rows in ex.map(_grid, range(len(C.HOURS))) for r in rows]
    dump('grid', dict(fpr=C.FPR, cells=[r for r in R if 'p' in r], nulls=[r for r in R if 'p' not in r]))


# ------------------------------------------------------------------ steps 5-6: SNR and contrast curve
def _curve(sigma):
    H = load_holes()
    rng = np.random.default_rng([6, int(sigma)])
    seps = np.arange(3., 9.51, .5)
    res = dict(sigma_pm=sigma, sep=seps, raw=[], rdi0=[], klip=[], adi=[])
    libs, rolls = [], []
    for s in seps:
        th = rng.uniform(-.55, .3, 9)
        libs.append(np.array([O.planet_psf(s * np.cos(t), s * np.sin(t))[O.DH] for t in th]))
        rolls.append(np.array([O.planet_psf(s * np.cos(t + np.deg2rad(26)), s * np.sin(t + np.deg2rad(26)))[O.DH] for t in th]))
    acc = {k: [[] for _ in seps] for k in ('raw', 'rdi0', 'klip', 'adi')}
    for h in H:
        B, R = S.observe(rng, h, 250, 10., sigma, blocks=True)
        T = B.mean(1)
        r0, Z0 = S.klip(T, R, 0); rk, Zk = S.klip(T, R)
        raw = T - T.mean(1, keepdims=True); diff = B[:, 0] - B[:, 1]
        for i in range(len(seps)):
            j = rng.integers(0, 9, 250); P, Q = libs[i][j], rolls[i][j]
            acc['raw'][i].append(S.matched_filter(raw, Z0, P))
            acc['rdi0'][i].append(S.matched_filter(r0, Z0, P))
            acc['klip'][i].append(S.matched_filter(rk, Zk, P))
            acc['adi'][i].append(S.matched_filter(diff - diff.mean(1, keepdims=True), Z0, P - Q))
    for k in acc:
        res[k] = [float(np.concatenate(v).std()) for v in acc[k]]
    fac = [S.small_sample_threshold(s) for s in seps]
    res['mawet_factor'] = [f[0] for f in fac]; res['n_resel'] = [f[1] for f in fac]
    return res


def snr_time():
    """step 5, analytic: S/N against exposure time at 7 l/D, photon and detector noise plus a speckle floor"""
    P = S.psf_library(7.)[0][4]
    h = json.load(open(RES + 'holes.json'))
    bg = float(np.mean(h['contrast'])) + C.INCOH_TVAC + C.ZODI_EQ
    R = O.rate(C.V_TARGET)
    out = []
    for floor_name, floor in (('photons only', 0.), ('with speckle floor', None)):
        if floor is None:
            floor = json.load(open(RES + 'floor.json'))['floor']
        for c in C.CONTRASTS:
            t = np.logspace(-2, 3, 60) * 3600
            var_rate = ((bg + c * P) * R + C.DARK + C.CIC / C.T_FRAME) / S.PC_THR
            sig_w = np.sqrt((P ** 2 * var_rate).sum()) / (P ** 2).sum() / R / np.sqrt(t)
            out.append(dict(case=floor_name, contrast=c, hours=t / 3600, snr=c / np.hypot(sig_w, floor)))
    return dict(curves=out, background=bg, rate_peak=R)


def curve():
    with ProcessPoolExecutor(3) as ex:
        R = list(ex.map(_curve, (30., C.SIGMA_PM, 300.)))
    # speckle floor at 7 l/D from a 1000 h run, where photon noise is negligible
    rng = np.random.default_rng(8); L = S.psf_library(7.)[0]; x = []
    for h in load_holes():
        r, Z = S.klip(*S.observe(rng, h, 200, 3000.))
        x.append(S.matched_filter(r, Z, L[rng.integers(0, 9, 200)]))
    dump('floor', dict(floor=float(np.concatenate(x).std()), hours=3000, sep=7.))
    dump('curve', dict(hours=10., curves=R))
    dump('snr_time', snr_time())


if __name__ == '__main__':
    os.makedirs(RES, exist_ok=True)
    t = time.time()
    if sys.argv[1] == 'cnn':
        from .cnn import main; main()
    else:
        globals()[sys.argv[1]]()
    print(sys.argv[1], 'done in', round(time.time() - t), 's')
