"""Builds the pre-registration JSON from results/, so that every simulated number is traceable."""
import json
R = lambda n: json.load(open(f'results/{n}.json'))
g, c, s = R('grid'), next(q for q in R('curve')['curves'] if q['sigma_pm'] == 100.), R('steps')
i = [k for k, x in enumerate(c['sep']) if 6 <= x <= 9]
n = {(q['hours'], q['sep']): q['noise_1sigma'] for q in g['nulls']}
sim = dict(
    five_sigma_gauss_6_9_10h=[5 * min(c['klip'][k] for k in i), 5 * max(c['klip'][k] for k in i)],
    five_sigma_small_sample_6_9_10h=[min(c['klip'][k] * c['mawet_factor'][k] for k in i), max(c['klip'][k] * c['mawet_factor'][k] for k in i)],
    noise_gain_10h_to_100h={str(q): n[10., q] / n[100., q] for q in (3., 6., 9.)},
    noise_ratio_3_over_6_and_9_at_10h=[n[10., 3.] / n[10., 6.], n[10., 3.] / n[10., 9.]],
    detection_probability={f"{q['contrast']:g} at {q['sep']:g} l/D, {q['hours']:g} h": [q['p'], q['lo'], q['hi']] for q in g['cells'] if q['sep'] > 3},
    dark_hole_mean_contrast_coherent=s['hole']['after'], dark_hole_6_9_coherent=s['hole_6_9'])
P = [
 dict(id='P1', confidence=.80, statement='First published total raw contrast (coherent plus incoherent) of the narrow-field Band 1 dark hole, averaged over 6 to 9 lambda/D on a star of V <= 3, lies between 1e-8 and 1e-7. Central value 3e-8.', false_if='value outside 1e-8 to 1e-7'),
 dict(id='P2', confidence=.75, statement='First published 5-sigma point-source flux-ratio limit after subtraction, 6 to 9 lambda/D, Band 1, star of V about 5, at least 10 h on target, lies between 1e-8 and 6e-8.', false_if='value outside 1e-8 to 6e-8 at every separation in the annulus'),
 dict(id='P3', confidence=.70, statement='At 6 lambda/D the 5-sigma limit improves by less than a factor 2 when the exposure on the same star grows from about 10 h to about 100 h (pure photon noise would give 3.2).', false_if='published improvement of a factor 2 or more for a tenfold exposure'),
 dict(id='P4', confidence=.85, statement='The published 5-sigma limit at 3 to 3.5 lambda/D is at least 2 times worse than the median limit at 6 to 9 lambda/D in the same data set.', false_if='ratio below 2'),
 dict(id='P5', confidence=.75, statement='In the 6 to 9 lambda/D annulus, reference and roll subtraction turn total raw contrast into 1-sigma flux-ratio noise with a gain between 5 and 30.', false_if='gain outside 5 to 30'),
 dict(id='P6', confidence=.85, statement='No peer-reviewed or arXiv detection at 5 sigma or more of a point source with measured Band 1 flux ratio of 3e-9 or fainter, from data taken before 2027-07-01.', false_if='one such detection is published'),
]
json.dump(dict(date='2026-12-24', resolves_by='2028-06-30', predictions=P, simulation_values=sim,
    requirement_met='a published measurement or limit with S/N >= 5 at flux ratio <= 1e-7, 6 to 9 lambda/D from a star of V_AB <= 5, centre wavelength <= 600 nm, bandwidth >= 10%, with the noise estimator stated',
    already_known=['NASA, 2026-12-22: starlight suppressed by more than 1e7 on 11 Ursae Minoris, threshold requirement announced as achieved',
                   'NASA, 2026-12-07: Beta Carinae dark-hole video', 'Commissioning data (EXCAM images) public on MAST since 2026-12-08'],
    not_looked_at='No flight data file has been downloaded or opened for this work.',
    confidence_note='Confidences are judgement, not simulation output.'), open('predictions/predictions_2026-12-24.json', 'w'), indent=1)
print(json.dumps(sim, indent=1)[:1500])
