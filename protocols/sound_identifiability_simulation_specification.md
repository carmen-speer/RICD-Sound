# RICD-Sound: identifiability simulation specification

Version 1, December 24, 2026 (rulings R1 and R2 given the same day). Written by Claude for implementation by ChatGPT; every line of code is checked by Claude before it is committed or run. Required by protocol draft 10 §§8.1a, 8.5, 9.3, 13.3 and 13.3a and by §13 of the general C-CT computation specification v0.3. Synthetic data and metadata only: no measurement value, outcome or score from any stock is read, printed or committed at any step.

## 1. What this simulation is for

Before Sound is registered, it has to show that its models can tell their parameters apart from data shaped like the data each stock actually has. A parameter is identifiable when the data narrow it down; it is not when its estimate is no better than the guess the model started with (the prior), or when two parameters trade off so that the data pin down only a combination of them. The simulation answers five registered questions:

1. **Production (§8.1a, §8.5).** On each stock's real pattern of available years, can the fitted Schaefer production curve recover expected renewal P̂(B) at the biomass levels actually observed, with honest uncertainty, and how good does that make the coverage readings and the headline flags of the computation specification?
2. **Prediction-history minimum (§9.3).** Is the registered minimum (five consecutive biomass years with catch in the first four) enough to fit the curve? If not, what minimum does the evidence support? (Under the ruling of December 18, a failure is reported before freezing and the minimum is reconsidered on that evidence alone.)
3. **The stage-1 parameters (§8.5).** For the C-CT's mechanism parameters, which are identified from a stock's own record, which only in the pooled readout, and which not at all; with the registered checks of κ against π_f and of collinearity among β_S, β_R and β_H; and the registered fixing rules applied.
4. **Measure 2's adequacy (§13.3a).** For which stocks is production identified well enough for continued extraction under depletion (measure 2) to run?
5. **Channel minimums (§13.3).** The minimum years per channel, and so the minimum stocks and stock-years, that the data-adequacy gate uses.

## 2. Blindness

Step 1 reads presence only: which years have a filled cell, never the cell's value. Steps 2 to 5 generate synthetic series from the patterns and fit them; no real series is read. Outputs are pooled metrics on synthetic data, per pattern and per scenario. Scripts follow CLAUDE.md rules 1 to 6: no `tsvalue`, no `adviceSentence`, whitelisted label families only, and no superseded output opened. The run record lists every input file with its SHA-256 hash.

## 3. Step 1: presence patterns (field check 15, metadata only)

For each of the 169 removals-cohort stocks, from the registered sources and join keys (draft 10 §3), write one row per stock and series with the calendar years in which a value is present: total biomass, spawning biomass, catch (Cpair), enacted limit (TAC) and scientific advice (RAM Cadvised, then the approved external routes, under the advice rules of §5.1). For U.S. stocks, use the newest Stock SMART series under the whole-series rule (§10). Add, for each prediction year t, whether a dated assessment published by t supplies the five-year biomass history (the logic of field check 14 and `data/simulation/dated_inputs.json`, tier t1). Output: `data/simulation/presence_patterns.csv`, with a JSON run record.

**Pattern groups.** A stock's pattern is the set of present years of each series, expressed as offsets from the series' first year (calendar years do not affect identifiability; lengths, gaps and overlaps do). Identical patterns are grouped. For computation, patterns are then clustered into at most 24 representative patterns on the biomass series length (bins 5–9, 10–14, 15–24, 25–39, 40 or more years), the number and placement of gaps (none, one or two, three or more; early or late), and the overlap of catch, limit and advice with biomass. Each cluster is represented by its medoid, an actual stock's pattern, and the file records which stocks each representative stands for. All results are reported per representative and mapped back to every stock.

## 4. Step 2: production (Part A, the priority)

**Generating model.** For each representative pattern, synthetic stocks follow a discrete Schaefer model with process error:

B_{y+1} = (B_y + r·B_y·(1 − B_y/K) − C_y)·exp(ε_y),   ε_y ~ N(−σ_p²/2, σ_p²),

