# Numbers sheet

Checked on 2026-12-24. **Status:** V = verified on the linked source. S = secondary source only. O = our calculation or simulation.

## What changed since the brief

* Roman is no longer on its way: it **reached L2 on 8 December 2026**. First images: 7 December.
* The coronagraph has observed, and NASA announced on **22 December** that it **passed the requirement**. The story cannot ask whether it will.
* Science operations are expected by **1 January 2027**. The wide survey covers more than 5,000 square degrees, not 4,500.
* "Before any real data are public" is no longer possible: commissioning images have been on MAST since 8 December. See `predictions/`.

## The mission

| Number | Status | Source |
|---|---|---|
| Launch 30 August 2026, 7:26 a.m. EDT, Falcon Heavy | V | [NASA](https://www.nasa.gov/news-release/nasas-dark-universe-seeking-nancy-grace-roman-space-telescope-launches/) |
| First coronagraph observation 22 September | V | [NASA](https://science.nasa.gov/blogs/roman/2026/09/30/nasa-checks-roman-guidance-system-takes-first-coronagraph-observation) |
| First images 7 December, one of seven from the coronagraph (Beta Carinae, over 99.9999% of starlight blocked) | V | [NASA](https://www.nasa.gov/news-release/nasa-releases-first-images-from-nancy-grace-roman-space-telescope/) |
| L2 on 8 December, 9 a.m. EST, after a 6 second burn of 13 cm/s | V | [NASA](https://science.nasa.gov/blogs/roman/2026/12/11/nasas-roman-completes-orbital-insertion-burn-arrives-at-l2) |
| Starlight cut by more than 10 million times, 11 Ursae Minoris, observed 1 to 4 December; "about 100 times better" than Hubble's coronagraph | V | [NASA](https://science.nasa.gov/blogs/roman/2026/12/22/nasas-roman-coronagraph-achieves-key-goal) |
| Commissioning camera images public, "not science quality" | V | [Bailey, 8 December](https://asd.gsfc.nasa.gov/roman/comm_forum/forum_23/Bailey_Roman_Coronagraph_Data_Release_Briefing.pdf) |
| Field of view 0.281 square degrees, about 200 times Hubble's infrared camera. We did not find "more than 100 times" word for word | V | [NASA GSFC](https://roman.gsfc.nasa.gov/science/WFI_technical.html) |
| Wide survey 2,400 + 2,700 square degrees | V | [arXiv:2505.10574](https://arxiv.org/abs/2505.10574) |

## The coronagraph

| Number | Status | Source |
|---|---|---|
| **Requirement:** flux ratio 1e-7 or fainter at S/N of 5 or more, 6 to 9 lambda/D, star of V 5 or brighter, wavelength up to 600 nm, band of 10% or more | V | [arXiv:2202.05923](https://arxiv.org/abs/2202.05923) |
| The only formal performance requirement. Predicted limit 1e-8 or better | V | [arXiv:2309.08672](https://arxiv.org/abs/2309.08672) |
| 6 to 9 lambda/D is 0.30 to 0.45 arcsec at 575 nm | V | [arXiv:2608.17077](https://arxiv.org/abs/2608.17077) |
| Beats the requirement by at least 4 times (ground tests, limited by test time) | V | [Status slides, January 2025](https://roman.ipac.caltech.edu/docs/Roman_Coronagraph_Instrument_Status.pdf) |
| **Goal**, after processing: 1e-8 to 1e-9. Not promised | V | [Wang 2026](https://conference.ipac.caltech.edu/roman2026/files/JasonWang_Roman2026.pdf) and arXiv:2309.08672 |
| **Raw contrast** on the ground, 6 to 9 lambda/D: 0.98e-8 coherent plus 2.35e-8 incoherent | V | [Poberezhskiy 2024](https://workshop.ipac.caltech.edu/romancgi24/talks/Day1_Poberezhskiy.pdf), slide 20 |
| **Flux ratio noise** projected from ground tests: 4.85e-9 (1 sigma, 10 h) | V | same, slide 17 |
| Five times that: 2.4e-8 | O | our multiplication |
| 2,200 hours (about 90 days) in the first 18 months. First space coronagraph with active wavefront control | V | arXiv:2309.08672, status slides |
| No exclusive use period for the data | V | arXiv:2608.17077 |
| Two mirrors, about 1,600 pistons each in use (48 x 48 grids) | V | NASA 22 December, CGI documents |

## The ladder and what comes next

| Number | Status | Source |
|---|---|---|
| Best from the ground, near infrared, on Sirius: about 4e-7 to 5e-8 between 0.4 and 0.9 arcsec. Not typical stars, and the deepest value is scaled to 1 hour | V | SPHERE (Vigan 2015) and GPI curves in [DI-flux-ratio-plot](https://github.com/nasavbailey/DI-flux-ratio-plot) |
| Jupiter beside the Sun: 1.4e-9 (0.8 to 1.6e-9), 0.52 arcsec at 10 pc | O | albedo 0.5 (0.3 to 0.6), seen at half phase |
| Earth beside the Sun: 1.7e-10 (1.2 to 2.3e-10), 0.1 arcsec at 10 pc | O | albedo 0.3 (0.2 to 0.4), seen at half phase |
| HWO aim: about 1e-10 raw contrast. Its error budget builds on Roman's | V | [arXiv:2607.02773](https://arxiv.org/abs/2607.02773) |
| HWO launch: "at least the early 2040s". No NASA page with a date found | S | [Planetary Society](https://www.planetary.org/articles/meet-habitable-worlds-observatory) |

## Our simulations (never quote without the word "simulated")

| Number | Which |
|---|---|
| Mean starlight 3 to 9 lambda/D: 4.7e-4 bare, 1.4e-7 perfect masks, 3.3e-6 with 3 nm errors | sandbox |
| Dark hole 3.1e-6 to 4.4e-8. Floor with a perfect model: 2.2e-10 in one color, 2.9e-8 in a 10% band. Color is the main limit, because we have one mirror | sandbox |
| 5 sigma limit, 6 to 9 lambda/D, V = 5, 10 h: 1.2 to 2.2e-8 plain, 1.6 to 3.5e-8 with the small sample correction ([Mawet 2014](https://arxiv.org/abs/1407.2247)) | sandbox |
| From 10 to 100 h the noise falls 1.03 to 1.20 times if speckles repeat, 3.4 to 3.6 times if they keep changing. **Always quote both** | sandbox |
| Planets found in 10 h at 6 and 9 lambda/D: 1e-7 100% and 100%, 3e-8 99% and 100%, 1e-8 4% (2 to 9) and 54% (43 to 62), 3e-9 1% or less. In 100 h, 1e-8 at 6 lambda/D: 6% if speckles repeat, 100% if they change | sandbox, one false alarm in 1,000 per position (**not** 5 sigma) |
| Planets found at 1 false alarm in 1,000: calibrated filter 21% (19 to 25), network 14% (9 to 22). Area under the curve 0.952 and 0.956. New, stronger speckles: 0.785 and 0.795, false alarms up 10 times and 4.6 times | sandbox, 1e-8, 10 h |
| A 1e-7 planet recovered at 0.90e-7, S/N 9.5 (6.8 sigma after small sample correction), 500 s | corgisim |
| Known giants on the map: 35. Brightest estimates: Upsilon Andromedae d 5.8e-9, 14 Herculis b 4.5e-9, Epsilon Eridani b 2.9e-9 | albedo assumed |

## Zodiacal light, the one derived input

Local dust V = 23 and dust in the other system V = 22 per square arcsecond (ASSUMPTION) add up to V = 21.64. The planet's core covers 0.00236 square arcseconds, so the dust in it is V = 28.2, or 5.2e-10 of a V = 5 star. The dust is spread out, so it passes with the transmission of the masks (0.43), while the planet's core keeps only 0.0463 of its light. 5.2e-10 x 0.43 / 0.0463 = 4.9e-9.
