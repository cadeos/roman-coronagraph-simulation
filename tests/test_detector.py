import warnings
import numpy as np, pytest
from sim import config as C, science as S

warnings.filterwarnings('ignore')


def test_photon_counting_against_emccd_detect():
    """our binomial shortcut against frames from the public EMCCD simulator (emccd_detect)"""
    from emccd_detect.emccd_detect import EMCCDDetect
    np.random.seed(0)
    rate, tf, n, bias = .03, 2., 300, 1500.
    det = EMCCDDetect(em_gain=C.EM_GAIN, full_well_image=90000., full_well_serial=105000., dark_current=C.DARK,
                      cic=C.CIC, read_noise=C.READ_NOISE, bias=bias, qe=1., cr_rate=0., pixel_pitch=13e-6, eperdn=1.,
                      nbits=64, numel_gain_register=604, fast_gain_mode=True, gain_CIC_Q=0)
    f = np.array([det.sim_sub_frame(np.full((40, 40), rate), tf).astype(float) for _ in range(n)]) - bias
    sim = (f > C.PC_NSIGMA * C.READ_NOISE).mean()
    lam = (rate + C.DARK) * tf + C.CIC
    ours = (1 - np.exp(-lam)) * S.PC_THR
    assert sim == pytest.approx(ours, rel=.05)


def test_photon_counting_is_unbiased():
    rng = np.random.default_rng(0)
    for rate in (1e-3, .03):
        e = S.photon_count(rng, np.full(20000, rate), 3600., 2.)
        assert e.mean() == pytest.approx(rate, rel=.02)