with K = 1 (biomass is relative; units do not matter for identifiability) and B floored at 0.01·K. Observed biomass is B_y·exp(η_y), η_y ~ N(−σ_o²/2, σ_o²), present only in the pattern's biomass years. Catch is recorded without error in the pattern's catch years.

**Scenarios (generic, not taken from any cohort stock).** Productivity r ∈ {0.15, 0.40, 0.80} (slow, medium and fast stocks), crossed with three trajectory shapes, produced by a catch path that tracks a target harvest rate: (i) one-way decline, from 0.9K to 0.25K over the series; (ii) decline then recovery, from 0.9K to 0.3K and back toward 0.6K; (iii) fluctuation around 0.5K. That is nine scenario cells. Central error levels σ_p = 0.10 and σ_o = 0.15. Sensitivity, on the five most common representatives only: σ_o = 0.30, and observation errors autocorrelated with lag-one correlation 0.5. Why the autocorrelated case: the "observations" are published assessment estimates, which are smoother than survey data, and smoothness can make a fit look more certain than it is. Why the trajectory shapes: a one-way decline is known to identify r and K poorly, because the data never show the stock at more than one point on its production curve; the simulation must show how badly, not assume it.

**Fitting model.** The registered state-space Schaefer fit (§8.1a), on the data available at each cutoff, with priors: log r ~ N(log 0.3, 0.8²); log K ~ N(log(2·M), 0.8²), where M is the largest observed biomass up to the cutoff; initial depletion B_{y0}/K ~ Beta(2, 2); σ_p ~ HalfNormal(0.2); σ_o ~ HalfNormal(0.3). Estimation: NUTS (NumPyro preferred for speed; PyMC acceptable), four chains of 500 warm-up and 500 draws, target acceptance 0.9; a fit with any R-hat above 1.01, effective sample size below 400 for r, K or P̂, or any divergent transition is refitted once with 1,000 warm-up and target acceptance 0.95, and if it still fails it is recorded as failed and counted, never dropped.

**Cutoffs.** Each synthetic stock is fitted at data cutoffs of 5, 7, 10, 15 and 20 biomass years and at the full pattern (cutoffs longer than the pattern are skipped). The five-year cutoff is the registered minimum (§9.3). Ten replicates per pattern, cutoff and scenario cell, with seeds derived from 20261218 by the registered spawning method (computation specification §8.1).

**Metrics,** per representative pattern, cutoff and scenario cell, pooled over replicates:

- **contraction** of log r and log K: posterior standard deviation divided by prior standard deviation (registered fixing rule, §8.5: 0.9 or more means the parameter is fixed at its prior median);
- **posterior correlation** of log r and log K (registered rule: above 0.9 in absolute value means merge or fix; for r and K the merge is a reparameterization in MSY = rK/4 and K, which is reported if triggered);
- **recovery of P̂(B)** at every observed biomass year up to the cutoff: median relative error of the posterior median against the true expected renewal, the coverage of the 90% posterior interval (the share of years where the truth falls inside it), and the posterior coefficient of variation;
- **coverage readings:** the same three measures for coverage c = C/P̂, where defined, and the agreement of each year's case (i to v) with the true case;
- **flags:** the headline flag of the computation specification v0.3, computed from the fitted draws and from the true synthetic state, with agreement, false flags and missed flags (this step is the first implementation of the computation specification; the second, independent implementation follows separately);
- **failed fits,** counted.

## 5. Step 3: the stage-1 mechanism parameters (Part B)

