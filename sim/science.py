"""From dark hole to detection: drift, photons, photon counting, reference subtraction (KLIP), tests."""
import numpy as np
from scipy import stats
from . import config as C, optics as O

NEP = 20                                   # epochs: target and reference interleaved in blocks of 5
BLOCK = np.repeat(np.arange(4), 5)
IS_REF = BLOCK % 2 == 0                    # R T R T
KL = 3                                     # KLIP modes kept
NMODE = 40


def drift_modes(seed=0, slope=2.5):
    """random smooth wavefront shapes, 1 nm rms each. slope sets the spatial spectrum of the drift"""
    rng = np.random.default_rng(seed + 9000)
    return [O.smooth_noise(rng, slope) for _ in range(NMODE)]


class Hole:
    """A dark hole: static field plus its linear response to small wavefront drifts (3 wavelengths)."""
    def __init__(self, opd, logamp, modes):
        self.E = np.stack([O.star_field(opd, logamp, w)[O.DH] for w in C.WAVES])
        self.G = np.stack([[O.coronagraph(O.field(opd, logamp, w) * 2j * np.pi * m * 1e-9 / (C.LAM0 * w), w)[O.DH]
                            / np.sqrt(O.PEAK[w]) for w in C.WAVES] for m in modes], 1)   # wave x mode x pix

    def images(self, a):
        """a: (..., NMODE) drift coefficients in nm -> star intensity in the hole, contrast units"""
        out = 0
        for E, G in zip(self.E, self.G):
            F = E + a @ G
            out = out + F.real ** 2 + F.imag ** 2
        return out / len(self.E)


def drifts(rng, n, sigma_pm, corr=0.9):
    """AR(1) wavefront drift over the NEP epochs; sigma_pm = total rms wavefront drift, stationary"""
    a = np.empty((n, NEP, NMODE))
    s = sigma_pm * 1e-3 / np.sqrt(NMODE)
    a[:, 0] = rng.standard_normal((n, NMODE)) * s
    for k in range(1, NEP):
        a[:, k] = corr * a[:, k - 1] + np.sqrt(1 - corr ** 2) * s * rng.standard_normal((n, NMODE))
    return a


PC_THR = np.exp(-C.PC_NSIGMA * C.READ_NOISE / C.EM_GAIN)     # chance one electron passes the threshold


def photon_count(rng, rate_e, t_total, t_frame):
    """Sum of thresholded frames. rate_e in e-/s/pix (after QE). Returns estimated e-/s, dark-subtracted.
    Binomial form of the emccd_detect chain; the two are compared in tests/test_detector.py."""
    nfr = np.maximum(1, np.round(t_total / t_frame)).astype(int)
    lam = (rate_e + C.DARK) * t_frame + C.CIC
    p = (1 - np.exp(-lam)) * PC_THR
    k = rng.binomial(nfr, p)
    est = -np.log1p(-np.minimum(k / nfr / PC_THR, .999))     # threshold and coincidence-loss correction
    return (est - C.CIC) / t_frame - C.DARK


def observe(rng, hole, n, hours, sigma_pm=None, planet=None, incoh=C.INCOH_TVAC, vt=C.V_TARGET, chunk=250, blocks=False):
    """n independent observations -> target mean image (or its two halves if blocks), reference epochs,
    in contrast units.
    planet: (n, npix) contrast image or None. `hours` is target time; the reference gets the same number of
    hours x 0.2 (ASSUMPTION; the reference star is 12.5 times brighter)."""
    sigma_pm = C.SIGMA_PM if sigma_pm is None else sigma_pm
    npix = hole.E.shape[1]
    tgt, ref = np.empty((n, 2, npix), np.float32), np.empty((n, IS_REF.sum(), npix), np.float32)
    rt, rr = O.rate(vt), O.rate(C.V_REF)
    for i in range(0, n, chunk):
        m = min(chunk, n - i)
        I = hole.images(drifts(rng, m, sigma_pm)) + incoh + C.ZODI_EQ * np.where(IS_REF, rt / rr, 1.)[None, :, None]
        T = I[:, ~IS_REF] + (0 if planet is None else planet[i:i + m][:, None])
        nt, nr = (~IS_REF).sum(), IS_REF.sum()
        tgt[i:i + m] = (photon_count(rng, T * rt, hours * 3600 / nt, C.T_FRAME) / rt).reshape(m, 2, -1, npix).mean(2)
        ref[i:i + m] = photon_count(rng, I[:, IS_REF] * rr, .2 * hours * 3600 / nr, C.T_FRAME_REF) / rr
    return (tgt if blocks else tgt.mean(1)), ref


def klip(tgt, ref, k=KL):
    """Batched reference differential imaging with k Karhunen-Loeve modes. Returns residual and basis."""
    mu = ref.mean(1, keepdims=True)
    R = ref - mu
    R = R - R.mean(2, keepdims=True)
    t = tgt - mu[:, 0]
    t = t - t.mean(1, keepdims=True)
    if k == 0:
        return t, np.zeros((len(t), 0, t.shape[1]), t.dtype)
    w, v = np.linalg.eigh(R @ R.transpose(0, 2, 1))
    Z = v[:, :, -k:].transpose(0, 2, 1) @ R / np.sqrt(np.maximum(w[:, -k:, None], 1e-60))
    return t - ((t[:, None] @ Z.transpose(0, 2, 1)) @ Z)[:, 0], Z


def matched_filter(res, Z, tmpl):
    """flux estimate at the template position, with the template passed through the same subtraction"""
    P = tmpl - tmpl.mean(1, keepdims=True)
    if Z.shape[1]:
        P = P - ((P[:, None] @ Z.transpose(0, 2, 1)) @ Z)[:, 0]
    return (res * P).sum(1) / (P * P).sum(1)


# --- off-axis PSF library inside the hole --------------------------------------------------
def psf_library(sep, n=9):
    """planet templates at separation sep, spread over the azimuths the half dark hole can see"""
    out, pos = [], []
    amax = np.arccos(min(1, (C.DH_X + .7) / sep))
    for th in np.linspace(-amax, amax, n):
        u, v = sep * np.cos(th), sep * np.sin(th)
        out.append(O.planet_psf(u, v)[O.DH]); pos.append((u, v))
    return np.array(out, np.float32), np.array(pos)


def small_sample_threshold(sep, nsigma=5., half=True):
    """Mawet et al. 2014: multiply the noise by t sqrt(1+1/n) for the same false-alarm rate as nsigma"""
    n = max(3, int(round(2 * np.pi * sep * (.5 if half else 1))) - 1)
    return stats.t.isf(stats.norm.sf(nsigma), n - 1) * np.sqrt(1 + 1 / n), n


def wilson(k, n, z=1.96):
    p = k / n
    c = (p + z * z / 2 / n) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n)
    return c - h, c + h
