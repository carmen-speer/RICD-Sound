# Sound

*Sound* (v.): to drop a line and measure the true depth beneath an opaque surface. (adj.): structurally intact.

## What this repository is

Sound is a tracker of collapse risk in fish stocks, built on the theory Recursive Information-Container Dynamics (RICD). It is RICD's second tracker and its first in a non-human domain. The first, [Tell](https://github.com/carmen-speer/RICD-Tell), reads distress in U.S. higher education.

Sound puts the same mathematics to work on fish stocks and the fisheries coupled to them, using the [RAM Legacy Stock Assessment Database](https://www.ramlegacy.org/), a compilation of stock assessments for exploited marine populations worldwide.

**Status:** under construction. The initial RAM Legacy field check is complete. It establishes the available tables, fields and assessment versions for subsequent implementation. One candidate channel has thin coverage, and supplementary data sources are being investigated. No empirical tracker performance results are reported yet. Every test below will be registered, with its protocol committed, before any outcome is looked up.

## RICD in brief

Formally, RICD is a model of feedback divergence. It defines how far a system's official, operational and meta layers of information diverge, how the cost of maintaining that divergence accumulates as resource debt, and how an outside anchor moves the point of no return.

RICD is a system for measuring and studying system behaviors for any system which has a boundary, a self-model and a grid to which it is coupled: a fixed grammar of how such systems hold together or fail, meant to point the way to measuring systems in order to shine light on them, so that they can be described. The grammar is to be found in the Spine; some starter mechanisms, along with a user's manual of how to study them in your domain, in the Catalog.

Which mechanisms have been tested, along with findings, and which have been formalized but remain untested, are clearly marked as RICD's various hypotheses undergo testing.

The current frozen release, **RICD 18.3**, is available in this repository's [docs folder](docs/) in Word and LaTeX formats, and in [RICD-Tell's docs folder](https://github.com/carmen-speer/RICD-Tell/tree/main/docs). The general collapse-causal tracker (C-CT) uses the Spine alone; Catalog mechanisms are separate, narrowly selected instruments, not additional default tracker parameters. RICD is tested one domain at a time; Sound tests whether the same mathematics reads a system that has no human self-report at all.

## How Sound reads a fish stock

RICD reads every system through three layers of information. In a fishery, each has a natural candidate reading. Which reading carries each layer will be chosen under pre-registered tests, as it was for Tell, not assumed.

- **Official layer:** what the assessment and management record stated about the stock at the time: its assessed status and the catch limits set on that basis.
- **Operational layer:** what the stock was actually doing, read from the best later estimate once later assessments revised the earlier ones.
- **Meta layer:** how those with inside knowledge act on it. The leading candidate is hyperstability: catch rates that hold steady while the stock declines, because fleets concentrate on the fish that remain. In the collapse of northern cod, high commercial catch rates were read as a healthy stock while the stock was falling.

The gap between what an assessment said at the time and what later assessments showed is the divergence Sound is built to measure. A stock assessment is itself an estimate, read through an opaque surface; that is what the name means.

## Planned tests

1. **Field check (initial check complete):** which tables, time-series types and assessment versions exist, so that every later script is written against the real data. Supplementary source investigation is underway.
2. **Channel selection:** the official, operational and meta readings chosen under pre-registered tests before any blind sample is drawn.
3. **The assessment gap:** whether the size and growth of the gap between assessed and later-revised stock size predicts collapse better than stock level alone.
4. **Drift against shock:** whether slow decline ends in collapse more often than sudden shock, because a slow decline is normalized both inside the fishery and by those who could intervene, while remaining easier to reverse before the point of no return. Northern cod is the case study. Fisheries science already has a name for the normalization: the shifting baseline (Pauly 1995).
5. **Anchoring:** how outside support and intervention (rebuilding plans, closures, catch limits) move a stock's point of no return, compared with the heavy anchoring Tell measured in higher education.
6. **One theory, two domains:** a compare-and-contrast with Tell, testing whether one set of mathematics reads both a heavily anchored human sector and a non-human system.

A stock counts as collapsed when its fishery is closed or placed under a moratorium: a recorded management event, separate from the stock assessments the tracker reads. The tracker is therefore tested against outcomes it does not itself measure. The exact definition and its sources are registered with the first test, before any outcome is looked up.

## Data

RAM Legacy Stock Assessment Database. 2024. Version 4.66-assessment-only. Released 2024-11-06. Retrieved from DOI [10.5281/zenodo.14043031](https://doi.org/10.5281/zenodo.14043031). Earlier versions are archived on Zenodo and may serve as records of what each assessment stated at the time.

## Related projects

- [RICD-Tell](https://github.com/carmen-speer/RICD-Tell): Tell, the higher-education tracker, and the RICD manuscript.
- A tracker for nonprofit organizations (not yet built).
