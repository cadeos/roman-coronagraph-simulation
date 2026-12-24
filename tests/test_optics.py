import numpy as np, pytest
from scipy.special import j1
from sim import config as C, optics as O


def test_energy_conservation_parseval():
    """a Fourier propagation must keep the energy: focal-plane sum over a full period = pupil sum"""
    n = O.C.NPUP // 4
    E = (O.OPEN * O.tilt(3, 1))[::4, ::4]; x = O.x[::4]
    f = np.arange(n) - n / 2                        # one full period at lambda/D sampling
    A = np.exp(-2j * np.pi * np.outer(f, x)) / n
    F = A @ E @ A.T
    assert np.isclose((np.abs(F) ** 2).sum(), (np.abs(E) ** 2).sum() / n ** 2, rtol=1e-10)


def test_airy_limit():
    """clear circular aperture against the analytic Airy pattern"""
    circ = (O.RP <= .5).astype(float)
    I = np.abs(O.to_focal(circ)) ** 2 / (circ.sum() * O.DX ** 2) ** 2
    v = np.pi * O.RF
    airy = (2 * j1(v) / v) ** 2
    assert np.abs(I - airy).max() < 4e-3
    m = (O.RF > 3) & (O.RF < 9)
    assert abs(I[m].mean() / airy[m].mean() - 1) < .1


def test_occulter_only_removes_light():
    """energy before the Lyot stop with the occulter is not larger than without it"""
    full = (np.abs(O.lyot_plane(O.OPEN, fpm=False)) ** 2).sum()
    masked = (np.abs(O.lyot_plane(O.OPEN)) ** 2).sum()
    assert masked < full


def test_speckle_contrast_against_analytic():
    """a pure phase ripple of a rad makes two speckles of intensity (a/2)^2 (small-phase limit)"""
    a = 2e-3
    d = O.ENTR * (np.exp(1j * a * np.cos(2 * np.pi * 6 * O.X)) - 1)      # the ripple's own field
    I = np.abs(O.coronagraph(d)) ** 2 / O.PEAK[1.0]
    expected = (a / 2) ** 2 * O.planet_psf(6, 0, (1.0,)).max()
    assert I.max() == pytest.approx(expected, rel=.05)


def test_planet_is_transmitted_star_is_not():
    star = np.abs(O.star_field(0 * O.X)) ** 2
    assert star[O.DH].mean() < 1e-6
    assert O.planet_psf(6, 0).max() > .5


def test_core_rate_matches_published_anchor():
    """0.22 photons/s per resolution element for 1e-7 around V=5 (Zellem et al. 2022)"""
    assert O.rate(5.) * 1e-7 * O.CORE_SUM / C.QE_EFF == pytest.approx(.22, rel=1e-6)
    assert O.rate(2.26) / O.rate(5.) == pytest.approx(12.47, rel=1e-3)
