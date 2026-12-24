"""Step 9: reflected-light flux ratios of known planets. Every value is MODEL-DEPENDENT (albedo, radius, phase)."""
import csv, json
import numpy as np
SRC = 'data/exoplanet_archive_pscomppars_V7_2026-12-24.csv'
RJ_AU = 71492e3 / 1.495978707e11
RE_AU = 6371e3 / 1.495978707e11
QUAD = 1 / np.pi                          # Lambert phase function at quadrature


def flux_ratio(r_au, a_au, ag):
    return ag * QUAD * (r_au / a_au) ** 2


# in the CPP list of planets targeted in reflected light for the first six months (arXiv:2608.17077, Table 2 and Sec. 3)
TARGETS = {'eps Eri b', 'ups And d', '14 Her b'}


def table():
    rows = []
    for r in csv.DictReader(open(SRC)):
        try:
            a, d, m, v = float(r['pl_orbsmax']), float(r['sy_dist']), float(r['pl_bmassj'] or 0), float(r['sy_vmag'])
        except ValueError:
            continue
        s = a / d
        if m < .25 or not .12 < s < 1.4 or r['discoverymethod'] == 'Imaging':
            continue
        # giant planets: 1 Jupiter radius; geometric albedo 0.5, band 0.2 to 0.6
        c = [flux_ratio(RJ_AU, a, g) for g in (.2, .5, .6)]
        rows.append(dict(name=r['pl_name'], sep=s, a=a, dist=d, vmag=v, lo=c[0], mid=c[1], hi=c[2], target=r['pl_name'] in TARGETS,
                         multiple=int(r['sy_snum']) > 1))
    return rows


if __name__ == '__main__':
    rows = table()
    ref = dict(earth_10pc=dict(sep=.1, mid=flux_ratio(RE_AU, 1., .3), lo=flux_ratio(RE_AU, 1., .2), hi=flux_ratio(RE_AU, 1., .4)),
               jupiter_10pc=dict(sep=.52, mid=flux_ratio(RJ_AU, 5.2, .52), lo=flux_ratio(RJ_AU, 5.2, .3), hi=flux_ratio(RJ_AU, 5.2, .6)))
    json.dump(dict(assumptions='1 R_Jup, geometric albedo 0.5 (0.2-0.6), Lambert sphere at quadrature, separation = semi-major axis / distance',
                   planets=rows, reference=ref), open('results/planets.json', 'w'), indent=1)
    print(len(rows), ref); [print(r['name'], '%.2f %.1e V%.1f' % (r['sep'], r['mid'], r['vmag'])) for r in sorted(rows, key=lambda r: -r['mid'])[:8] + [r for r in rows if r['target']]]
