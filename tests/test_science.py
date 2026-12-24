import numpy as np, pytest
from scipy import stats
from pyklip.klip import klip_math
from sim import config as C, optics as O, efc, science as S


@pytest.fixture(scope='module')
def hole():
    opd, la = O.aberrations(np.random.default_rng(3), wfe_nm=.2, amp=.0002)
    return S.Hole(opd, la, S.drift_modes())


def test_linear_drift_model_matches_full_propagation(hole):
    opd, la = O.aberrations(np.random.default_rng(3), wfe_nm=.2, amp=.0002)
    a = np.random.default_rng(1).standard_normal(S.NMODE) * .1 / np.sqrt(S.NMODE)      # 100 pm rms
    d = sum(k * m for k, m in zip(a, S.drift_modes())) * 1e-9
    truth = np.mean([np.abs(O.star_field(opd + d, la, w)[O.DH]) ** 2 for w in C.WAVES], 0)
    assert np.allclose(hole.images(a[None])[0], truth, rtol=.05, atol=2e-10)


def test_klip_matches_pyklip():
    rng = np.random.default_rng(0)
    R = rng.standard_normal((10, 300)) + 3 * rng.standard_normal((10, 1)) * rng.standard_normal(300)
    t = rng.standard_normal(300)
    ours, _ = S.klip(t[None], R[None], 3)
    mu = R.mean(0)
    theirs = klip_math(t - mu, R - mu, np.array([3]))[:, 0]
    assert np.allclose(ours[0], theirs - theirs.mean(), atol=1e-6)


def test_injected_flux_is_recovered(hole):
    rng = np.random.default_rng(2)
    P = np.repeat(S.psf_library(6.)[0][4][None], 200, 0)
    r, Z = S.klip(*S.observe(rng, hole, 200, 100., 30., planet=1e-7 * P))
    f = S.matched_filter(r, Z, P)
    assert f.mean() == pytest.approx(1e-7, rel=.03)


def test_seed_reproducibility(hole):
    a = S.observe(np.random.default_rng(4), hole, 20, 1.)[0]
    b = S.observe(np.random.default_rng(4), hole, 20, 1.)[0]
    c = S.observe(np.random.default_rng(5), hole, 20, 1.)[0]
    assert np.array_equal(a, b) and not np.array_equal(a, c)


def test_mawet_penalty():
    """small-sample 5 sigma has the same false-alarm rate as Gaussian 5 sigma, by Monte Carlo at 3 sigma"""
    f, n = S.small_sample_threshold(3., 3.)
    x = np.random.default_rng(0).standard_normal((400000, n + 1))
    stat = (x[:, 0] - x[:, 1:].mean(1)) / x[:, 1:].std(1, ddof=1)
    assert (stat > f).mean() == pytest.approx(stats.norm.sf(3), rel=.2)
    assert S.small_sample_threshold(9.)[0] < S.small_sample_threshold(3.)[0]


def test_efc_improves_contrast_and_is_reproducible():
    c = efc.Controller((1.0,))
    kw = dict(n_iter=3, eval_waves=(1.0,), relin=())
    a, b = efc.dig(c, 1, **kw), efc.dig(c, 1, **kw)
    assert a['hist'][-1] < a['hist'][0] / 50
    assert np.array_equal(a['hist'], b['hist'])
