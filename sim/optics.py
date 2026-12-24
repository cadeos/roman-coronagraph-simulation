"""Minimal Fourier-optics model: obscured pupil, hard-edge Lyot coronagraph, one DM."""
import os
import numpy as np
from functools import lru_cache
from . import config as C

x = (np.arange(C.NPUP) + .5) / C.NPUP - .5
X, Y = np.meshgrid(x, x)
RP = np.hypot(X, Y)
DX = 1. / C.NPUP
NPIX = 2 * int(round(C.FOV / C.PIX))
f = (np.arange(NPIX) - NPIX / 2 + .5) * C.PIX
FX, FY = np.meshgrid(f, f)
RF = np.hypot(FX, FY)
DH = (RF >= C.DH_IN) & (RF <= C.DH_OUT) & (FX >= C.DH_X)


def _pupil(rin, rout, w):
    p = ((RP <= rout / 2) & (RP >= rin / 2)).astype(float)
    for k in range(6):                       # six struts, 60 degrees apart
        a = np.deg2rad(60 * k + 15)
        along, across = X * np.cos(a) + Y * np.sin(a), -X * np.sin(a) + Y * np.cos(a)
        p[(along > 0) & (np.abs(across) < w / 2)] = 0
    return p


PUPIL = _pupil(C.OBSC, 1.0, C.STRUT)
LYOT = _pupil(C.LYOT_IN, C.LYOT_OUT, C.LYOT_STRUT)

OPEN = PUPIL                                  # unapodised aperture
_apo = os.path.join(os.path.dirname(__file__), '..', 'data', 'apodizer.npz')
APOD = np.load(_apo)['A'].astype(float) if os.path.exists(_apo) else OPEN
ENTR = PUPIL * APOD                           # entrance pupil with the apodiser in place


@lru_cache(None)
def _mats(w):
    """MFT matrices at relative wavelength w. Focal coordinates are fixed on the detector (lambda0/D)."""
    n = 64                                   # samples across the occulter
    g = ((np.arange(n) + .5) / n - .5) * 2 * C.R_FPM
    occ = (np.hypot(*np.meshgrid(g, g)) <= C.R_FPM).astype(float)
    dg = g[1] - g[0]
    Ain = np.exp(-2j * np.pi * np.outer(g, x) / w) * DX
    Aback = np.exp(2j * np.pi * np.outer(x, g) / w) * dg / w
    Aout = np.exp(-2j * np.pi * np.outer(f, x) / w) * DX / w
    return Ain, Aback, Aout, occ


def to_focal(E, w=1.0):
    A = _mats(w)[2]
    return A @ E @ A.T


def lyot_plane(E, w=1.0, fpm=True):
    """Field before the Lyot stop, Babinet form (Soummer et al. 2007)."""
    if not fpm:
        return E
    Ain, Aback, _, occ = _mats(w)
    return E - Aback @ (occ * (Ain @ E @ Ain.T)) @ Aback.T


def coronagraph(E, w=1.0, fpm=True):
    return to_focal(lyot_plane(E, w, fpm) * LYOT, w)


# Peak of the unocculted star through the Lyot stop: normalisation of all "contrast" values.
PEAK = {w: (np.abs((ENTR * LYOT).sum()) * DX**2 / w) ** 2 for w in C.WAVES}


def tilt(u, v, w=1.0):
    return np.exp(2j * np.pi * (X * u + Y * v) / w)


def planet_psf(u, v, waves=C.WAVES):
    """Off-axis PSF at (u,v) lambda0/D, unit = unocculted peak."""
    return np.mean([np.abs(coronagraph(ENTR * tilt(u, v, w), w)) ** 2 / PEAK[w] for w in waves], 0)


# ---------------------------------------------------------------- aberrations
def smooth_noise(rng, slope=C.PSD_SLOPE, lo=0.0):
    k = np.hypot(*np.meshgrid(np.fft.fftfreq(C.NPUP, DX), np.fft.fftfreq(C.NPUP, DX)))
    a = 1 / (1 + k / 2) ** (slope / 2)       # PSD ~ k^-slope beyond 2 cycles/aperture
    a[(k > 40) | (k < lo)] = 0
    s = np.fft.ifft2(np.fft.fft2(rng.standard_normal(k.shape)) * a).real
    m = PUPIL > 0
    s -= s[m].mean()
    return s / s[m].std()


def aberrations(rng, wfe_nm=C.WFE_NM, amp=C.AMP_RMS):
    """returns (optical path difference in m, log-amplitude)"""
    return smooth_noise(rng) * wfe_nm * 1e-9, smooth_noise(rng) * amp


# ---------------------------------------------------------------- deformable mirror
ACT = (np.arange(C.NACT) - (C.NACT - 1) / 2) / C.NACT
_AX, _AY = np.meshgrid(ACT, ACT)
USED = (np.hypot(_AX, _AY) < .5 + 1.0 / C.NACT) & (np.hypot(_AX, _AY) > C.OBSC / 2 - 1.0 / C.NACT)
NCMD = int(USED.sum())


def influence(shift=(0., 0.)):
    s = 0.6 / C.NACT                         # Gaussian influence function
    gx = np.exp(-((x[:, None] - ACT[None] - shift[0] / C.NACT) / s) ** 2 / 2)
    gy = np.exp(-((x[:, None] - ACT[None] - shift[1] / C.NACT) / s) ** 2 / 2)
    return gy, gx


def dm_opd(cmd, infl, gain=None):
    g = np.zeros((C.NACT, C.NACT))
    g[USED] = cmd if gain is None else cmd * gain
    return infl[0] @ g @ infl[1].T


def field(opd, logamp=0., w=1.0, extra=1.0):
    lam = C.LAM0 * w
    return ENTR * np.exp(logamp + 2j * np.pi * opd / lam) * extra


def star_field(opd, logamp=0., w=1.0):
    return coronagraph(field(opd, logamp, w), w) / np.sqrt(PEAK[w])


def jacobian(w=1.0, cmd=None):
    """d(field in dark hole)/d(actuator OPD in nm) for the MODEL: no aberrations, perfect registration,
    linearised about the commanded DM shape `cmd` (flat if None)."""
    infl = influence()
    E0 = field(dm_opd(cmd, infl) * 1e-9, 0., w) if cmd is not None else ENTR
    G = np.empty((DH.sum(), NCMD), complex)
    for i, (r, c) in enumerate(zip(*np.nonzero(USED))):
        phi = np.outer(infl[0][:, r], infl[1][:, c]) * 2 * np.pi * 1e-9 / (C.LAM0 * w)
        G[:, i] = coronagraph(E0 * 1j * phi, w)[DH] / np.sqrt(PEAK[w])
    return G


# ---------------------------------------------------------------- photometry
_psf = planet_psf(6., 2.)
_core = np.sort(_psf.ravel())[::-1]
_n = int(C.RESEL_PIX)
CORE_SUM = _core[:_n].sum() + (C.RESEL_PIX - _n) * _core[_n]
# photo-electrons/s in a pixel per unit contrast, V=5 star. Anchored on the published CGI rate.
RATE_PEAK_V5 = C.RATE_1E7_V5 / 1e-7 / CORE_SUM * C.QE_EFF


def rate(vmag):
    return RATE_PEAK_V5 * 10 ** (-.4 * (vmag - 5))
