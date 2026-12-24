"""Step 8: matched filter on KLIP residuals against a small CNN, in and out of distribution."""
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
    X, F, Y, K = [], [], [], []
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
        Y.append(y); K.append(c)
    return np.concatenate(X)[:, None], np.concatenate(F), np.concatenate(Y).astype(np.float32), np.concatenate(K)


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


def main():
    torch.manual_seed(0); torch.set_num_threads(4)
    train_h, test_h = load_holes()[:10], load_holes()[10:]
    X, _, y, _ = make(train_h, 40000, 1, (2e-9, 5e-8), C.SIGMA_PM)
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

    def score(X):
        with torch.no_grad():
            return torch.cat([net(b) for b in torch.tensor(X).split(4096)]).numpy()
    TEST = 1e-8                            # one fixed, hard contrast for every test
    # OOD: rougher drift shapes (flatter spectrum) and three times larger drift
    ood_h = load_holes(S.drift_modes(77, slope=1.0))[10:]
    sets = {'in distribution': (test_h, C.SIGMA_PM, 2), 'out of distribution': (ood_h, 3 * C.SIGMA_PM, 3)}
    out, frozen = {}, {}
    for name, (hs, sig, seed) in sets.items():
        X, mf, y, _ = make(hs, 48000, seed, (TEST, TEST), sig)
        cn = score(X); y = y > .5
        out[name] = {}
        for m, s in (('matched filter', mf), ('CNN', cn)):
            s0, s1 = s[~y], s[y]
            if name == 'in distribution':
                frozen[m] = {f: float(np.quantile(s0, 1 - f)) for f in (1e-2, 1e-3)}
            fpr, tpr = roc(s0, s1)
            prev = .01                     # precision depends on prevalence: 1% of tested positions, ASSUMPTION
            rng = np.random.default_rng(0)
            bs = [auc(rng.choice(s0, 4000), rng.choice(s1, 4000)) for _ in range(100)]
            fr = {}
            for f, t in frozen[m].items():
                a, b = int((s0 > t).sum()), int((s1 > t).sum())
                fr[str(f)] = dict(fpr=a / len(s0), fpr_ci=S.wilson(a, len(s0)), tpr=b / len(s1), tpr_ci=S.wilson(b, len(s1)))
            out[name][m] = dict(fpr=fpr, tpr=tpr, recall=tpr, precision=prev * tpr / np.maximum(prev * tpr + (1 - prev) * fpr, 1e-12),
                                auc=auc(s0, s1), auc_ci=[float(np.quantile(bs, q)) for q in (.025, .975)], frozen_threshold=fr)
            print(name, m, 'AUC %.3f' % out[name][m]['auc'], {k: (round(v['fpr'], 4), round(v['tpr'], 3)) for k, v in fr.items()})
    dump('cnn', dict(contrast=TEST, hours=HOURS, prevalence=.01, n_test=48000, results=out,
                     note='CNN trained only on simulated residuals; nothing here says it would work on real data'))
