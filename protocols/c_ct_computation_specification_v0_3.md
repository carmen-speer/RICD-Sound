# RICD general C-CT computation specification, version 0.3

Derived from the frozen RICD 18.3 Spine (§§6.3.3, 7.3, 7.4, 7.9, 10.3a and 15.2). Adopted by reference in RICD-Sound draft 10, §§8.4 and 12.2, and written to serve RICD-Well unchanged. December 24, 2026. Version 0.2 incorporated the rulings of December 24 and the corrections from ChatGPT's review of version 0.1, each checked against the text (§12 lists them). Version 0.3 adds the debt attribution by layer (§9.5), ruled the same day.

# 1. What this specification does, and what it found

This document writes the headline collapse-tracker computation once, for every RICD tracker: the resource balance and debt, the coverage ratio and its cases, the break-even crossing and its episodes, the slide, the projection, the distance to the point of no return, the flag, the guard against counting depletion twice, the executable comparators, the common-sample rule and the registered secondary diagnostics. Every step that follows from the Spine is derived here with its source; every choice the Spine leaves open was ruled on December 24 and is recorded with its reason in §11. Domain choices (what the reserve, work and renewal are) stay in the adapter; Sound's are in §10.

**The headline flag needs no fitted RICD parameter.** It uses the balance (§7.4), the debt (§7.9), coverage and slide (§10.3a) and the point of no return (Definition 10.3a.8). None of the weights of d_A, the stress and permeability terms, or the ten parameters of draft 10 §8.5 enter it. The only fitted quantity is the adapter's renewal curve, fitted on information published by the prediction year, so nothing in the flag is tuned to outcomes.

**The guard against double counting is in the Spine, and it yields an exact identity.** Definition 10.3a.8 reads available capacity at the crossing and subtracts only the debt accrued since. Where the reserve is observed or estimated each year and renewal is modelled, the reading reduces to an identity (§5.3): the distance to the point of no return equals the current capacity above the floor, minus the renewal the curve did not expect since the crossing, minus the obligations owed but left unfunded since the crossing. The tracker's predictive value beyond a trend-to-floor line therefore rests on what the theory adds: dating the break-even crossing, projecting work and renewal separately at the current slide, and declining to credit windfall renewal against debt. A registered secondary diagnostic (§9.3) tests whether that last feature improves prediction.

**The tracker reads one independent floor, shared with its binding trend comparator.** Ruled December 24: the tracker's floor is the outcome's line as knowable at the prediction date, the same line R7 uses, so that the binding comparison is fair and no official-layer line enters the headline reading. Floors drawn by the management system enter only a registered secondary run (§9.4).

# 2. Inputs

The computation is a deterministic function of its inputs. For each container i and prediction year t it receives the reading years y = y_0, …, y_max(t), where y_max(t) is the last year the adapter's information cutoff allows, and:

> W_y, total work over year y; U_y, unfunded draws and maintenance shortfall owed (§7.3), zero where the adapter has none;
>
> E_y^(k), k = 1, …, K, posterior draws of renewal (net exchange) over year y, for y_0 ≤ y ≤ y_max, and matched draws R_y^(k) of the reserve at the start of year y, for y_0 ≤ y ≤ y_max + 1 (the terminal reserve R\_{y_max+1} is required: the identity and the projection both use it);
>
> P_prod,y, a_y, d_x,y and the anchor stocks A_u, A_m, A_x (Definition 10.3a.10): zero unless the adapter activates them; L, borrowing still obtainable (Definition 10.3a.7), zero unless supplied;
>
> for every active term other than W and E, an adapter-registered projection rule (§6.2); an active term without one makes the projection unavailable;
>
> F_t, the floor, fixed for every reading made at t (§2.1).

The posterior draws are made upstream by the adapter and archived with a hash; this computation never refits. Two independent implementations therefore receive identical inputs, and must produce identical flags. Each prediction year is computed afresh from that year's fit; nothing computed at an earlier t is carried forward, and no reading is backdated.

Time basis: annual, Δt = 1. The reserve is read at the start of each year; work, renewal and the other terms are flows over the year. The balance of §7.4 reads

