"""All figures, one style. Run from the story folder: python assets/charts.py"""
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LogNorm
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator
from PIL import Image

BLUE, ORANGE, AQUA = '#257de0', '#f47230', '#00b894'
INK, SOFT, GRID = '#191919', '#666666', '#e6e6e6'
SEQ = LinearSegmentedColormap.from_list('blue', ['#ffffff', '#cce3fd', '#84b9f3', '#338ced', '#1b64be', '#0e3d7e'])
SKY = LinearSegmentedColormap.from_list('sky', ['#06101f', '#0e3d7e', '#338ced', '#cce3fd', '#ffffff'])
plt.rcParams.update({'font.family': ['Helvetica Neue', 'Arial', 'DejaVu Sans'], 'font.size': 15, 'text.color': INK, 'axes.labelcolor': SOFT,
                     'xtick.color': SOFT, 'ytick.color': SOFT, 'axes.edgecolor': '#bbbbbb', 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': .8, 'axes.axisbelow': True,
                     'lines.linewidth': 2.4, 'lines.solid_capstyle': 'round', 'figure.facecolor': 'white', 'legend.frameon': False})
R = lambda n: json.load(open(f'results/{n}.json'))
SIZE = (12, 6.75)


def new(title, sub=None, **kw):
    fig, ax = plt.subplots(figsize=SIZE, **kw)
    head(fig, title, sub)
    return fig, ax


def head(fig, title, sub=None):
    fig.text(.04, .945, title, fontsize=22, weight='bold', va='center')
    if sub:
        fig.text(.04, .89, sub, fontsize=14, color=SOFT, va='center')


def save(fig, name, box=(.09, .11, .97, .83)):
    if box:
        fig.subplots_adjust(*box)
    fig.savefig('assets/' + name + '.png', dpi=140)
    plt.close(fig)


def p10(v, _=None):
    e = int(np.floor(np.log10(v) + 1e-9)); m = v / 10. ** e
    s = '⁰¹²³⁴⁵⁶⁷⁸⁹'
    e = ('⁻' if e < 0 else '') + ''.join(s[int(c)] for c in str(abs(e)))
    return f'10{e}' if abs(m - 1) < .05 else f'{m:.0f}×10{e}'


def logaxis(axis):
    axis.set_major_formatter(FuncFormatter(p10)); axis.set_minor_locator(NullLocator())


# 1 ------------------------------------------------------------------ contrast ladder
def ladder():
    pl = R('planets')['reference']
    rows = [('Ground based imaging, best cases', 6e-8, 4e-7, BLUE, 'near infrared, on Sirius, 0.4 to 0.9 arcsec'),
            ('Roman requirement', 1e-7, 1e-7, ORANGE, 'NASA: passed in December 2026'),
            ('Roman, ground test projection', 2.4e-8, 2.4e-8, ORANGE, '5 sigma, 10 hours, 2024 vacuum test'),
            ('Roman, best effort goal', 1e-9, 1e-8, ORANGE, 'after processing, not promised'),
            ('Jupiter around the Sun', pl['jupiter_10pc']['lo'], pl['jupiter_10pc']['hi'], AQUA, 'reflected light, albedo 0.3 to 0.6'),
            ('Earth around the Sun', pl['earth_10pc']['lo'], pl['earth_10pc']['hi'], AQUA, 'reflected light, albedo 0.2 to 0.4')]
    fig, ax = new('Roman passed its test, but another Earth is 600 times fainter still',
                  'Planet light as a fraction of star light. Each vertical line is ten times fainter')
    for i, (n, lo, hi, c, note) in enumerate(rows):
        y = len(rows) - i
        if hi > lo:
            ax.plot([lo, hi], [y, y], color=c, lw=11, solid_capstyle='round')
        else:
            ax.plot(lo, y, 'o', ms=14, color=c)
        ax.text(min(lo, hi) / 1.6, y, note, va='center', fontsize=13, color=SOFT)
    ax.set_xscale('log'); ax.set_xlim(1e-6, 1e-12); ax.set_ylim(.4, 6.6)
    ax.set_yticks(range(1, 7), [r[0] for r in rows][::-1], color=INK, fontsize=15); ax.tick_params(length=0)
    logaxis(ax.xaxis); ax.grid(axis='y', visible=False); ax.spines['left'].set_visible(False)
    ax.set_xlabel('planet to star flux ratio')
    save(fig, 'fig-01-contrast-ladder', (.3, .12, .97, .83))


