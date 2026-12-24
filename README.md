# Sound

*Sound* (v.): to drop a line and measure the true depth beneath an opaque surface. (adj.): structurally intact.

## What this repository is

Sound is a tracker of collapse risk in fish stocks, built on the theory Recursive Information-Container Dynamics (RICD). It is RICD's second tracker and its first in a non-human domain. The first, [Tell](https://github.com/carmen-speer/RICD-Tell), reads distress in U.S. higher education.

Sound puts the same mathematics to work on fish stocks and the fisheries coupled to them. Its main source is the [RAM Legacy Stock Assessment Database](https://www.ramlegacy.org/), a compilation of stock assessments for exploited marine populations worldwide. For U.S. stocks it also reads NOAA Fisheries' Stock SMART, which keeps every assessment as its own dated record, and for the North Pacific the records of the regional fishery management council, whose advisory panel, council and science committee each make recommendations on the catch specifications.

**Status (December 24, 2026):** design complete, with every ruling consolidated in the tenth draft of the registration protocol ([`protocols/`](protocols/)). Sound is paused while RICD-Well is built, and resumes once the third domain tracker is built. Done so far:

- **Field checks:** the tables, fields and assessment versions of RAM Legacy, its 22 archived releases, NOAA Stock SMART's dated assessments, and the North Pacific council's records are mapped, so every later script is written against the real data.
- **Stock crosswalk:** each assessed stock is matched to its management unit across sources, reviewed and frozen ([`reports/stock_crosswalk_frozen.csv`](reports/stock_crosswalk_frozen.csv)), with every decision recorded in its review ledger.
- **Eligibility:** which stocks each channel can read, decided on metadata alone. The removals cohort holds 169 stocks with ten or more years of catch limit against catch.
- **Thresholds:** the line at which a gap counts as divergence is set region by region from measured reporting noise, before any outcome is seen.
- **Registration protocol:** the tenth draft sets out the outcome, the divergence test, threat-associated bending and the comparative permeability hypothesis, each fixed before any outcome is opened.
- **Computation specification:** the general C-CT computation (version 0.3), written to serve Sound and Well alike, including the attribution of accrued debt to the official, management and operational layers.
- **Identifiability simulation:** specified and coded. Its first test identified the sampling setup the production fit needs (yearly stock states sampled in sequence); efficient convergence on steadily declining stocks is the first task when Sound resumes.

**What runs next.** RICD-Well is built next, because it carries the collapse-prediction test on records that keep each measurement as taken. Sound resumes after the third domain tracker (RICD-Trust or another domain), starting with the identifiability simulation, then the divergence tests on the records that support them: continued extraction while a stock is depleted, and the gap between scientific advice and adopted catch limits, across the cohort; and, for U.S. stocks through Stock SMART's dated assessments, revisions of first-published estimates, movement of reference points and threat-associated bending. The collapse-prediction test needs each stock's biomass as published in each year. The fisheries record keeps those estimates in national report series, outside any dated database, so the prediction test moves to RICD-Well, a groundwater tracker whose records keep each measurement as taken. [The measurability report](reports/sound_prediction_test_measurability.md) sets out the record, the kind of data limitation (reported, but not through the channel used) and the research program that would make the prediction test measurable in fisheries.

## How Sound relates to RICD

Recursive Information-Container Dynamics (RICD) is a theory. It explains how any system holds together and how it falls apart.

A collapse-causal tracker (C-CT) is a measuring tool built from that theory. The C-CT measures second-order effects on a system's health: divergence, resource debt and the slide toward break-even. It measures the forces that make a system collapse by comparing three readings: what a system says about itself, what it actually does, and what its messengers report. When those readings drift apart, the system is closing. A closed system has stopped correcting itself from feedback. It then runs up resource debt and slides toward its point of no return.

Sound is a C-CT for fish stocks, built from the same foundational mathematics in RICD's Spine as Tell, the C-CT for colleges. They are the same tool used in two different domains, with a third, Trust, to follow. If the tool passes in all three, the next step is to build the C-CAT, which measures first-order effects on system health, and test the C-CAT in three disparate domains as well.

These three runs are one test of the C-CT, with its parameters estimated in each domain. RICD suggests eight to twelve mechanism parameters, noise terms not counted; twelve is the guide's upper limit, and some hard-to-measure systems will need more. Tell's C-CT uses nine. Anything a domain needs beyond the C-CT's second-order effects is measured with a separate instrument, built from other parts of RICD and tested under its own protocol, with parameters of its own; Tell's are described in [its repository](https://github.com/carmen-speer/RICD-Tell).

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
| Jump scale of the slide | Sudden losses against steady drift | Left out of Sound's estimation (ruled December 17, 2026) |
| β_S, stress closure | How much stress closes the room to adapt | Registered before Sound's first test |
| β_R, debt closure | How much resource debt closes it | Registered before Sound's first test |
| β_H, coverage closure | How much the slide past break-even closes it | Registered before Sound's first test |
| κ₄, collapse sharpness | How sharply closing room turns into collapse | Registered before Sound's first test |

Each tracker estimates the parameters its data can identify; noise terms set by the quality of each data series are not counted. The full definitions are in the [RICD repository](https://github.com/carmen-speer/Recursive-Information-Container-Dynamics#the-c-cts-core-parameters).

</details>

In a fishery, a seasonal or area closure is an anchor: it holds the stock upright for a time. Collapse itself is read from the stock's own biomass, and a closure or moratorium of the whole fishery is the official record of it, which can arrive late or not at all: that gap is what Sound's divergence test measures.

## RICD in brief

Formally, RICD is a model of feedback divergence. It defines how far a system's official, operational and meta layers of information diverge, how the cost of maintaining that divergence accumulates as resource debt, and how an outside anchor moves the point of no return.

RICD is a system for measuring and studying system behaviors for any system which has a boundary, a self-model and a grid to which it is coupled: a fixed grammar of how such systems hold together or fail, meant to point the way to measuring systems in order to shine light on them, so that they can be described. The grammar is to be found in the Spine; some starter mechanisms, along with a user's manual of how to study them in your domain, in the Catalog.

Which mechanisms have been tested, along with findings, and which have been formalized but remain untested, are clearly marked as RICD's various hypotheses undergo testing.

RICD has its own repository, [Recursive Information-Container Dynamics (RICD)](https://github.com/carmen-speer/Recursive-Information-Container-Dynamics), which holds the current release, **RICD 18.3**, in Word and LaTeX, with the guides to building a tracker in a new domain. The general collapse-causal tracker (C-CT) uses the Spine alone; Catalog mechanisms are separate instruments, each selected narrowly for its question. RICD is tested one domain at a time, and Sound carries it from a heavily anchored human sector to natural populations and the fisheries coupled to them.

## How Sound reads a fish stock

RICD reads every system through three layers of information. Sound reads two quantities through all three, each a full triangle, with the readings for each layer chosen under pre-registered tests, as they were for Tell.

- **Abundance.** Official: what an assessment said about the stock at the time. Operational: what a later assessment of the same stock found for the same years, once it had time to revise them. For U.S. stocks these come from Stock SMART, where each assessment is dated and carries its own series, and only assessments that measured the stock the same way are compared, so a change of definition never reads as a revision; elsewhere they come from RAM Legacy. Meta: two independently collected messengers, the fishery-independent survey index (field observation by survey scientists) and commercial catch per unit effort (the fleet's revealed reading of the stock). A split between the two is where hyperstability shows: catch rates that hold steady while the stock declines, because fleets concentrate on the fish that remain. In the collapse of northern cod, high commercial catch rates were read as a healthy stock while the stock was falling.
- **Removals, the main test.** Official: the catch limit set. Operational: the catch actually taken. Meta: three messengers, each registered by allegiance before any outcome is seen: the scientific advice body, whose advice states the stock's limits; the industry advisory bodies, whose recommendations speak for the operation; and the management council itself, a swing vote metamessenger that sides with one or the other from decision to decision.

A gap counts as divergence only beyond a line set from that region's own reporting noise: 25% in the Canadian Atlantic and 20% elsewhere, with the noise measured before any outcome was seen.

Messenger alignment is itself a signal. Where a system is divergent, its messengers act as a firewall between the layers; where it is aligned, as a membrane. Reading how the messengers split, and with whom, shows where a system's entropy went.

The two triangles combine by one rule from the RICD Spine (protocol §9). For each stock and year, the official–operational divergence is the larger of the two triangles' readings; each meta divergence is the larger across the triangles that have meta readings; and the total divergence is the sum of the three. Each triangle's own readings are reported as well, so a result always shows which triangle carried it.

The gap between what an assessment said at the time and what later assessments showed is the divergence Sound is built to measure. A historical year enters that reading once later assessments have had at least five years to revise it, so every gap Sound reads has had time to show. A stock assessment is itself an estimate, read through an opaque surface; that is what the name means.

## Planned tests

1. **Field check (complete):** which tables, time-series types and assessment versions exist, so that every later script is written against the real data. The stock crosswalk built on it is frozen.
2. **Channel selection (protocol consolidated):** the official, operational and meta readings for both quantities, each messenger tested alone and in the meta aggregate, chosen under pre-registered tests before any blind sample is drawn.
3. **The divergence test (when Sound resumes):** whether the official record (closures, catch decisions, published estimates, reference points, and adopted limits against scientific advice) keeps pace with each stock's own state.
4. **Threat-associated bending (when Sound resumes, U.S. stocks):** whether the official record bends more for stocks near the collapse floor than for stocks well above it.
5. **Drift against shock:** whether slow decline ends in collapse more often than sudden shock, because a slow decline is normalized both inside the fishery and by those who could intervene, while remaining easier to reverse before the point of no return. Northern cod is the case study. Fisheries science already has a name for the normalization: the shifting baseline (Pauly 1995).
6. **Anchoring:** how outside support and intervention (rebuilding plans, catch limits, and temporary or partial closures, such as seasonal and area closures) hold stocks that are already in distress, compared with the heavy anchoring Tell measured in higher education.
7. **Comparative permeability (registered; runs once the dated record is assembled):** whether management bodies whose law binds catch limits to scientific advice respond faster to scientific deterioration.
8. **Collapse prediction (moved to RICD-Well):** whether the tracker's point-of-no-return reading foresees collapse five years ahead from what was known each year. See [the measurability report](reports/sound_prediction_test_measurability.md).

Collapse is read from each stock's own biomass: a stock counts as collapsed when its biomass stays below 20% of its highest estimated level for two consecutive years (operational biological collapse). Official closures and moratoria are the secondary outcome and the official side of the divergence test. Temporary or partial closures, such as seasonal and area closures, are anchors: limits on extraction that hold a stock while it can still rebuild.

## Data

RAM Legacy Stock Assessment Database. 2024. Version 4.66-assessment-only. Released 2024-11-06. Retrieved from DOI [10.5281/zenodo.14043031](https://doi.org/10.5281/zenodo.14043031). Its 22 releases archived on Zenodo, from v4.40 (2018) onward, are records of what each assessment stated at the time.

NOAA Fisheries. Stock SMART (Stock Status, Management, Assessments & Resource Trends), read through the `stocksmart` R package (NOAA-EDAB). Dated U.S. stock assessments, each with its own time series, used for the abundance reading of U.S. stocks.

North Pacific Fishery Management Council. Meeting records (meetings.npfmc.org): advisory panel, council and Scientific and Statistical Committee recommendations on Alaska groundfish specifications, used for the removals messengers in stage 2.

Integrated Taxonomic Information System (ITIS), for matching species names across sources.

## Related projects

- [Recursive Information-Container Dynamics (RICD)](https://github.com/carmen-speer/Recursive-Information-Container-Dynamics): the theory, its manuscript and the guides to using it.
- [RICD-Tell](https://github.com/carmen-speer/RICD-Tell): Tell, the higher-education tracker and the first of the three C-CT domain tests.
- RICD-Well: groundwater aquifers, the next domain for the collapse-prediction test, with a physically defined collapse line and records that keep each measurement as taken; not yet built.
- RICD-Trust: nonprofit organizations, the third domain test; not yet built.
- RICD-World3: the World3 model read as RICD containers, with additions drawn from the trackers' findings; not yet built.

Sound is the second of three tests of RICD's general tracker in unlike domains, with its collapse-prediction test continuing in RICD-Well; the agent tracker follows once all three pass. The full plan is in the [RICD repository's future projects](https://github.com/carmen-speer/Recursive-Information-Container-Dynamics/blob/main/future_projects/README.md).
