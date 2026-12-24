# What this simulation cannot tell you

A simulation returns the consequences of its own assumptions. It is a prediction. The evidence that Roman works is the light collected in space, such as the 11 Ursae Minoris result of December 2026.

## Two different simulations, never to be mixed

**A. The official simulator (corgisim).** Uses the public optical prescription of the instrument: the real mask type (hybrid Lyot), two deformable mirrors, measured surface errors. We used one of the mirror settings shipped with it (labelled 3e-8). We did not dig that dark hole ourselves. Used for figure 2 and for one end-to-end case.

**B. The sandbox.** Our teaching model. It is **not** Roman's design:

| | Roman's instrument | Sandbox |
|---|---|---|
| Mask | hybrid Lyot, metal and dielectric | hard black disc plus a computed grey apodiser |
| Deformable mirrors | two, 48 x 48 actuators each | one, 34 x 34 |
| Dark hole | full ring, 3 to 9 lambda/D | half ring, because one mirror cannot do more |
| Color | 10% band, two mirrors fight the color error | 10% band sampled at three wavelengths |
| Pupil | real obscuration and struts | six plain struts, 30% obscuration |

The two agree that the raw contrast is a few times 1e-8. That is partly a coincidence: the sandbox is limited by having a single mirror in a 10% color band, which is not what limits Roman.

## Not modelled, or only assumed

* **Hardware performance.** Mirror drift, dead actuators, mask defects, contamination, radiation damage building up over the years.
* **Real speckle stability.** Our drift is 40 smooth random shapes, 100 pm rms, correlated between visits. We tuned it so the 10 h noise is of the order of the official budget. At 6 to 9 lambda/D, 30 pm makes the limits 1.6 to 2.3 times better and 300 pm makes them 5 to 5.7 times worse (`results/curve.json`). This single number decides most of what the sandbox says beyond a few hours.
* **Thermal drifts and pointing.** No thermal model, no jitter, no effect of rolling the telescope or slewing between stars.
* **The detector.** Cosmic rays, traps, flat field errors and gain drifts are absent. The public detector simulator also adds, by default, spurious charge in the gain register: we measured about 0.05 false counts per pixel per frame against the 0.006 per frame we use. With it, photon noise at short exposures would be up to about 30% higher.
* **Calibration errors.** The flux scale is exact in both simulations.
* **The sky.** Background stars, dust disks with structure, and planets that move are absent. Dust is a flat glow.
* **Independent astrophysics.** Planet brightness is an input. The planet map assumes Jupiter's size and albedo 0.5.

## Limits of the statistics

* The detection table uses a false alarm rate of 1 in 1,000 **per tested position**. The requirement uses 5 sigma, about 3 in 10 million for Gaussian noise. The table is therefore easier than Roman's test and the two must not be compared cell by cell.
* The threshold comes from 40,000 planet-free simulations. A real observer does not have those. The tails are heavier than Gaussian: the 1 in 1,000 threshold sits at 5.2 to 5.9 sigma at 3 lambda/D, near 3.9 at 6 and near 3.6 at 9. Gaussian noise would give 3.1.
* Only 16 different dark holes stand behind the grid. The intervals cover counting error, not the spread between optical systems.
* **The 3 lambda/D column at 1e-7 is fragile.** We rebuilt everything with a mask that differed by one part in 100,000. Of 75 cells, 71 moved by 5 points or less. But the 1 hour cell went from 4% to 36% and the 3 hour cell from 31% to 84%, because one bright dark hole sets the threshold there. Also, 1e-8 at 9 lambda/D and 10 hours went from 56% to 45%. Do not quote these cells as precise numbers. The shape of the map did not change.
* One of the 16 holes is about twice as bright as the others and contributes to those tails. It was kept.

## Limits of the neural network test

* Trained and tested on the same simulator. **Nothing here says it would work on real data.**
* Trained on 10 dark holes, tested on 6 it had never seen, at one contrast (1e-8) and one exposure (10 h).
* At home it finds 14% of planets at 1 false alarm in 1,000, against 2% for the matched filter. With new speckle statistics both areas under the curve fall to about 0.79, and the network's false alarms at the frozen threshold rise 4.6 times, against 1.5 times for the matched filter. The filter still finds fewer planets. The network is ahead on detections and behind on keeping its promise about false alarms.
* The second build with a slightly different mask gives the same picture: 16% against 3% found, and false alarms up 5.0 times against 2.1 times.

## Limits of the end-to-end official case

The first corgisim tutorial (`tutorial1_corgisim.ipynb`) also ran from start to end, as a script. The other notebooks and the Data Challenge did not.

One planet at the requirement level (1e-7), 6.9 lambda/D, 500 s on the target. Steps used from corgidrp: bias subtraction and the photon counting estimator. Subtraction and statistics are ours. We did **not** run the full corgidrp L1 to L4 recipes, which need calibration files that are not bundled. The two stars differ only by 50 pm of focus and 50 pm of astigmatism (assumption), with no drift inside a visit, so the result is optimistic. One realisation, so the 6.8 sigma has its own scatter.