> R\_{y+1} = R_y + E_y + P_prod,y + a_y − d_x,y − W_y + ε_y,

where ε_y is the change in the reserve that the booked terms do not explain (in a state-space fit, the process residual). U is owed but unfunded, so it does not move the reserve. Under the pre-recovery convention of §7.9, ε never enters the debt.

## 2.1 The floor (ruled December 24)

F_t is the outcome's line as knowable at t: the fixed share (Sound: 20%) of the highest value in the reserve series of the latest assessment published by t, in the tracker's reserve quantity. The binding trend comparator R7 uses the same rule (§8.2). Floors drawn by the management system (published limit reference points, plan-derived limits) are official-layer quantities; they enter only the registered secondary run of §9.4. Why: a comparator aimed at the outcome's line while the tracker aims at another line would hold an advantage unrelated to the theory, so a loss could not be read; and a floor drawn by the official layer would let that layer, which RICD expects to understate distress, into the tracker's reading of the container. Where the outcome is read on a different quantity of the same container (Sound: spawning biomass for some stocks, with the tracker's reserve in total biomass), the same rule applies to each quantity separately and the difference is reported.

# 3. Coverage and its cases

For each draw, where E_y^(k) \> 0, coverage is the Spine's obligation coverage (Definition 10.3a.3; equal to funded coverage when U = 0, as in Sound):

> c_y^(k) = (W_y + U_y) / E_y^(k).

Where production or anchor payments are active, the adapter uses the gap ratio c_A = (W + U)/(E + P_prod + a) of Definition 10.3a.12 and states so. Every year, in every case, the deficit (the integrand of §7.9) is recorded:

> d_y^(k) = W_y + U_y − E_y^(k) − P_prod,y − a_y + d_x,y.

The five cases of draft 10 §8.1, draw by draw (the posterior probability of each case is reported beside the median reading):

|          |          |             |              |                                               |                                        |
|----------|----------|-------------|--------------|-----------------------------------------------|----------------------------------------|
| **Case** | **Work** | **Renewal** | **Coverage** | **Debt**                                      | **Status for crossing**                |
| \(i\)    | W \> 0   | E \> 0      | defined      | accrues d (signed)                            | above if running mean \> 1, else below |
| \(ii\)   | W \> 0   | E = 0       | undefined    | accrues d = W                                 | above                                  |
| \(iii\)  | W \> 0   | E \< 0      | undefined    | accrues d = W − E                             | above                                  |
| \(iv\)   | W = 0    | E \< 0      | undefined    | accrues d = −E (a deficit without extraction) | skip                                   |
| \(v\)    | W = 0    | E = 0       | undefined    | d = 0                                         | skip                                   |

A year with W = 0 and E \> 0 is case (i) with c = 0. **Running mean.** m_y^(k) is the mean of c^(k) over the years among y − 2, y − 1 and y where c is defined; it exists when at least two of the three are defined. **Status.** Each year is above, below, skip or missing: case (i) by its running mean (missing if the running mean does not exist); cases (ii) and (iii) above; cases (iv) and (v) skip; a year whose inputs are missing, missing.

# 4. The break-even crossing and the episode

**Confirmed crossing in the record.** A crossing is confirmed at the first pair of qualifying observations y_1 \< y_2 ≤ y_max, both with status above and with only skip years between them; they need not be consecutive calendar years. A missing year breaks the pair. The crossing year is t\* = y_1, the confirmation year is y_2, and the elapsed years y_2 − y_1 are reported with every crossing.

**Debt since the crossing.** Definition 10.3a.8's post-crossing debt, annual, starting at zero and including the crossing year:

> δR\_\*(y) = Σ\_{s = t\*}^{y} d_s, y ≥ t\*.

δR\_\* is signed; surplus years pay it down (Definition 10.3a.9). The global debt δR of §7.9 is reported but never enters the flag, so no normalization and no historical range enter the headline.

**End of an episode (ruled December 24).** An episode ends in the first year, at or after its confirmation year, in which δR\_\* ≤ 0: everything accrued since the crossing has been repaid. If δR\_\* ≤ 0 already at confirmation, the episode ends in the confirmation year. The container is then pre-crossing, and a later crossing opens a new episode with capacity read afresh at that crossing. A container that has stopped accruing debt but not yet repaid it remains in its episode.

**A missing year inside an episode.** If any deficit year after the crossing is missing, δR\_\* is unknown from that year on. It stays unknown for every later reading of that episode, because whether and when the episode ends by repayment cannot then be established; the stock-years affected are unscored, counted and reported with their reason. An adapter may supply a reconstruction of the missing year only if its method is registered before outcomes are opened; reconstructed years carry the reconstructed input type (§15.2) through every reading computed from them.

# 5. The point of no return

## 5.1 Distance and effective margin

Within an episode, per draw (Definitions 10.3a.8 and 10.3a.11):

> Δ_PNR(y) = R_avail(t\*) + A(y) − δR\_\*(y), R_avail(t\*) = R\_{t\*} − F_t + L,
>
> Δ_eff(y) = R_avail(t\*) + A_m(y) − A_x(y) − δR\_\*(y) = Δ_PNR(y) − A_u(y).

Available capacity is the reserve above the floor at the start of the crossing year, plus borrowing where the adapter supplies it (Definition 10.3a.7). With anchors inactive and L = 0, as in Sound, Δ_eff = Δ_PNR and the point of no return is exhaustion of the margin above the floor.

## 5.2 Reached

The point of no return is reached at prediction year t when the latest reading is within an episode and Δ_PNR(y_max) ≤ 0, that is, at the start of year t.

## 5.3 The identity, and the guard against double counting

Substituting the balance of §2 into the deficit gives d_s = R_s − R\_{s+1} + ε_s + U_s. Summing from the crossing year to y:

> Δ_PNR(y) = (R\_{y+1} − F_t + L + A(y)) − Σ\_{s=t\*}^{y} ε_s − Σ\_{s=t\*}^{y} U_s.

The distance to the point of no return is the current capacity above the floor, less the renewal the curve did not expect since the crossing, less the obligations owed but left unfunded since the crossing. For Sound, where U = 0, A = 0 and L = 0, it is the current margin less unexpected renewal since the crossing. Debt accrued since the crossing is already reflected in the current reserve; reading capacity at the crossing is what keeps it from being counted twice.

**Guard (required of every implementation).** Δ_PNR is computed by the ledger formula of §5.1, from the reserve at the crossing. Subtracting debt from the current reserve counts each year's depletion twice and is an error. Each implementation also computes the right-hand side of the identity, with every term, and checks agreement for every draw to within 10⁻⁹ of the reserve's scale; disagreement is a defect in the inputs or the code, never a reading.

# 6. Slide and projection

## 6.1 The slide

With any positive renewal series, the proof of Proposition 10.3a.1 gives log c = log W − log E and g_sl = μ_W − μ_E. The tracker estimates the decomposed slide: μ_W and μ_E separately, each by its own Theil–Sen slope, and g_sl as their difference. The difference of two Theil–Sen slopes is not in general the Theil–Sen slope of log c; the decomposed estimate is the registered one, because it keeps work and renewal apart (Proposition 10.3a.1). **Window.** The five calendar reading years y_max − 4 to y_max, using those in which W and E^(k) are both positive; at least three are required. The Theil–Sen slope of points (j, x_j) is the median of (x_j − x_i)/(j − i) over all pairs i \< j, the mean of the two middle values when their number is even; the level at y_max is the line's value there, with intercept the median of x_j − slope·j. With three to five points the median's resistance to a single outlying year is limited, and the posterior probability of §7 carries only the uncertainty of the adapter's draws, not the sampling uncertainty of the slopes or of extrapolation itself; both limits are stated with every result.

## 6.2 The projected deficit

For h = 1, …, 5, per draw. **Log projection**, used only when the latest reading year y_max itself has W \> 0 and E^(k) \> 0 and the window has at least three years with both positive:

> Ŵ\_{y_max+h} = Ŵ\_{y_max}·e^{μ̂\_W·h}, Ê\_{y_max+h} = Ê\_{y_max}·e^{μ̂\_E·h}.

Holding both drifts gives the current slide with its decomposition: a container whose renewal is falling while its work is being cut is projected differently from one whose work holds steady. Every other active term is projected by its adapter-registered rule, and the projected deficit keeps every term of the historical deficit:

> d̂\_{y_max+h} = Ŵ + Û − Ê − P̂\_prod − â + d̂\_x, each at y_max + h; inactive terms are zero.

**Deficit fallback**, used whenever the log projection's conditions fail (for instance, renewal negative in the latest year, which an exponential path cannot represent): the deficit itself is projected linearly, d̂\_{y_max+h} = level + b·h, with level and slope b by Theil–Sen on d over the same five calendar years, at least three defined. Projections by the fallback are labelled.

## 6.3 The projected episode (ruled December 24)

The projection runs the episode rules of §4 forward, with one registered difference. **Starting state.** At y_max the record leaves the draw either within an episode (with δR\_\*(y_max) and R_avail(t\*)) or pre-crossing, with margin M = R\_{y_max+1} − F_t + L. **Projected crossing.** A pre-crossing draw crosses in the first projected year with d̂ \> 0; that year is the crossing year, its capacity is the projected margin at its start, and its deficit is the first term of the new debt. Confirmation by a second year is not required in the projection. Why (ruled December 24): confirmation filters noise in observed data; the projection is a smooth trend with no noise to filter, so once its lines cross they stay crossed, and requiring confirmation would only delay warnings. In an early-warning tracker a late warning is a real cost, and filtering noise that is not present buys nothing. The event is the same in record and projection, catch (work) exceeding renewal; only the standard of evidence differs. **Projected repayment.** Within a projected episode, δR\_\* evolves by the projected deficits, and the episode ends at the first projected year with δR\_\* ≤ 0, exactly as in §4; a later projected crossing opens a new episode with capacity read from the projected reserve, R̂\_{y+1} = R̂\_y − d̂\_y + (other booked terms), at its start. **Projected point of no return.** The first projected year, within an episode, with Δ_PNR ≤ 0.

**Horizon.** Δ_PNR at the end of projected year y_max + h is the capacity at the start of year t + h, so h = 1 to 5 covers the starts of years t + 1 to t + 5, and “reached” (§5.2) covers the start of year t. These match the outcome's five-year window (draft 10 §9.2).

# 7. The flag

Per draw k, three readings are recorded at prediction year t: break-even crossed (the latest reading lies within an episode), point of no return projected within five years, and point of no return reached. The draw flags when it is reached or projected. A draw is jointly computable when both the reached reading and the projection can be computed for it.

**Rule.** The stock-year is scored only if at least half of the K draws are jointly computable; otherwise it is unscored and the reason recorded, whatever the value of any reading, so that exclusion never depends on the predictor. Among jointly computable draws, p_flag is the share that flag, and the headline flag is raised when p_flag ≥ 0.5. Reported beside it: the missing fraction; the bounds p_low (every missing draw counted unflagged) and p_high (every missing draw counted flagged), with the label sensitive to missingness when they straddle 0.5; the posterior medians of c, m, δR\_\*, Δ_PNR and the slide; and the probability that coverage exceeds 1. Missing is never read as zero, and a missing projection is never read as “not projected”.

**A margin below the floor before any crossing.** Where the margin is at or below zero but no crossing has occurred, the point of no return is undefined (Definition 10.3a.8 applies only past break-even). The state is recorded as below the floor without a crossing; the draw flags only if the projection finds a crossing followed by Δ_PNR ≤ 0.

**What the headline does not use.** d_A and its weights, S, F, Π_f, the hull-breach inequality and the regime machinery, which need fitted parameters, are reported only in secondary analyses. Anchor terms are general and inactive in Sound.

# 8. Comparators and the common sample

## 8.1 The common-sample rule

For each comparator c, the paired sample S_c is the set of stock-years where the tracker's flag and c's flag both exist and the outcome state is positive or negative (draft 10 §11). J_RICD and J_c are both computed on S_c; a binding comparator fires if J_c ≥ J_RICD on S_c, a tie counting as failure. R1 to R3 are read on the tracker's full scored set. Stock-years where c cannot run are reported separately with their count and reasons. Intervals for ΔJ = J_RICD − J_c use whole-stock resampling with identical resampled stocks for both predictors (10,000 resamples, 95% percentile interval, seed 20261218); a resample lacking positives or negatives takes J = 0 and is counted.

**Random streams.** Every procedure that uses random numbers (resampling, surrogates) draws them from the registered generator (PCG64) seeded with 20261218, with a separate stream for each stock and prediction year derived by the generator's registered spawning method in the order of stock identifier and year, so that results do not depend on processing order.

## 8.2 R7, trend to floor (binding)

Input: the reserve series of the latest assessment published by t, as published, in the outcome's quantity, with floor F^R7_t, the same rule as the tracker's (§2.1). The trend is the Theil–Sen slope of the log series over the last five published calendar years (at least three present, all positive). Biomass is projected from the line's value at the last published year to the start of each year t + 1 to t + 5. R7 flags when the latest published value or any projected value is at or below F^R7_t. R7 remains binding, as ruled December 18.

## 8.3 R4, critical slowing down on detrended catch (binding)

**Series.** Annual work (Sound: catch) from the first available year through y_max, at least ten consecutive years with no gap and not constant; otherwise R4 cannot run. Let n be the series length. **Detrending.** Gaussian kernel smoothing: the smoothed value at year i is Σ_j w_ij x_j / Σ_j w_ij with w_ij = exp(−(i − j)²/(2b²)) over all years of the series, bandwidth b = max(3, round_half_up(0.25·n)); residuals r_i = x_i − smoothed_i. **Rolling statistic.** Windows of w = max(5, floor(n/2)) consecutive residuals, sliding by one year. In each window, the lag-1 autocorrelation is Σ\_{i=1}^{w−1}(r_i − r̄)(r\_{i+1} − r̄) / Σ\_{i=1}^{w}(r_i − r̄)², with r̄ the window mean; a window with zero variance has no value and is dropped. At least three window values are required. **Trend statistic.** Kendall's τ-b between the window values and their window end years. **Surrogates.** 1,000 AR(1) series of length n with coefficient φ equal to the lag-1 autocorrelation of the full residual series (clipped to \[−0.99, 0.99\]), innovation standard deviation s·√(1 − φ²) with s the residuals' standard deviation, and first value drawn from the stationary distribution N(0, s²); each surrogate passes through the same detrending, windows and τ-b. **Threshold.** R4 flags when the observed τ-b exceeds the 950th smallest of the 1,000 surrogate values (a one-sided test at 0.05). Surrogates for which τ-b cannot be computed are counted and replaced from the same stream until 1,000 are valid.

## 8.4 R5, regional depletion prevalence, excluding the focal stock (binding)

Renamed December 24 from “region alone”, since the flag comes from other stocks' current depletion, not from membership alone. At each t, the focal stock is excluded from both shares. The regional share is the number of the region's other eligible stocks whose latest published reserve is at or below their floor (the rule of §2.1) divided by the number of the region's other eligible stocks; the all-region share is the same ratio over every other eligible stock in all regions, counted over stocks, not averaged over regions. R5 flags every stock-year of a region whose share exceeds the all-region share. Regions with fewer than three other eligible stocks use the pooled region of draft 10 §7.

# 9. Registered secondary analyses

None of these alters the headline flag or the pass criterion. Each is registered here before outcomes are opened and reported in full.

## 9.1 R7b, matched trend comparator

R7's rule applied to the tracker's own reserve information: the posterior median of the tracker's reserve draws in place of the published series, with the tracker's floor. With the shared floor of §2.1, R7b differs from R7 only in its reserve information, and from the tracker only in replacing the ledger (crossing, debt, slide) with a trend line; RICD scoring above R7b is the evidence that the theory's structure, given identical information, adds predictive value. Reported on the common sample with ΔJ and its interval.

## 9.2 Critical slowing down on the reserve

R4's procedure (§8.3) applied to the published reserve series of the latest assessment by t in place of work. If R4 on work performs poorly and this performs well, the weakness lies in the channel, not the method.

## 9.3 The windfall diagnostic (ruled December 24)

The identity of §5.3 makes the ledger's distinctive feature explicit: within an episode, unexpected renewal since the crossing is not credited against debt. The diagnostic recomputes the tracker with that credit given, replacing Δ_PNR by the current capacity, R\_{y+1} − F_t + L + A − Σ U, in the reached and projected readings, and compares the two versions on the common sample (ΔJ with its interval), with the stock-years where they disagree reported separately by the sign of the unexpected renewal. Registered directional hypothesis: the ledger version scores higher, because unexpected renewal is more often temporary than lasting. The reverse result is reported as evidence that the ledger overstates danger where renewal has durably improved. Since the renewal curve is refitted each prediction year, a lasting improvement is gradually absorbed into expected renewal; the diagnostic therefore tests the treatment of surprises the curve has not yet learned to expect.

## 9.4 Management-floor run

The tracker recomputed with the floors of draft 10 §8.2 (published limit reference point, plan-derived floor, generic fallback, the four categories kept apart), scored on the same outcomes. It asks whether reading the container against the management system's own lines predicts better or worse than reading it against the independent line.

## 9.5 Debt attribution by layer (ruled December 24)

The Spine charges divergence a resource cost through M_diverge = κ_D·D (Definition 7.9.1). Where work is measured in full in the same units as the official and meta claims (Sound: catch, enacted limit and scientific advice, all removals), that charge would count the same units twice, so κ_D is inactive there and the cost of divergence is read instead by attributing the debt already accrued to the layer whose divergence produced it. Nothing is added to the debt. For a year with deficit d_y = W_y − E_y \> 0 (anchors and unfunded draws inactive), with official claim L_y and meta claim A_y in the units of W, and writing E⁺ = max(E_y, 0), the interval (E_y, W_y\] is split into four parts that sum exactly to d_y:

> renewal deficit: d^E = max(0, min(W, 0) − E) (modelled loss of the reserve without extraction, case (iv) of §3);
>
> within the advice: d^m = max(0, min(W, A, L) − E⁺) (extraction beyond renewal that the advice and the limit both allowed: the science itself too permissive);
>
> limit beyond the advice: d^om = max(0, min(W, L) − max(E⁺, A)) (extraction beyond renewal allowed by a limit set above the advice: the official layer diverging from the meta layer);
>
> catch beyond the limit: d^op = max(0, W − max(E⁺, L)) (extraction beyond the enacted limit: the operation diverging from the official layer).

Proof that the parts sum to d_y: the four sets (E, min(W, 0)\], (E⁺, min(W, A, L)\], (max(E⁺, A), min(W, L)\] and (max(E⁺, L), W\] partition (E, W\], since every removal level above the renewal either lies at or below zero, at or below both claims, above the advice but at or below the limit, or above the limit; when L ≤ A the third set is empty and the second runs to min(W, L). ∎ Where the meta claim is unavailable, d^m and d^om merge into one part, extraction within the limit, labelled two-channel; where the official claim is unavailable, the year is not attributed. Each part is computed draw by draw and summed over the debt since the crossing (§4), and reported as posterior medians of each part's share. Example: renewal 9,000 tonnes, advice 8,000, limit 10,000, catch 12,000: d = 3,000, with d^op = 2,000, d^om = 1,000, d^m = 0, d^E = 0. Reading: debt driven mainly by d^op is compatible with the operation diverging from the official layer; mainly by d^om, with the official layer bending away from the science; mainly by d^m, with the advice itself too permissive. These are readings for the divergence test and the regime follow-up, read under their safeguards, never inputs to the headline flag. For a tracker whose work is not measured in full, κ_D stays available as in the Spine.

# 10. Sound's instantiation (adapter annex)

Work W_y: catch Cpair in year y (draft 10 §5.1). Renewal E_y: surplus production P̂(B_y) from the registered production curve (§8.1a), posterior draws from the state-space fit made with information published by t. Reserve R_y: total biomass at the start of year y, posterior draws from the same fit, for y up to y_max + 1 (the spawning-biomass proxy tier waits on its own observation model, draft 10 §8.1a). Floor F_t: 20% of the highest total biomass in the latest assessment published by t (§2.1); for R7 and R5, 20% of the highest value in the outcome's quantity. U = 0, L = 0, P_prod = 0 (production enters as net exchange, ruled December 17), anchors inactive. Cutoff: y_max = t − 1. Accounting interval: each assessment's convention, recorded and mapped to start-of-year reserve and calendar-year flows; an assessment whose convention cannot be mapped leaves the stock-year unscored. Draws: K = 4,000, archived and hashed before the computation runs.

# 11. Rulings of December 24, 2026

**Floor.** The tracker and R7 read one independent floor, the outcome's line as knowable at t (§2.1); R7 stays binding; management floors become the secondary run of §9.4; R7b becomes the secondary comparator of §9.1. **Projected crossing.** A single projected year of deficit is a crossing; confirmation applies to observed data only (§6.3, with the reason stated there). **End of an episode.** Full repayment of the debt since the crossing, in the record and in the projection, with the two edge cases of §4. **Windfall diagnostic.** Registered (§9.3). **Divergence cost in a fully measured domain.** κ_D inactive where work is measured in full in the units of the claims, so nothing is counted twice; the cost of divergence read instead by attributing the accrued debt to layers (§9.5). **Critical slowing down on the reserve.** Registered (§9.2). **R5** renamed regional depletion prevalence, excluding the focal stock. Settled with ChatGPT as technical choices (agreed between the two reviewers, per the working rule for such points): the Theil–Sen slide estimator and its window; holding both drifts in the projection; the start-of-year horizon alignment; the draw-by-draw flag at p_flag ≥ 0.5; the executable details of R4 and R5.

# 12. Corrections from the review of version 0.1

All of the following were found by ChatGPT's review of December 23 and confirmed against the text. The identity of §5.3 omitted unfunded obligations and was exact only where U = 0; it now carries every term. The input contract omitted the terminal reserve R\_{y_max+1}. The projected deficit dropped the terms of the historical deficit other than work and renewal; it now keeps them, with adapter-registered projection rules. The projection lacked episode termination; it now runs the episode rules forward (§6.3). The log projection could project positive renewal when current renewal is negative; it now requires positive work and renewal in the latest year. The missingness rule did not fix its denominator; it now requires joint computability and reports bounds (§7). The window is stated in calendar years; the slide is stated as the decomposed estimate; the limits of the posterior probability are stated. Crossings report their elapsed years. R4's surrogate and edge-case rules are complete; R5 excludes the focal stock from both shares and counts over stocks. Version 0.1 claimed that R7 isolates what RICD's structure adds; it did not, since the two differed in floor and reserve information as well, which the shared floor and R7b now resolve.

# 13. Validation before freezing

Two implementations, written independently from this text, must produce identical flags, case statuses, crossing years, elapsed years and episode boundaries, and readings agreeing to 10⁻⁹, on synthetic cases with known answers and on the archived draws of the identifiability simulation. Synthetic cases: a logistic container with no process error, where Δ_PNR must equal the current margin exactly; the same with unfunded obligations, active production and active anchor terms, where the full identity of §5.3 must hold; a constant slide from c \< 1, where the projected crossing must match Proposition 10.3a.3's t\* to within a year; Proposition 10.3a.7's case (μ_W = 0), where the projected point of no return must match τ_W; each of cases (ii) to (v), including a skip year inside a confirmation pair and a missing year breaking one; renewal negative in the latest year with three positive years in the window (fallback required); an episode repaid at confirmation; an episode that ends by repayment and a second crossing, both in the record and within a projection; a missing year inside an episode; posterior draws with missing readings on either side of the joint-computability threshold, and with bounds straddling 0.5; points of no return falling exactly at the start of year t, of year t + 5 and of year t + 6; comparator floors matched and deliberately mismatched; and every comparator's cannot-run conditions. Any disagreement is resolved in the text of this specification, which is then reissued with a new version number, before either implementation is used on real data.
