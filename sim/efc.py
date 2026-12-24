"""Electric field conjugation with pairwise probing, one DM, photon noise and model error."""
import numpy as np
from . import config as C, optics as O


class Controller:
    def __init__(self, waves):
        self.waves = list(waves)
        self._flat = None
        self.relinearise(None)
        # probes: sinc-like patches covering the dark hole, three phases (Give'on et al. 2011)
        ax, ay = O._AX[O.USED], O._AY[O.USED]
        self.probes = []
        for ph in (0, np.pi / 2, np.pi / 4):
            p = np.sinc(10 * ax) * np.sinc(20 * ay) * np.cos(2 * np.pi * 5.5 * ax + ph)
            self.probes.append(p / np.abs(p).max())

    def relinearise(self, cmd):
        """Recompute the model Jacobian about a DM command (the flat one is cached)."""
        if cmd is None and self._flat:
            self.G, self.M, self.e, self.V = self._flat
            return
        self.G = {w: O.jacobian(w, cmd) for w in self.waves}
        self.M = np.vstack([np.vstack([g.real, g.imag]) for g in self.G.values()])
        self.e, self.V = np.linalg.eigh(self.M.T @ self.M)
        if cmd is None:
            self._flat = (self.G, self.M, self.e, self.V)

    def solve(self, E, beta):
        b = np.concatenate([np.r_[E[w].real, E[w].imag] for w in self.waves])
        return -self.V @ ((self.V.T @ (self.M.T @ b)) / (self.e + self.e[-1] * 10. ** beta))


def dig(ctrl, seed, n_iter=30, noise=True, model_error=True, amp=C.AMP_RMS, t_probe=60., eval_waves=C.WAVES,
        keep=False, wfe=C.WFE_NM,
        relin=(3, 6, 10, 15, 20)):
    """Returns history of mean dark-hole contrast, final state, optional images."""
    rng = np.random.default_rng(seed)
    opd, la = O.aberrations(rng, wfe, amp)
    if not amp: la = la * 0
    infl = O.influence((C.DM_SHIFT, -C.DM_SHIFT / 2) if model_error else (0, 0))
    gain = 1 + C.DM_GAIN_ERR * rng.standard_normal(O.NCMD) if model_error else None
    cmd = np.zeros(O.NCMD)
    R = O.rate(C.V_REF) * t_probe

    def fields(c):
        surf = O.dm_opd(c, infl, gain) * 1e-9
        return {w: O.star_field(opd + surf, la, w) for w in set(ctrl.waves) | set(eval_waves)}

    def image(F, waves=eval_waves):
        return np.mean([np.abs(F[w]) ** 2 for w in waves], 0)

    F = fields(cmd)
    hist, imgs = [image(F)[O.DH].mean()], [image(F)] if keep else []
    best = (hist[0], cmd.copy())
    ctrl.relinearise(None)
    for it in range(n_iter):
        if it in relin:
            ctrl.relinearise(cmd)
        # probe amplitude follows the current contrast
        E = {}
        amp_p = np.sqrt(max(hist[-1], 1e-9) * 3)
        for w in ctrl.waves:
            H, D = [], []
            for p in ctrl.probes:
                dE = ctrl.G[w] @ p
                s = amp_p / np.sqrt(np.mean(np.abs(dE) ** 2))
                Ip = np.abs(fields(cmd + s * p)[w][O.DH]) ** 2
                Im = np.abs(fields(cmd - s * p)[w][O.DH]) ** 2
                if noise:                    # photons only; equal split between control bands
                    k = R / len(ctrl.waves)
                    Ip = rng.poisson((Ip + C.INCOH_TVAC) * k) / k
                    Im = rng.poisson((Im + C.INCOH_TVAC) * k) / k
                D.append((Ip - Im) / 4)
                H.append(np.stack([(s * dE).real, (s * dE).imag], -1))
            H, D = np.stack(H, 1), np.stack(D, 1)          # pix x probe x 2
            HtH = np.einsum('pki,pkj->pij', H, H) + np.eye(2) * 1e-3 * amp_p ** 2
            e = np.linalg.solve(HtH, np.einsum('pki,pk->pi', H, D)[..., None])[..., 0]
            E[w] = e[:, 0] + 1j * e[:, 1]
        # try a few regularisations on the (simulated) instrument and keep the best, as testbeds do
        trials = []
        for beta in (-1, -2, -3, -4, -5):
            c = cmd + ctrl.solve(E, beta)
            Ft = fields(c)
            trials.append((image(Ft)[O.DH].mean(), c, Ft))
        m, cmd, F = min(trials, key=lambda t: t[0])
        hist.append(m)
        if keep: imgs.append(image(F))
        if m < best[0]: best = (m, cmd.copy())
    cmd = best[1]
    surf = O.dm_opd(cmd, infl, gain) * 1e-9
    return dict(hist=np.array(hist), opd=opd + surf, logamp=la, images=imgs, opd0=opd, stroke=surf)