**Model.** Sound's C-CT state-space model is Tell's (`src/model.py` and `src/dynamics.py` in RICD-Tell), with Sound's channels: official O_o = enacted limit, operational O_p = catch, meta P_m = scientific advice, each as log removals, with divergences measured by the registered distance d = g/(1 + g) (§7), and resource debt from the production model of Part A (computation specification §§3 to 5). Parameters and priors as in Tell: κ (official tracking rate) ~ Beta(1, 1); γ_F ~ LogNormal(0, 1); ξ ~ HalfNormal(0.05); π_f ~ Beta(2, 2); λ ~ LogNormal(0, 0.5); κ_D fixed at zero (ruling R2, §8); β_S, β_R, β_H ~ HalfNormal(1); κ₄ ~ HalfNormal(1). Noise terms are not counted as mechanism parameters.

**Simulation.** For each representative pattern, true parameter values are drawn from the priors (ten draws per pattern, so that recovery is checked across the whole prior range), the channel series are generated on the pattern's years, and the model is fitted at the full pattern and at 10 years. Estimation settings as in Part A.

**Metrics:** contraction for every parameter; the posterior correlation matrix, reporting κ against π_f and every pair among β_S, β_R and β_H (registered checks); recovery bias and 90% interval coverage; and the registered fixing rules applied mechanically, producing the list of parameters fixed at their prior medians and pairs merged or fixed. Expected finding, to be confirmed or refuted, not assumed: parameters that enter no likelihood term of a single stock's record (β_S, β_R, β_H and κ₄, which act only through d_A and the readout) will show no contraction per stock and are identifiable, if at all, only in the pooled readout fitted to outcomes; the simulation reports this plainly.

## 6. Step 4: from metrics to registered decisions

- **Production identified (per representative and cutoff):** the adequacy criterion of §8 applied to Part A's metrics. A stock inherits its representative's result.
- **Minimum history (§9.3):** the smallest cutoff at which production is identified under the criterion. If larger than five biomass years, this is reported before freezing as a finding, with the evidence.
- **Measure 2 adequacy (§13.3a):** the stocks whose representative meets the criterion on the latest assessment (full pattern).
- **Channel minimums (§13.3):** for each channel (removals: limit and catch; advice; abundance), the minimum number of years at which its parameters meet the fixing rules and recovery criteria; the counts of stocks and stock-years meeting each minimum.
- **Fixed and merged parameters (§8.5):** the mechanical result of the registered rules, committed before any scoring.

## 7. Outputs, code and running

Code: `src/sound_field_check_15.py` (Step 1) and `src/sound_identifiability.py` (Steps 2 to 4), Python 3.11 with pinned versions added to `requirements.txt`. Outputs: `data/simulation/presence_patterns.csv`, `data/simulation/identifiability_summary.json` (all metrics, pooled per representative, cutoff and scenario, synthetic only) and `reports/identifiability_results.md` (a plain summary written by Claude from the JSON). Running: a GitHub Actions workflow, "Sound identifiability simulation" (`sound_identifiability.yml`), as a matrix over representative patterns, each job well under the six-hour limit; total fits for Part A are at most 24 × 6 × 9 × 10 = 12,960, which NumPyro should complete in roughly ten to fifteen machine-hours across the matrix. Each job writes its partial JSON as an artifact; a final job combines them. No step waits on another with sleep or polling.

## 8. Ruled choices and defaults

Two choices affect how the test is built; both were ruled on December 24, 2026, and the code takes them as configuration values. Every other choice in this specification is technical and is settled between Claude and ChatGPT.

**R1. When is production "adequately identified"?** Ruled as proposed: for a pattern at a cutoff, across the nine scenario cells, the median posterior coefficient of variation of P̂ at observed biomass is at most 0.5, the 90% intervals cover the truth at least 80% of the time, and headline flags agree with the true flags at least 80% of the time.

**R2. The divergence cost κ_D in Sound.** In Tell, a divergent account draws on resources as an extra cost. In Sound the resource is biomass and the work is catch, which is measured in full, overshoot included; an extra divergence cost on biomass would count the same tonnes twice. Ruled: κ_D fixed at zero in Sound (inactive), leaving nine stage-1 parameters (eight of Tell's plus γ_F), so that nothing is counted twice. The cost of divergence is read instead by attributing the accrued debt to layers (computation specification v0.3, §9.5).
