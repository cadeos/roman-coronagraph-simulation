"""Plan A, stage 3: reference subtraction (one-mode RDI: least-squares scaled reference) and 5-sigma curve for the corgisim frames. Run in the project venv."""
import json
import numpy as np
from scipy import stats
D, FR, LOD = 'data/planA/', 1e-7, 50.19 / 21.8       # pixels per lambda/D
L = lambda n: np.load(D + n + '.npz')
t = L('target'); planet = t['planet']
rate = lambda n, d: (L('pc_' + n)['mean_e'] - L('pc_' + d)['mean_e']) / float(L('pc_' + n)['exptime'])
T, R = rate('target', 'dark'), rate('ref', 'darkref')
yy, xx = np.indices(T.shape) - 50.
rad = np.hypot(xx, yy) / LOD
peak = planet.max() / FR                             # e-/s per unit flux ratio, off-axis PSF peak
z = (rad > 3) & (rad < 9.5)
res = np.full(T.shape, np.nan)
t0, r0 = T[z] - T[z].mean(), R[z] - R[z].mean()
res[z] = t0 - (t0 @ r0) / (r0 @ r0) * r0
py, px = np.unravel_index(planet.argmax(), planet.shape)


def ap(I, y, x, r=1.3):
    m = np.hypot(yy + 50 - y, xx + 50 - x) <= r
    return np.nansum(I[m]) / m.sum() * 5.31


unit = ap(planet, py, px) / FR                       # aperture sum per unit flux ratio
sep0 = rad[py, px]; pa0 = np.arctan2(py - 50, px - 50)
curve = []
for s in np.arange(3.5, 9.01, .5):
    n = int(2 * np.pi * s)
    a = pa0 + np.arange(n) * 2 * np.pi / n
    v = np.array([ap(res, 50 + s * LOD * np.sin(k), 50 + s * LOD * np.cos(k)) for k in a])
    v = v[np.abs(np.angle(np.exp(1j * (a - pa0)))) * s > 2.] if abs(s - sep0) < 2 else v
    k = len(v); sd = v.std(ddof=1)
    curve.append((s, 5 * sd / unit, stats.t.isf(stats.norm.sf(5), k - 1) * np.sqrt(1 + 1 / k) * sd / unit))
n = int(2 * np.pi * sep0); a = pa0 + np.arange(1, n) * 2 * np.pi / n
v = np.array([ap(res, 50 + sep0 * LOD * np.sin(k), 50 + sep0 * LOD * np.cos(k)) for k in a])[1:-1]
f = ap(res, py, px); snr = (f - v.mean()) / (v.std(ddof=1) * np.sqrt(1 + 1 / len(v)))
fpf = stats.t.sf(snr, len(v) - 1)
ni = {k: [float(L(k)['star'][(rad > a) & (rad < b)].mean() / peak * (10 ** (-.4 * 2.74) if k == 'ref' else 1))
          for a, b in ((3, 6), (6, 9))] for k in ('open', 'flat', 'target', 'ref')}
out = dict(what='corgisim HLC Band 1, V=5 G0V + 1e-7 companion; 100 x 5 s photon-counted target frames, 100 x 0.4 s on a V=2.26 A0V reference',
           separation_lod=float(sep0), recovered_flux_ratio=float((f - v.mean()) / unit), snr_mawet=float(snr),
           gaussian_equivalent_sigma=float(stats.norm.isf(fpf)), n_resel=len(v),
           normalised_intensity_3to6_6to9=ni, planet_rate_total_e_s=float(planet.sum()),
           contrast_curve=dict(sep=[c[0] for c in curve], five_sigma_gauss=[c[1] for c in curve], five_sigma_mawet=[c[2] for c in curve]))
json.dump(out, open('results/planA.json', 'w'), indent=1)
np.savez_compressed('results/planA_images.npz', target=T / peak, residual=res / peak)
print(json.dumps(out, indent=1))
