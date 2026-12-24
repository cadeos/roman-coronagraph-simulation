"""All parameters of the PEDAGOGICAL sandbox (Plan B). This is NOT Roman's CGI design.

Each entry says where the number comes from. ASSUMPTION = chosen by us, with a range.
"""
import numpy as np

# --- taken from public CGI documents -------------------------------------------------
LAM0 = 575e-9            # m, Band 1 centre (Roman CGI Reference Info, Jan 2025)
BW = 0.10                # fractional bandwidth of Band 1 (same source)
DIAM = 2.363             # m (roman-corgi/cgi_noise, CON_IMG_NFB1_HLC.yml)
PIX_MAS = 21.8           # EXCAM plate scale, mas/pixel (corgidrp default)
LOD_MAS = LAM0 / DIAM * 206264806.2
PIX = PIX_MAS / LOD_MAS  # lambda0/D per pixel (about 0.43)
R_FPM = 2.8              # lambda/D, occulter radius (CGI HLC value; our mask is a plain hard disc)
RATE_1E7_V5 = 0.22       # planet photons/s per resolution element, 1e-7 around V=5 (Zellem+2022, arXiv:2202.05923)
RESEL_PIX = 5.3          # pixels per resolution element (same)
DARK = 3.5 / 3600.       # e-/pix/s, begin of mission (cgi_noise DET_CBE_250530.csv)
CIC = 0.006              # e-/pix/frame, begin of mission (same)
READ_NOISE, EM_GAIN, PC_NSIGMA = 165., 7800., 5.   # (same)
INCOH_TVAC = 2.35e-8     # incoherent raw contrast 6-9 l/D, HLC, TVAC 2024 (Poberezhskiy 2024, slide 20)
COH_TVAC = 0.98e-8       # coherent raw contrast, same slide
V_TARGET, V_REF = 5.0, 2.26  # TTR5 star; reference star V in cgi_noise scenario

# --- ASSUMPTIONS (ours) ----------------------------------------------------------------
QE_EFF = 0.70            # ASSUMPTION, range 0.5-0.85: QE x counting efficiencies other than those modelled
T_FRAME = 2.0            # s, as in the TTR5 worked example of Zellem+2022 (photon counting needs < ~0.1 e-/pix/frame)
T_FRAME_REF = 0.2        # s, ASSUMPTION: idealised, same electrons per frame on the 12.5x brighter reference
ZODI_EQ = 4.9e-9         # ASSUMPTION: local (23) + exo (22 mag/arcsec2) zodi as a flat background,
                         # flux-ratio equivalent for V=5; see notes/numbers_sheet.md. Range 0-1.5e-8
OBSC, STRUT = 0.30, 0.02 # ASSUMPTION: secondary obscuration and strut width in units of D
LYOT_IN, LYOT_OUT, LYOT_STRUT = 0.42, 0.88, 0.05   # ASSUMPTION; a grey apodiser is computed in apodizer.py
NPUP = 192
FOV = 11.0               # lambda0/D half-field
NACT = 34                # one DM, 34x34 (CGI: two DMs, 48x48 each)
WFE_NM = 3.0             # nm rms, ASSUMPTION, range 1-10: surface-like phase error left after flattening
AMP_RMS = 0.004          # ASSUMPTION, range 0.002-0.01: amplitude (reflectivity) error rms
PSD_SLOPE = 2.5          # ASSUMPTION, range 2-3
DH_IN, DH_OUT, DH_X = 2.8, 9.7, 1.0  # one-sided dark hole: a single DM can only clear half the field
DM_GAIN_ERR = 0.08       # ASSUMPTION, range 0.02-0.15: actuator gain error (model mismatch)
DM_SHIFT = 0.10          # ASSUMPTION, range 0-0.2 actuator pitch: DM to pupil misregistration
WAVES = np.array([-1, 0, 1]) * BW / 3 + 1  # relative wavelengths at band thirds
SIGMA_PM = 100.          # pm rms wavefront drift. TUNED, range 30-300, so that the 10 h noise at 6-9 l/D (2.4-4.4e-9)
                         # is of the order of the official TVAC-based 4.85e-9. That agreement is by construction.
CONTRASTS = [1e-7, 3e-8, 1e-8, 3e-9, 1e-9]
SEPS = [3., 6., 9.]
HOURS = [1., 3., 10., 30., 100.]
FPR = 1e-3               # per tested position
N_HOLES, N_NULL, N_INJ = 16, 40000, 400