# 2 ------------------------------------------------------------------ PSF with and without coronagraph (corgisim)
def psf():
    d = {k: np.load(f'data/planA/{k}.npz') for k in ('open', 'flat', 'target')}
    pk = d['target']['planet'].max() / 1e-7
    P = d['target']['planet']
    ims = [d['open']['star'] + P, d['flat']['star'] + P, d['target']['star'] + P]
    fig, axs = plt.subplots(1, 3, figsize=SIZE)
    head(fig, 'Same star, same planet: only the last picture shows it',
         'Public simulator of Roman's coronagraph, no camera noise. The planet is ten million times fainter than its star. Each panel has its own scale')
    names = ['No mask', 'Mask, mirrors at rest', 'Mask, mirrors digging']
    e = 26 * 21.8 / 1000
    y, x = np.unravel_index(P.argmax(), P.shape)
    scales = [(LogNorm(1e-5, 1e-1), 'white: one tenth of the star peak'), (LogNorm(1e-6, 3e-4), 'white: 300 millionths of the star peak'),
              (plt.Normalize(0, 1.3e-7), 'white: about one ten millionth of the star peak')]
    for a, I, n, (nm, lab) in zip(axs, ims, names, scales):
        a.imshow(I[24:77, 24:77] / pk, norm=nm, cmap=SKY, origin='lower', extent=[-e, e, -e, e])
        a.text(0, -.05, lab, transform=a.transAxes, color=SOFT, fontsize=12.5, va='top')
        a.set_title(n, fontsize=16, color=INK, loc='left'); a.set_xticks([]); a.set_yticks([]); a.grid(False)
        [s.set_visible(False) for s in a.spines.values()]
        a.add_patch(plt.Circle(((x - 50) * .0218, (y - 50) * .0218), .07, fill=False, ec=ORANGE, lw=2.4))
    axs[2].text((x - 50) * .0218, (y - 50) * .0218 - .15, 'planet', color='white', ha='center', fontsize=14)
    axs[0].plot([-.5, -.3], [-.5, -.5], color='white', lw=3); axs[0].text(-.4, -.47, '0.2 arcsec', color='white', ha='center', fontsize=12)
    fig.subplots_adjust(.04, .1, .96, .8, wspace=.05)
    save(fig, 'fig-02-psf-with-without', None)


# 3 ------------------------------------------------------------------ dark hole GIF + still
def hole_frame(ims, h, i, last):
    fig = plt.figure(figsize=SIZE)
    head(fig, 'Digging the dark hole, one correction at a time', 'Simplified model with one flexible mirror, so only half of the field can be cleared')
    a = fig.add_axes([.04, .1, .42, .72]); e = 25 * 21.8 / 1000
    a.imshow(ims[i], norm=LogNorm(1e-8, 1e-4), cmap=SKY, origin='lower', extent=[-e, e, -e, e]); a.set_xticks([]); a.set_yticks([]); a.grid(False)
    [s.set_visible(False) for s in a.spines.values()]
    b = fig.add_axes([.56, .13, .41, .66])
    b.plot(range(len(h)), h, color=GRID, lw=2.4); b.plot(range(i + 1), h[:i + 1], color=BLUE); b.plot(i, h[i], 'o', ms=11, color=BLUE, mec='white', mew=2)
    b.set_yscale('log'); b.set_ylim(1e-8, 1e-5); logaxis(b.yaxis); b.set_xlabel('correction number'); b.set_xlim(-.6, len(h) - .4)
    b.text(0, 1.03, 'mean starlight left in the hole, as a fraction of the star peak', transform=b.transAxes, color=SOFT, fontsize=14)
    b.annotate(p10(h[i]) if i else '3×10⁻⁶', (i, h[i]), xytext=(0, 14), textcoords='offset points', fontsize=16, color=INK, ha='left' if i < 12 else 'right')
    return fig


def hole():
    ims = np.load('results/steps_images.npz')['efc']; h = R('steps')['efc']['full']
    fr = []
    for i in list(range(0, 13)) + [16, 20, 24]:
        f = hole_frame(ims, h, i, False); f.canvas.draw()
        fr.append(Image.fromarray(np.asarray(f.canvas.buffer_rgba())[..., :3]).quantize(128)); plt.close(f)
    fr[0].save('assets/fig-03-dark-hole.gif', save_all=True, append_images=fr[1:], duration=[1200] + [420] * (len(fr) - 2) + [2500], loop=0)
    f = hole_frame(ims, h, 24, True); f.savefig('assets/fig-03-dark-hole-still.png', dpi=140); plt.close(f)


# 4 ------------------------------------------------------------------ detection probability heatmap
def heat():
    g = R('detect')['cells']; seps = [3., 6., 9.]; cs = [1e-7, 3e-8, 1e-8, 3e-9, 1e-9]
    fig, axs = plt.subplots(1, 3, figsize=SIZE, sharey=True)
    head(fig, 'Waiting longer pays only if the speckles keep changing',
         'Planets found in the simplified model, %. Two numbers: 95% range, where it is wider than 20 points')
    for a, (h, t) in zip(axs, (('10h', '10 hours'), ('100h frozen', '100 h, speckles repeat'), ('100h ongoing', '100 h, speckles change'))):
        C = [[next(c for c in g if (c['case'], c['sep'], c['contrast']) == (h, q, k)) for q in seps] for k in cs]
        M = np.array([[c['p'] for c in r] for r in C])
        a.imshow(M, cmap=SEQ, vmin=0, vmax=1, aspect='auto'); a.grid(False)
        for i in range(5):
            for j in range(3):
                c = C[i][j]; v, lo, hi = (100 * c[q] for q in ('p', 'lo', 'hi')); wide = hi - lo > 20
                a.text(j, i, f'{lo:.0f} to {hi:.0f}' if wide else '<1' if v < 1 else f'{v:.0f}', ha='center', va='center', fontsize=13.5 if wide else 17, color='white' if M[i, j] > .5 else INK)
        a.set_xticks(range(3), ['3', '6', '9']); a.set_yticks(range(5), [p10(c) for c in cs]); a.tick_params(length=0)
        a.set_xticks(np.arange(.5, 2), minor=True); a.set_yticks(np.arange(.5, 4), minor=True); a.grid(which='minor', color='white', lw=3); a.tick_params(which='minor', length=0)
        [s.set_visible(False) for s in a.spines.values()]
        a.set_title(t, loc='left', fontsize=16, color=INK)
    axs[1].set_xlabel('distance from the star, in units of λ/D'); axs[0].set_ylabel('planet to star flux ratio')
    fig.subplots_adjust(.1, .12, .97, .79, wspace=.06); save(fig, 'fig-04-detection-probability', None)


# 5 ------------------------------------------------------------------ ROC
def roc():
    d = R('cnn')['results']; fig, axs = plt.subplots(1, 2, figsize=SIZE, sharey=True)
    head(fig, 'In a fair match, the neural network does not beat the classic',
         'Planets at 10⁻⁸, 10 hours, simplified model. Up and to the left is better')
    for a, (k, t) in zip(axs, (('in distribution', 'Same kind of speckles as in training'), ('out of distribution', 'A new and stronger kind of speckles'))):
        for m, c in (('CNN', BLUE), ('matched filter', ORANGE)):
            f, y = np.array(d[k][m]['fpr']), np.array(d[k][m]['tpr'])
            a.plot(f, y, color=c, label={'CNN': 'small neural network', 'matched filter': 'classical matched filter'}[m])
        a.plot(f, f, color=SOFT, lw=1.5, ls=(0, (6, 4))); a.set_xscale('log'); a.set_xlim(3e-4, 1); a.set_ylim(0, 1.02); logaxis(a.xaxis)
        a.set_title(t, loc='left', fontsize=16, color=INK); a.set_xlabel('false alarm rate')
        a.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{100 * v:.0f}%'))
    axs[0].legend(loc='upper left', fontsize=14); axs[1].text(.18, .1, 'pure guessing', color=SOFT, fontsize=13)
    axs[0].set_ylabel('planets found')
    fig.subplots_adjust(.09, .12, .97, .79, wspace=.08); save(fig, 'fig-05-method-roc', None)


# 6 ------------------------------------------------------------------ planet map
def planets():
    d = R('planets'); fig, ax = new('Three known giants are on the list for the first six months',
                                    'Expected reflected light of known planets, model dependent: Jupiter size, albedo 0.5 (bars 0.2 to 0.6)')
    lod = .0502
    ax.fill_between([.151, .442], 1e-9, 1e-8, color=ORANGE, alpha=.12, lw=0)
    ax.text(.435, 7.6e-9, 'goal, narrow field', color=INK, fontsize=13, ha='right')
    ax.plot([6 * lod, 9 * lod], [1e-7, 1e-7], color=INK, lw=4); ax.text(7.4 * lod, 1.25e-7, 'requirement', ha='center', color=INK, fontsize=14)
    for r in d['planets']:
        c = ORANGE if r['target'] else BLUE
        ax.plot([r['sep']] * 2, [r['lo'], r['hi']], color=c, lw=1.6, alpha=.9 if r['target'] else .35)
        ax.plot(r['sep'], r['mid'], 'o', ms=12 if r['target'] else 8, color=c, mec='white', mew=1.5, zorder=4 if r['target'] else 3)
    for n, off, ha in (('eps Eri b', (-12, 10), 'right'), ('ups And d', (12, 6), 'left'), ('14 Her b', (-10, -26), 'right')):
        r = next(q for q in d['planets'] if q['name'] == n)
        ax.annotate(n, (r['sep'], r['mid']), xytext=off, textcoords='offset points', ha=ha, fontsize=14, weight='bold')
    for k, n in (('earth_10pc', 'Earth at 10 parsecs'), ('jupiter_10pc', 'Jupiter at 10 parsecs')):
        r = d['reference'][k]; ax.plot(r['sep'], r['mid'], 'D', ms=12, color=AQUA, mec='white', mew=1.5, zorder=5)
        ax.annotate(n, (r['sep'], r['mid']), xytext=(12, -5) if k[0] == 'e' else (12, 8), textcoords='offset points', fontsize=14)
    ax.set_xscale('log'); ax.set_yscale('log'); ax.set_xlim(.08, 1.6); ax.set_ylim(5e-11, 2.5e-7); logaxis(ax.yaxis)
    ax.xaxis.set_major_locator(FixedLocator([.1, .2, .5, 1.])); ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}')); ax.xaxis.set_minor_locator(NullLocator())
    ax.set_xlabel('distance from the star on the sky, arcseconds'); ax.set_ylabel('planet to star flux ratio')
    for c, m, l in ((ORANGE, 'o', 'first targets in reflected light'), (BLUE, 'o', 'other known giants'), (AQUA, 'D', 'solar system twins')):
        ax.plot([], [], m, color=c, ms=10, label=l)
    ax.legend(loc='upper left', fontsize=13); save(fig, 'fig-06-known-planets')


