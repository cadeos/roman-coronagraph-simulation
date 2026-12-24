"""Numerical design of a grey apodiser for the obscured pupil (cached in data/apodizer.npz).

Convex problem: keep the apodiser as close to fully open as possible while minimising the diffracted
starlight left in a 2.6-10.2 lambda/D annulus over the 10% band. Same family of idea as an apodised-pupil
Lyot / shaped-pupil coronagraph; it is NOT any flight mask.
The stored file is a frozen input: it was made before the seed below was fixed, and the registered results use it.
A redesign differs by about 1e-5 in transmission, which is enough to change single dark holes by up to 23%.
"""
import sys
import numpy as np, torch
from . import config as C, optics as O


def design(weight=1e5, n=1500, lyot=None):
    lyot = O.LYOT if lyot is None else lyot
    P = torch.tensor(O.PUPIL)
    ann = torch.tensor((O.RF > 2.6) & (O.RF < 10.2))
    sysm = []
    for w in C.WAVES:
        a, b, c, occ = O._mats(w)
        sysm.append([torch.tensor(m, dtype=torch.complex128) for m in (a, b, c, occ)])
    L = torch.tensor(lyot, dtype=torch.complex128)
    pk = (O.PUPIL * lyot).sum() * O.DX ** 2

    def loss(A):
        Ac = A.to(torch.complex128)
        s = 0.
        for a, b, c, occ in sysm:
            E = (Ac - b @ (occ * (a @ Ac @ a.T)) @ b.T) * L
            s = s + (torch.abs((c @ E @ c.T)[ann]) ** 2).mean() / pk ** 2
        return s / len(sysm) * weight + ((P - A) ** 2).mean(), s / len(sysm)
    # step from a power iteration on the Hessian
    torch.manual_seed(0)
    v = torch.randn_like(P)
    for _ in range(25):
        v = (v / v.norm()).requires_grad_(True)
        z = torch.zeros_like(P, requires_grad=True)
        g, = torch.autograd.grad(loss(v)[0] - loss(0 * v)[0] + 2 * (P * v).mean(), v)
        lip, v = g.norm().item(), g.detach()
    A = P.clone(); Y = A.clone(); t = 1.
    for i in range(n):                       # FISTA with box constraint
        Y.requires_grad_(True)
        g, = torch.autograd.grad(loss(Y)[0], Y)
        with torch.no_grad():
            new = torch.minimum(torch.clamp(Y - g / lip, min=0), P)
            t2 = (1 + (1 + 4 * t * t) ** .5) / 2
            Y = new + (t - 1) / t2 * (new - A)
            A, t = new, t2
    return A.numpy(), float(loss(A)[1])


if __name__ == '__main__':
    A, c = design()
    out = sys.argv[1] if len(sys.argv) > 1 else 'data/apodizer.npz'
    np.savez_compressed(out, A=A.astype(np.float32))
    print('apodiser: mean annulus intensity (open-pupil peak units)', c, 'transmission', A.sum() / O.PUPIL.sum())
