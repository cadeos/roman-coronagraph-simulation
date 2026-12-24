"""Plan A: one end-to-end case with the community tools (corgisim optics + detector, corgidrp steps).

stage 1  optics    noiseless images from corgisim (Roman preflight PROPER prescription, HLC, Band 1)
stage 2  frames    EMCCD L1 frames from corgisim's detector model, reduced with corgidrp step functions
Usage: python run_corgisim.py optics|frames OUTDIR
Simplifications (all listed in notes/what_this_cannot_tell_you.md): one roll, no jitter, one wavefront
state per star, mock calibrations, corgidrp steps called one by one (not the full L1-to-L4 recipe).
"""
import sys, os, time, warnings
import numpy as np
warnings.filterwarnings('ignore')
FR = 1e-7                       # injected flux ratio
SEP_LOD, LOD_MAS = 7.0, 50.19
V_T, V_R = 5.0, 2.26


def build(which, outdir):
    """returns the optics object and simulated scene for: target, ref, flat (no dark hole), open (no mask)"""
    import proper, roman_preflight_proper as r
    from corgisim import scene, instrument
    d = r.lib_dir + '/examples/dm_solutions/'
    dm = 'hlc_nfov_band1_ni_3e-8_' if which != 'flat' else 'band1_flat_wfe_'
    kw = dict(cor_type='hlc_band1', use_errors=2, polaxis=10, output_dim=101, use_fpm=int(which != 'open'),
              use_lyot_stop=1, use_field_stop=int(which != 'open'), use_dm1=1, use_dm2=1,
              dm1_v=proper.prop_fits_read(d + dm + 'dm1_v.fits'), dm2_v=proper.prop_fits_read(d + dm + 'dm2_v.fits'))
    if which == 'ref':          # ASSUMPTION: 50 pm focus + 50 pm astigmatism between target and reference
        kw.update(zindex=np.array([4, 5]), zval_m=np.array([50e-12, 50e-12]))
    o = instrument.CorgiOptics('excam', '1F', optics_keywords=kw, if_quiet=True)
    star = {'Vmag': V_R if which == 'ref' else V_T, 'spectral_type': 'A0V' if which == 'ref' else 'G0V',
            'magtype': 'vegamag', 'ref_flag': which == 'ref'}
    comp = [{'Vmag': V_T - 2.5 * np.log10(FR), 'magtype': 'vegamag',
             'position_x': SEP_LOD * LOD_MAS, 'position_y': 0.}] if which == 'target' else None
    sc = scene.Scene(star, comp)
    sim = o.get_host_star_psf(sc)
    if comp:
        sim = o.inject_point_sources(sc, sim)
    return sim


def optics(which, outdir):
    import pickle
    t = time.time()
    sim = build(which, outdir)
    pickle.dump(sim, open(f'{outdir}/{which}.pkl', 'wb'))
    p = sim.point_source_image.data if sim.point_source_image is not None else 0
    np.savez_compressed(f'{outdir}/{which}.npz', star=sim.host_star_image.data, planet=p)
    print(which, 'done', round(time.time() - t), 's; star e-/s', sim.host_star_image.data.sum())


def frames(which, outdir, n=100, gain=5000.):
    """n L1 frames -> corgidrp: bias subtraction, DN to electrons, then its photon-counting estimator"""
    import pickle, copy
    from corgisim import instrument
    import corgidrp.data as D
    from corgidrp.l1_to_l2a import prescan_biassub
    exptime = {'target': 5., 'ref': .4, 'dark': 5., 'darkref': .4}[which]
    np.random.seed({'target': 1, 'ref': 2, 'dark': 3, 'darkref': 4}[which])
    src = 'target' if which.startswith('dark') else which
    sim = pickle.load(open(f'{outdir}/{src}.pkl', 'rb'))
    if which.startswith('dark'):
        sim.host_star_image.data[:] = 0; sim.point_source_image.data[:] = 0
    det = instrument.CorgiDetector({'em_gain': gain, 'cr_rate': 0, 'read_noise': 165., 'dark_rate': 3.5 / 3600,
                                    'cic_noise': 0.006, 'fast_gain_mode': True, 'gain_CIC_Q': 0}, photon_counting=True)
    acc = []
    t0 = time.time()
    for i in range(n):          # keep the 101x101 region only, to bound memory
        s = det.generate_detector_image(copy.copy(sim), exptime, full_frame=True, loc_x=512, loc_y=512)
        hd = s.image_on_detector
        im = D.Image(hd[1].data.astype(float), pri_hdr=hd[0].header, ext_hdr=hd[1].header)
        ds = prescan_biassub(D.Dataset([im]))
        im = ds.frames[0]
        im.ext_hdr['BUNIT'] = 'DN'
        acc.append((im.data[462:563, 462:563].copy(), im.pri_hdr.copy(), im.ext_hdr.copy()))
    print(which, 'frames simulated', round((time.time() - t0) / n, 2), 's each')
    # the K gain (e-/DN) and the photon-counting estimator are corgidrp's own
    cub = np.array([a[0] for a in acc]) * 8.7
    from corgidrp.photon_counting import corr_photon_count, photon_count
    thr = 5 * 165.
    pc = np.sum([photon_count(c, thr) for c in cub], 0)
    lam = corr_photon_count(pc, n, thr, gain, np.zeros_like(pc, dtype=int), niter=2)
    np.savez_compressed(f'{outdir}/pc_{which}.npz', mean_e=lam, exptime=exptime, n=n, counts=pc)
    print(which, 'mean e-/pix/frame', lam.mean(), 'max', lam.max())


if __name__ == '__main__':
    stage, outdir = sys.argv[1], os.path.abspath(sys.argv[2])
    os.makedirs(outdir, exist_ok=True)
    work = f'{outdir}/work'; os.makedirs(work, exist_ok=True); os.chdir(work)
    if stage == 'optics':
        import roman_preflight_proper as r
        r.copy_here()
        optics(sys.argv[3], outdir)
    else:
        frames(sys.argv[3], outdir, *(int(a) for a in sys.argv[4:]))