# ---- support figures, one per simulation step --------------------------------------------------
def support():
    s = R('steps'); r = s['r']
    fig, ax = new('Without help, the planet drowns even in the outskirts of the star', 'Simplified model, mean brightness around the star, 10% band')
    for k, c, l in (('prof_none', BLUE, 'no coronagraph'), ('prof_aberrated', ORANGE, 'mask, imperfect optics'), ('prof_ideal', AQUA, 'mask, perfect optics')):
        ax.plot(r, s[k], color=c); ax.text(10.85, s[k][-1], l, color=INK, fontsize=13, va='center')
    for c in (1e-7, 1e-8, 1e-9):
        ax.axhline(c, color=SOFT, lw=1.5, ls=(0, (6, 4))); ax.text(.55, c * 1.25, f'planet at {p10(c)}', fontsize=12, color=SOFT)
    ax.set_yscale('log'); logaxis(ax.yaxis); ax.set_ylim(3e-10, 2); ax.set_xlim(.5, 13.3); ax.set_xlabel('distance from the star, λ/D'); ax.set_ylabel('brightness / star peak')
    save(fig, 'support/step-01-03-profiles')

    fig, ax = new('Color, more than noise, is what stops the digging', 'Simplified model, mean starlight left in the hole after each correction')
    for k, c, l in (('perfect model, one wavelength', AQUA, 'perfect knowledge, one color'), ('+ model error', BLUE, 'photon noise and model error, one color'), ('full', ORANGE, 'everything, 10% color band')):
        v = np.minimum.accumulate(s['efc'][k]); ax.plot(v, color=c); ax.text(24.4, v[-1], l, fontsize=13, va='center')
    ax.set_yscale('log'); logaxis(ax.yaxis); ax.set_xlim(0, 37); ax.set_xticks([0, 5, 10, 15, 20]); ax.set_xlabel('correction number (best so far)'); ax.set_ylabel('contrast')
    save(fig, 'support/step-04-floor')

    g = R('snr_time')['curves']; fig, ax = new('If the speckles repeat, more time stops helping', 'Simplified model at 7 λ/D around a V = 5 star. Solid: speckles repeat. Thin: photons only')
    for k, c in ((1e-7, BLUE), (1e-8, ORANGE), (1e-9, AQUA)):
        for q in g:
            if q['contrast'] == k:
                sol = q['case'] != 'photons only'; ax.plot(q['hours'], q['snr'], color=c, lw=2.4 if sol else 1, label=f'planet at {p10(k)}' if sol else None)
    ax.axhline(5, color=SOFT, lw=1.5, ls=(0, (6, 4))); ax.text(.011, 5.5, 'S/N = 5', color=SOFT, fontsize=13)
    ax.set_xscale('log'); ax.set_yscale('log'); ax.set_ylim(.02, 300)
    for x in (ax.xaxis, ax.yaxis): x.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}')); x.set_minor_locator(NullLocator())
    ax.legend(loc='upper left', fontsize=13); ax.set_xlabel('exposure time, hours'); ax.set_ylabel('signal to noise'); save(fig, 'support/step-05-exposure')

    c = next(q for q in R('curve')['curves'] if q['sigma_pm'] == 100.); f = np.array(c['mawet_factor'])
    fig, ax = new('Subtracting a reference star buys most of the depth', 'Simplified model, 10 hours, 5 sigma limits with the small sample correction')
    for k, col, l in (('raw', BLUE, 'no subtraction'), ('adi', AQUA, 'roll subtraction (ADI)'), ('klip', ORANGE, 'reference star (KLIP)')):
        ax.plot(c['sep'], f * np.array(c[k]), color=col, label=l)
    a = R('planA')['contrast_curve']; ax.plot(a['sep'], a['five_sigma_mawet'], color=INK, lw=1.6, label='public Roman simulator, 500 seconds, no drift during a visit')
    ax.plot([6, 9], [1e-7] * 2, color=SOFT, lw=4); ax.text(9.05, 1e-7, 'requirement', fontsize=13, va='center')
    ax.set_yscale('log'); logaxis(ax.yaxis); ax.set_xlim(3, 10); ax.legend(loc='upper right', fontsize=13); ax.set_xlabel('distance from the star, λ/D'); ax.set_ylabel('faintest planet / star'); save(fig, 'support/step-06-contrast-curve')

    d = R('cnn'); fig, axs = plt.subplots(1, 2, figsize=SIZE, sharey=True); head(fig, 'Precision collapses when planets are rare and speckles are strong', 'Assuming 1 planet per 100 tested positions. Planets at 10⁻⁸, 10 hours, simplified model')
    for ax, k in zip(axs, d['results']):
        for m, col in (('CNN', BLUE), ('matched filter', ORANGE)):
            q = d['results'][k][m]; ax.plot(q['recall'], q['precision'], color=col, label={'CNN': 'small neural network', 'matched filter': 'classical matched filter'}[m])
        ax.set_title({'in distribution': 'Same kind of speckles as in training'}.get(k, 'A new and stronger kind of speckles'), loc='left', fontsize=16, color=INK); ax.set_xlabel('recall'); ax.set_ylim(0, 1); ax.set_xlim(0, 1)
    axs[0].legend(fontsize=13); axs[0].set_ylabel('precision'); fig.subplots_adjust(.08, .12, .97, .79, wspace=.08); save(fig, 'support/step-08-precision-recall', None)

    I = np.load('results/planA_images.npz'); fig, axs = plt.subplots(1, 2, figsize=SIZE); head(fig, 'Public Roman simulator: the planet survives the subtraction', '500 seconds of simulated photon counting frames, planet at 10⁻⁷. Color scale in flux ratio')
    for ax, k, n in zip(axs, ('target', 'residual'), ('Target star', 'After subtracting the reference star')):
        im = ax.imshow(I[k][24:77, 24:77], cmap=SKY, vmin=-2e-8, vmax=1.2e-7, origin='lower'); ax.set_title(n, loc='left', fontsize=16, color=INK); ax.set_xticks([]); ax.set_yticks([]); ax.grid(False); [s.set_visible(False) for s in ax.spines.values()]
        ax.set_facecolor('#06101f'); ax.add_patch(plt.Circle((34 - 24, 50 - 24), 3.2, fill=False, ec=ORANGE, lw=2.4))
    cb = fig.colorbar(im, cax=fig.add_axes([.9, .15, .018, .55]), ticks=[0, 5e-8, 1e-7]); cb.ax.set_yticklabels(['0', '5×10⁻⁸', '10⁻⁷']); cb.outline.set_visible(False)
    fig.subplots_adjust(.04, .06, .86, .8, wspace=.05); save(fig, 'support/plan-a-corgisim', None)


if __name__ == '__main__':
    for f in (ladder, psf, hole, heat, roc, planets, support):
        f()
