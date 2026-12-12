# Sound

*Sound* (v.): to drop a line and measure the true depth beneath an opaque surface. (adj.): structurally intact.

## What this repository is

Sound is a tracker of collapse risk in fish stocks, built on the theory Recursive Information-Container Dynamics (RICD). It is RICD's second tracker and its first in a non-human domain. The first, [Tell](https://github.com/carmen-speer/RICD-Tell), reads distress in U.S. higher education.

Sound puts the same mathematics to work on fish stocks and the fisheries coupled to them, using the [RAM Legacy Stock Assessment Database](https://www.ramlegacy.org/), a compilation of stock assessments for exploited marine populations worldwide.

**Status:** in construction. The RAM Legacy field check is complete and has mapped the tables, fields and assessment versions every later script is written against. The stock crosswalk, which matches each assessed stock to its management unit across sources, is reviewed and frozen ([`reports/stock_crosswalk_frozen.csv`](reports/stock_crosswalk_frozen.csv)), with every decision recorded in its review ledger. The channel-selection protocol ([`protocols/`](protocols/)) is in its eighth draft and specifies a full three-layer design. Every test will be registered, with its protocol committed, before any outcome is looked up.

## How Sound relates to RICD

Recursive Information-Container Dynamics (RICD) is a theory. It explains how any system holds together and how it falls apart.

A collapse-causal tracker (C-CT) is a measuring tool built from that theory. The C-CT measures second-order effects on a system's health: divergence, resource debt and the slide toward break-even. It measures the forces that make a system collapse by comparing three readings: what a system says about itself, what it actually does, and what its messengers report. When those readings drift apart, the system is closing. A closed system has stopped correcting itself from feedback. It then runs up resource debt and slides toward its point of no return.

Sound is a C-CT for fish stocks, built from the same foundational mathematics in RICD's Spine as Tell, the C-CT for colleges. They are the same tool used in two different domains, with a third, Trust, to follow. If the tool passes in all three, the next step is to build the C-CAT, which measures first-order effects on system health, and test the C-CAT in three disparate domains as well.

These three runs are one test of the C-CT, with its parameters estimated in each domain. RICD suggests eight to twelve mechanism parameters, not counting noise terms set by the quality of each data series, with twelve as the guide's upper limit. This is a guide, not a rule: some systems, such as those that are hard to measure, will need more. Tell's C-CT uses nine. Anything a domain needs beyond the C-CT's second-order effects is measured with a separate instrument. Any extra instrument a domain needs, such as Tell's anchor sensor or its law-school and nursing slides, is built separately from the C-CT, out of other parts of RICD. Each such instrument is a test of RICD in its own right, under its own protocol: the anchor sensor passed its pre-registered tests, and the law-school and nursing slides are labelled exploratory because their outcomes were already public; both will be run again as pre-registered tests alongside the blind retest. These instruments stand outside the test of the C-CT, and their parameters are separate from the C-CT's.

<details open>
<summary>The C-CT's twelve core parameters</summary>

| Parameter | What it measures | Sound |
|---|---|---|
| κ, official tracking rate | How fast the official layer follows the operational layer | Registered before Sound's first test |
| γ_F, feedback correction gain | How strongly the state moves to reduce divergence | Registered before Sound's first test |
| ξ, state volatility | How fast the operational state moves | Registered before Sound's first test |
| π_f, boundary permeability | How much feedback passes through to correct divergence | Registered before Sound's first test |
| κ_m, meta tracking rate | How fast the meta layer follows the operational layer | Registered before Sound's first test |
| λ, stress decay | How quickly stress from unabsorbed divergence fades | Registered before Sound's first test |
| κ_D, cost of divergence | How much a divergent account draws on resources | Registered before Sound's first test |
| Jump scale of the slide | Sudden losses against steady drift | Registered before Sound's first test |
| β_S, stress closure | How much stress closes the room to adapt | Registered before Sound's first test |
| β_R, debt closure | How much resource debt closes it | Registered before Sound's first test |
| β_H, coverage closure | How much the slide past break-even closes it | Registered before Sound's first test |
| κ₄, collapse sharpness | How sharply closing room turns into collapse | Registered before Sound's first test |

Each tracker estimates the parameters its data can identify; noise terms set by the quality of each data series are not counted. The full definitions are in the [RICD repository](https://github.com/carmen-speer/Recursive-Information-Container-Dynamics#the-c-cts-core-parameters).

</details>

In a fishery, a seasonal or area closure is an anchor: it holds the stock upright for a time. A closure or moratorium of the whole fishery is the collapse.

## RICD in brief

Formally, RICD is a model of feedback divergence. It defines how far a system's official, operational and meta layers of information diverge, how the cost of maintaining that divergence accumulates as resource debt, and how an outside anchor moves the point of no return.

RICD is a system for measuring and studying system behaviors for any system which has a boundary, a self-model and a grid to which it is coupled: a fixed grammar of how such systems hold together or fail, meant to point the way to measuring systems in order to shine light on them, so that they can be described. The grammar is to be found in the Spine; some starter mechanisms, along with a user's manual of how to study them in your domain, in the Catalog.

Which mechanisms have been tested, along with findings, and which have been formalized but remain untested, are clearly marked as RICD's various hypotheses undergo testing.

RICD has its own repository, [Recursive Information-Container Dynamics (RICD)](https://github.com/carmen-speer/Recursive-Information-Container-Dynamics), which holds the current release, **RICD 18.3**, in Word and LaTeX, with the guides to building a tracker in a new domain. The general collapse-causal tracker (C-CT) uses the Spine alone; Catalog mechanisms are separate instruments, each selected narrowly for its question. RICD is tested one domain at a time, and Sound carries it from a heavily anchored human sector to natural populations and the fisheries coupled to them.

## How Sound reads a fish stock

RICD reads every system through three layers of information. Sound reads two quantities through all three, each a full triangle, with the readings for each layer chosen under pre-registered tests, as they were for Tell.

- **Abundance.** Official: the stock's assessed status at the time. Operational: the best later estimate of the same stock and year, once later assessments revised the earlier ones. Meta: two independently collected messengers, the fishery-independent survey index (field observation by survey scientists) and commercial catch per unit effort (the fleet's revealed reading of the stock). A split between the two is where hyperstability shows: catch rates that hold steady while the stock declines, because fleets concentrate on the fish that remain. In the collapse of northern cod, high commercial catch rates were read as a healthy stock while the stock was falling.
- **Removals.** Official: the catch limit set. Operational: the catch actually taken. Meta: three messengers, each registered by allegiance before any outcome is seen: the scientific advice body, whose advice states the stock's limits; the industry advisory bodies, whose recommendations speak for the operation; and the management council itself, a swing vote metamessenger that sides with one or the other from decision to decision.

Messenger alignment is itself a signal. Where a system is divergent, its messengers act as a firewall between the layers; where it is aligned, as a membrane. Reading how the messengers split, and with whom, shows where a system's entropy went.

The two triangles combine by one rule from the RICD Spine (protocol draft 8, §9). For each stock and year, the official–operational divergence is the larger of the two triangles' readings; each meta divergence is the larger across the triangles that have meta readings; and the total divergence is the sum of the three. Each triangle's own readings are reported as well, so a result always shows which triangle carried it.

The gap between what an assessment said at the time and what later assessments showed is the divergence Sound is built to measure. A historical year enters that reading once later assessments have had at least five years to revise it, so every gap Sound reads has had time to show. A stock assessment is itself an estimate, read through an opaque surface; that is what the name means.

## Planned tests

1. **Field check (complete):** which tables, time-series types and assessment versions exist, so that every later script is written against the real data. The stock crosswalk built on it is frozen.
2. **Channel selection (protocol in draft):** the official, operational and meta readings for both quantities, each messenger tested alone and in the meta aggregate, chosen under pre-registered tests before any blind sample is drawn.
3. **The assessment gap:** whether the size and growth of the gap between assessed and later-revised stock size predicts collapse better than stock level alone.
4. **Drift against shock:** whether slow decline ends in collapse more often than sudden shock, because a slow decline is normalized both inside the fishery and by those who could intervene, while remaining easier to reverse before the point of no return. Northern cod is the case study. Fisheries science already has a name for the normalization: the shifting baseline (Pauly 1995).
5. **Anchoring:** how outside support and intervention (rebuilding plans, catch limits, and temporary or partial closures, such as seasonal and area closures) move a stock's point of no return, compared with the heavy anchoring Tell measured in higher education.
6. **One theory, two domains:** a compare-and-contrast with Tell, testing whether one set of mathematics reads both a heavily anchored human sector and a non-human system.

A stock counts as collapsed when its fishery is closed or placed under a moratorium: a recorded management event, separate from the stock assessments the tracker reads, so the tracker is judged by an outcome recorded independently of its own inputs. Closures play two distinct roles. A temporary or partial closure, such as a seasonal or area closure, is an anchor: a limit on extraction that holds the stock while it can still rebuild. A closure or moratorium of the whole fishery is the collapse outcome. The exact definition and its sources are registered with the first test, before any outcome is looked up.

## Data

RAM Legacy Stock Assessment Database. 2024. Version 4.66-assessment-only. Released 2024-11-06. Retrieved from DOI [10.5281/zenodo.14043031](https://doi.org/10.5281/zenodo.14043031). Earlier versions are archived on Zenodo and may serve as records of what each assessment stated at the time.

## Related projects

- [Recursive Information-Container Dynamics (RICD)](https://github.com/carmen-speer/Recursive-Information-Container-Dynamics): the theory, its manuscript and the guides to using it.
- [RICD-Tell](https://github.com/carmen-speer/RICD-Tell): Tell, the higher-education tracker and the first of the three C-CT domain tests.
- RICD-Trust: nonprofit organizations, the third domain test; not yet built.
- RICD-World3: the World3 model read as RICD containers, with additions drawn from the trackers' findings; not yet built.

Sound is the second of three tests of RICD's general tracker in unlike domains; the agent tracker follows once all three pass. The full plan is in the [RICD repository's future projects](https://github.com/carmen-speer/Recursive-Information-Container-Dynamics/blob/main/future_projects/README.md).
