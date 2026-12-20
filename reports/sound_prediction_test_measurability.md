# RICD-Sound: what the prediction test needs, where the fisheries record stands, and how to make the test measurable

**December 19, 2026. Status: decided before any outcome was opened. No stock-level value was seen by any decision-maker.**

## The upshot

RICD-Sound was designed to test whether the RICD collapse tracker can foresee the operational biological collapse of fish stocks five years ahead, using only what was known in each year. The registered protocol (draft 10, §13.1a) fixed in advance what would happen if the records could not support that test. The checks below found that they cannot yet: the fisheries world published what it believed about each stock in each year, but the main global database keeps only what is believed now, and the dated record is scattered across national report series. Under the rule registered before the result was known, the prediction test is reported as not measurable in this domain with the records available, and it moves to the next measurable domain. The finding is about the field's record-keeping. A research program to digitise the dated assessment record would make the test measurable, and Sound's registered protocol is ready to run the day those records exist.

## What the prediction test needs

The tracker reads each stock's biomass, catch and management decisions and flags stocks approaching their point of no return. A fair test lets the tracker see only what had been published by each prediction year. If it could see later estimates, it would be reading assessments revised with knowledge of the decline itself, and a correct warning would prove nothing. So the test needs, for each stock and year, the biomass estimate as published at the time, and enough years after each prediction to see whether a collapse followed.

The test also needs enough collapses to judge the tracker. The registration requires at least an 80% chance of observing ten or more collapses, and at least 80% power to show the tracker beats chance at a moderate effect (Youden's J = 0.30), in a simulation run on synthetic outcomes before any real outcome is opened.

## Where the record stands

The RAM Legacy Stock Assessment Database, the field's main global compilation, keeps mostly each stock's latest assessment. Its archived releases add little: across 22 releases, 303 stocks gained only six earlier assessments. So for most past years there is no estimate in RAM that was published by that year.

| Source of dated biomass | Stocks | Prediction years | Chance of 10+ collapses | Power at J = 0.30 |
|---|---|---|---|---|
| RAM dated years plus NOAA Stock SMART (U.S.) | 97 | 752 | 0.02 | 17–22% |
| The same, outcome observation extended to 2024 | 97 | 752 | 0.26 | 45–50% |
| Realistic: plus dated documents confirmed by blind checks, extended | 106 | 872 | 0.40 | 54–59% |
| Realistic, with every Canadian stock dated from 1993 (best case) | 125 | 1,545 | 0.82 | 76–78% |
| Upper bound: every document series digitised, extended | 133 | 1,799 | 0.89 | 81–84% |

The registered cohort has 135 stocks and 3,337 eligible prediction years. Simulations used the registered settings (central collapse scenario 18% over 24 years; outcomes synthetic). Only the upper bound passes both gates, and it assumes records that blind checks could not confirm.

The United States is the exception that shows what works: NOAA's Stock SMART stores every assessment since about 2005 as its own dated record, and it supplies a dated estimate for 218 of the 219 eligible U.S. prediction years.

## Why: the kind of data limitation

RICD classifies every data gap as one of three kinds, because each has a different remedy: (1) reported, but not through the channel used; (2) not reported when it should have been, by accident or by design; (3) impossible to measure.

The prediction test's gap is **kind 1: reported, but not through the channel used.** Each year's estimates were published, in New Zealand's Fisheries Assessment Plenary reports and Fisheries Assessment Reports, Canada's Science Advisory Secretariat documents, Chile's IFOP status reports, South Africa's status reports and ICCAT's scientific committee reports, but not kept in a machine-readable, dated form. Blind structure-only checks on December 19, 2026 found:

- **New Zealand:** dated biomass estimates in each assessment year, mostly from the 2010s (plenary reports online from 2006, assessment reports from 1988; earlier plenaries in print).
- **Chile:** annual status reports with model-based assessments for 18 of 19 stocks from 2014 or 2015.
- **South Africa:** status reports from 2010 with biomass series for some stocks; others sit in working-group documents that are not online.
- **ICCAT:** scientific committee reports from 1995 for all four stocks.
- **Canada (39 stocks, the largest group):** document series from 1977, but automated access was refused, so per-stock coverage could not be confirmed.
- **Argentina and Russia (9 stocks):** documents could not be reached or found online; their kind is undetermined, most likely kind 1.

A few stocks have narrower gaps of their own: New Zealand gemfish has no accepted assessment model, so no modelled biomass exists (kind 3), and one South African stock could not be identified with certainty.

Because the gap is kind 1, the remedy is digitising and re-routing, and the test becomes measurable once the record is assembled.

## How to make Sound's prediction test measurable: a research program

1. **Build a vintage archive of fish stock assessments.** For each stock and each assessment, record the biomass series exactly as published, with the publication date, from the national report series above. This is the dated record Stock SMART already keeps for the United States, extended to New Zealand, Canada, Chile, South Africa, Argentina, ICCAT and Russia. The work is structured extraction from several hundred assessment documents, much of it from PDF tables and figures, with a second extractor checking a sample.
2. **Extend outcome observation.** Add each stock's newest assessments beyond the registered RAM release, so that five-year outcome windows are complete for recent prediction years.
3. **Keep extraction blind.** Values are extracted by people or agents who make no design decisions, inside a sealed extraction, so the registered test stays a genuine prediction.
4. **Rerun the registered power check on the assembled count.** If it clears both gates, run Sound's registered protocol unchanged.
5. **Recommend dated archiving to the field.** The lasting fix is for assessment bodies and compilations to archive each assessment vintage with its publication date, as Stock SMART does. This would let the field check its own past judgements against what happened, a capacity of value well beyond this project.

A program of this size suits a funded research group or a collaboration with a fisheries science institution, and is beyond what a solo project can complete on its own budget.

## What happens next

The prediction test moves to the next measurable domain, chosen for records that keep what was measured at each date without overwriting it. Candidate domains are groundwater aquifers (RICD-Well) and forest harvest. Sound's other registered tests, which compare the official record with the stocks' own state, continue where their data can be measured; the protocol reports which ones.

## Records

Registered protocol: `protocols/sound_channel_selection_protocol_draft_10.md` (§13.1a). Field check 14: `data/field_check/total_biomass_check.json`. Dated power check: `data/simulation/dated_power_summary.json` and `data/simulation/dated_inputs.json`, with the inputs script `src/sound_power_dated_inputs.py` and workflow `.github/workflows/sound_power_dated.yml`. The blind document checks returned structure and years only; their exposure record is in the protocol (§19).
