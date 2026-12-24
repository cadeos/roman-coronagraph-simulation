"""Step 8: matched filter on KLIP residuals against a small CNN, on familiar and on new speckles.

matched filter   flux estimate divided by the noise expected AT THAT SEPARATION (learned on the training holes),
                 which is standard practice. Without it the filter is unfairly weak at a fixed false alarm rate.
CNN              trained on the familiar speckles
CNN retrained    control: same network trained on the new speckles. It separates "harder" from "unfamiliar".
Intervals resample whole dark holes, because images from the same hole are not independent.
"""
import json
import numpy as np, torch
from torch import nn
from . import config as C, optics as O, science as S
from .run import load_holes, dump

HOURS, HALF = 10., 7                       # one exposure time; 15x15 pixel patches
IY, IX = np.nonzero(O.DH)


def positions(n, rng):
    r = rng.uniform(4., 8.7, n)
    th = rng.uniform(-1, 1, n) * np.arccos(np.minimum(1, 1.9 / r)) * .95
    return r * np.cos(th), r * np.sin(th)


def make(holes, n, seed, contrasts, sigma, nbank=360):
    """n observations, half with a planet at the tested position. Returns patches, matched-filter score, label"""
    rng = np.random.default_rng(seed)
    bank_uv = np.array(positions(nbank, rng)).T
    bank = np.array([O.planet_psf(u, v)[O.DH] for u, v in bank_uv], np.float32)
    X, F, Y, K, Q = [], [], [], [], []
    per = n // len(holes)
    for h in holes:
        j = rng.integers(0, nbank, per); y = rng.random(per) < .5
        c = np.exp(rng.uniform(np.log(contrasts[0]), np.log(contrasts[1]), per)) * y
        r, Z = S.klip(*S.observe(rng, h, per, HOURS, sigma, planet=c[:, None] * bank[j]))
        sd = r.std(1, keepdims=True)
        F.append(S.matched_filter(r, Z, bank[j]) / sd[:, 0])
        full = np.zeros((per, O.NPIX + 2 * HALF, O.NPIX + 2 * HALF), np.float32)
        full[:, IY + HALF, IX + HALF] = r / sd
        px = np.round(bank_uv[j] / C.PIX + O.NPIX / 2 - .5).astype(int) + HALF
        X.append(np.stack([full[i, b - HALF:b + HALF + 1, a - HALF:a + HALF + 1] for i, (a, b) in enumerate(px)]))
        Y.append(y); K.append(c); Q.append(np.hypot(*bank_uv[j].T))
    return np.concatenate(X)[:, None], np.concatenate(F), np.concatenate(Y).astype(np.float32), np.concatenate(Q)


class Net(nn.Module):
    def __init__(self):
        super().__init__()
        self.f = nn.Sequential(nn.Conv2d(1, 16, 3, padding=1), nn.ReLU(), nn.Conv2d(16, 16, 3, padding=1), nn.ReLU(),
                               nn.MaxPool2d(2), nn.Conv2d(16, 32, 3, padding=1), nn.ReLU(), nn.Flatten(),
                               nn.Linear(32 * 49, 32), nn.ReLU(), nn.Dropout(.3), nn.Linear(32, 1))

    def forward(self, x):
        return self.f(x)[:, 0]


def roc(s0, s1):
    """null scores, planet scores -> fpr, tpr on a common grid of thresholds"""
    fpr = np.unique(np.r_[np.logspace(-3.5, 0, 80)])
    thr = np.quantile(s0, 1 - fpr)
    return fpr, np.array([(s1 > t).mean() for t in thr])


def auc(s0, s1):
    r = np.argsort(np.argsort(np.r_[s0, s1])) + 1
    return float((r[len(s0):].sum() - len(s1) * (len(s1) + 1) / 2) / len(s0) / len(s1))


