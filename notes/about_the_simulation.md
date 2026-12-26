# About the simulation

One page to check the simulated part of *The Telescope That Carries Its Own Eclipse*. Every number is in `notes/numbers_sheet.md`, every limit in `notes/what_this_cannot_tell_you.md`.

## What it is for

To explain how a coronagraph hides a star, and to find out **which assumption decides the answer**. It is not there to show that Roman works. NASA's observations do that.

## What it is

Figure numbers here are those of this repository. In the story, figure 2 comes first, figure 3 second, figure 1 fourth, figure 4 fifth and figure 5 sixth. The third image of the story is NASA's. Figure 6 is not used.

* **Figure 2** uses corgisim, the public simulator made for Roman's coronagraph, with mirror settings supplied with it. No camera noise.
* **Figures 3, 4 and 5** use a small model written for this story. It has one flexible mirror where Roman has two, a different mask, and clears half of the field. It is a teaching model and **not Roman's design**.
* **Figures 1 and 6** are not simulations. They use published values and a simple reflected light formula with an assumed albedo.

## What the story may say, and what it may not

| May say | May not say |
|---|---|
| "In my simplified model, digging cuts the starlight about 70 times" | "Roman cuts the starlight 70 times" |
| "Whether 100 hours beat 10 depends on whether the speckles repeat. My model cannot tell which is true" | "Waiting longer does not help", or "Waiting longer helps" |
| "In a fair comparison my small neural network did not beat the classical filter" | "AI finds more planets", or "AI does not work for this" |
| "NASA announced that the instrument passed its requirement" | "My simulation confirms NASA's result" |
| "The model gives values close to the ground tests, partly because I tuned it" | "The model is validated" |

## Assumptions that carry the weight

1. **Mirror drift of 100 picometers.** Tuned so that the 10 hour noise is of the order of the official budget. Tested from 30 to 300: the limits move from about half to about five times.
2. **Speckles repeat or change.** Switched in figure 4. It moves one cell (1e-8, 6 lambda/D, 100 hours) from 6% to 100%.
3. **The planet's position and shape are known.** A real search has to look everywhere.
4. **One false alarm in 1,000 per position.** Easier than Roman's 5 sigma test.
5. **While digging, the model picks the best of five corrections by looking at the true starlight.** A real telescope only has a noisy measurement of it.

## Mistakes we found in our own work

Kept here because a reader should know.

* **The exposure result was circular.** We reported that ten times more time improves the limit by 9% to 19%. The model was built so that speckles repeat. With changing speckles the gain is about 3.5 times.
* **The neural network's win came from a weak opponent.** It found 14% of planets against 2% for the classical filter. The filter had not been told that noise grows close to the star, which is standard practice. With that fixed it finds 21% (19 to 25), and the network 14% (9 to 22).
* **"Unfamiliar speckles" were also three times stronger.** A network retrained on them did no better, so most of the drop comes from a harder test, not from unfamiliarity.
* **Some intervals were too narrow.** They counted planets and ignored that dark holes differ. Figure 4 now includes that spread.

## How to check

`make` rebuilds every number and figure of our model from fixed seeds. Predictions about real results were registered with a git tag, before we found the first mistake. They were left unchanged, with an addendum that says which ones lost their support.