def train(holes, sigma, seed):
    torch.manual_seed(0)
    X, mf, y, sep = make(holes, 40000, seed, (2e-9, 5e-8), sigma)
    n0 = y < .5                            # noise against separation from planet-free images only
    edges = np.linspace(4., 8.7, 9); mid = (edges[1:] + edges[:-1]) / 2
    sd = [mf[n0 & (sep >= a) & (sep <= b)].std() for a, b in zip(edges[:-1], edges[1:])]
    net = Net(); opt = torch.optim.Adam(net.parameters(), 1e-3, weight_decay=1e-4)
    X, y = torch.tensor(X), torch.tensor(y); nv = 4000
    # validation = held-out observations of the last training hole, used only to pick the epoch
    best = (9, None); g = torch.Generator().manual_seed(0)
    for ep in range(8):
        net.train(); idx = torch.randperm(len(X) - nv, generator=g)
        for b in idx.split(256):
            opt.zero_grad(); nn.functional.binary_cross_entropy_with_logits(net(X[b]), y[b]).backward(); opt.step()
        net.eval()
        with torch.no_grad():
            v = float(nn.functional.binary_cross_entropy_with_logits(net(X[-nv:]), y[-nv:]))
        print('epoch', ep, 'val', round(v, 4), flush=True)
        if v < best[0]:
            best = (v, {k: t.clone() for k, t in net.state_dict().items()})
    net.load_state_dict(best[1]); net.eval()
    return net, lambda q: np.interp(q, mid, sd)


def score(net, X):
    with torch.no_grad():
        return torch.cat([net(b) for b in torch.tensor(X).split(4096)]).numpy()


def main():
    torch.set_num_threads(4)
    new_modes = S.drift_modes(77, slope=1.0)   # new kind: rougher drift shapes AND three times larger drift
    old, new = load_holes(), load_holes(new_modes)
    net, noise = train(old[:10], C.SIGMA_PM, 1)
    ctl, _ = train(new[:10], 3 * C.SIGMA_PM, 4)
    TEST = 1e-8                            # one fixed, hard contrast for every test
    sets = {'in distribution': (old[10:], C.SIGMA_PM, 2), 'out of distribution': (new[10:], 3 * C.SIGMA_PM, 3)}
    out, frozen, prev = {}, {}, .01        # prev: 1% of tested positions hold a planet, ASSUMPTION
    for name, (hs, sig, seed) in sets.items():
        X, mf, y, sep = make(hs, 48000, seed, (TEST, TEST), sig)
        y = y > .5; hole = np.repeat(np.arange(len(hs)), len(y) // len(hs))
        S_ = {'matched filter': mf / noise(sep), 'CNN': score(net, X), 'matched filter, not calibrated': mf}
        if name != 'in distribution':
            S_['CNN retrained'] = score(ctl, X)
        out[name] = {}
        for m, s in S_.items():
            s0, s1 = s[~y], s[y]
            if name == 'in distribution':
                frozen[m] = {f: float(np.quantile(s0, 1 - f)) for f in (1e-2, 1e-3)}
            fpr, tpr = roc(s0, s1)
            rng = np.random.default_rng(0); bs = {'auc': [], .01: [], .001: []}
            for _ in range(200):           # resample whole dark holes; threshold recomputed each time
                pick = rng.integers(0, len(hs), len(hs))
                a = np.concatenate([s[(hole == k) & ~y] for k in pick]); b = np.concatenate([s[(hole == k) & y] for k in pick])
                bs['auc'].append(auc(a, b))
                for f in (.01, .001):
                    bs[f].append(float((b > np.quantile(a, 1 - f)).mean()))
            ci = lambda k: [float(np.quantile(bs[k], q)) for q in (.025, .975)]
            own = {str(f): dict(tpr=float((s1 > np.quantile(s0, 1 - f)).mean()), tpr_ci=ci(f)) for f in (.01, .001)}
            fr = {}
            for f, t in frozen.get(m, {}).items():
                per = [float((s[(hole == k) & ~y] > t).mean()) for k in range(len(hs))]
                fr[str(f)] = dict(fpr=float((s0 > t).mean()), fpr_per_hole=per, tpr=float((s1 > t).mean()))
            out[name][m] = dict(fpr=fpr, tpr=tpr, recall=tpr, precision=prev * tpr / np.maximum(prev * tpr + (1 - prev) * fpr, 1e-12),
                                auc=auc(s0, s1), auc_ci=ci('auc'), own_threshold=own, frozen_threshold=fr)
            print(name, '|', m, 'AUC %.3f' % out[name][m]['auc'], np.round(ci('auc'), 3), 'own', {k: (round(v['tpr'], 3), np.round(v['tpr_ci'], 3)) for k, v in own.items()},
                  'frozen', {k: (round(v['fpr'], 4), round(v['tpr'], 3), np.round(v['fpr_per_hole'], 4)) for k, v in fr.items()}, flush=True)
    dump('cnn', dict(contrast=TEST, hours=HOURS, prevalence=prev, n_test=48000, results=out,
                     note='CNN trained only on simulated residuals; nothing here says it would work on real data'))
