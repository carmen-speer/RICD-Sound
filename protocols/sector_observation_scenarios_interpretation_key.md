# RICD: sector observation scenarios (interpretation key)

December 18, 2026. Registered before any outcome of RICD-Sound is seen, and written for use by any later tracker. It sets out, in advance, what each entropy regime would look like in the records of a managed sector, which observable patterns distinguish neighbouring regimes, and which patterns would show a sector to be healthy. Its purpose is that every regime reading is made by criteria fixed before the data are opened, so that no reading can be fitted after the fact. Amended the same day after independent review (ChatGPT), before any outcome was seen. Amended December 24, 2026, before any outcome was seen, under the rulings on the review of the comparative hypothesis (decisions D1 to D10 and fold-ins 1 to 8, with qualifications on D2, D6 and D8), in the same words as RICD-Sound draft 10.

## 1. Scope and place in the design

Trackers are built to measure collapse dynamics, not to tell regimes apart, and regime follow-ups come after a tracker's findings. This key is therefore the registered interpretation scheme for two things only: the test of divergence between a container's actual state and its official record, and the regime follow-ups that come after a tracker has reported. It plays no part in a tracker's own scoring. A regime named for a sector before testing enters only as the starting hypothesis for choosing channels, never as the conclusion a test is built to reach.

Unit classified: the management body (for example a regional fishery management council, a national fisheries ministry, an international commission, or the governing body of an educational sector), because reporting behaviour is institutional: closures, limits, reference points and revisions are decided by bodies. The units it manages (stocks, institutions) are the evidence. A body managing many units is classified from the pattern across them; a single unit's record is never enough to classify a body. Where scientific assessment, advisory recommendation and management decisions are performed by different organisations, the responsible body is identified separately for each measure, so that a scientific assessment error is never attributed to the management body that received it.

## 2. The three observable dimensions

-   Container state: the best available independently operationalised estimate of each managed unit's condition (direct measurement is usually impossible, so estimated quantities such as biomass are treated as estimates, not unmediated observations), read independently of the official decision record (for fisheries, biomass against the unit's registered collapse floor; for higher education, the operating reserve and the coverage of costs by revenue).

-   Official record: what the managing body records and publishes about the unit (closures, limits, status determinations, reference points, rebuilding plans, revisions of earlier estimates, and the categories the record is able to hold).

-   Response over time: what changes after a signal (remediation, its measured effect on removals or spending, the use and withdrawal of anchors).

## 3. Permeability: what makes a layer a firewall or a membrane

The administrative layer between a container's operation and its public story is the metamessage layer. In a healthy system it is a permeable, bidirectional membrane; in a divergent system it is a firewall. What decides which it is is permeability, not thickness: a large bureaucracy can be a membrane, and a small one a firewall. A record that cannot represent failure works as a firewall whether or not anyone designed it to, so this key measures function, never motive.

### Candidate formalisation (for later integration into RICD's formal math)

Let a crossing of unit i occur at time t_0 (its container-state estimate crosses a registered line, for example falls below its collapse floor), and let r_i(t; t_0) = 1 from the first time the official record reflects that particular crossing (a status determination, a limit cut, a closure). Latent upward lag: L_up,i(t_0) = inf{τ ≥ 0 : r_i(t_0 + τ; t_0) = 1}. If the unit's record ends at C_i, the observed lag is L\~\_i = min{L_up,i(t_0), C_i − t_0}, with an event indicator δ_i = 1 if recognition occurred within the record and 0 otherwise. A crossing that remains unrecognised during observation is censored, never assigned an infinite lag, unless permanent non-recognition is independently established. Recognition that precedes the crossing is recorded separately as anticipatory recognition. Upward permeability over horizon Δ, π_up(Δ) = Pr(L_up ≤ Δ), is estimated across the body's units with a censoring-aware estimator (for example Kaplan–Meier).

Let a_i(t) mark an official record change at time t (a new status, limit or plan). Downward lag: L_down,i = min{τ ≥ 0 : the operation changes accordingly by time t + τ} (for fisheries, removals relative to production move in the direction the record requires). Downward permeability: π_down(Δ) = Pr(L_down ≤ Δ). This measures observed responsiveness: temporal succession and directional agreement alone do not show that the record caused the operational change, so observed responsiveness is distinguished from causally established transmission, which requires further evidence.

Representability: σ_k = 1 if the body's record has no category able to hold event class k (closure, collapse, missed target), and 0 otherwise. A record with σ_k = 1 shows structural silence for class k: its upward permeability for that class is zero by construction. Structural silence is established only after the data-limitation kinds are applied: absence of a category in an accessible database is not absence from the body's complete record (a kind 1 gap) until the complete record has been checked.

Bidirectionality: β = 1 if two-way transmission exists at all (π_up \> 0 for at least one event class and π_down \> 0), and 0 otherwise. β records existence, not strength: it can equal 1 while both directions are very weak. Strength is measured by a continuous supplementary quantity, P_bi(Δ) = min{π_up(Δ), π_down(Δ)}, the strength of the weaker direction, so a strong downward channel cannot compensate for a nearly impermeable upward one. A membrane has π_up(Δ) and π_down(Δ) both high (so P_bi high), σ = 0 for the classes that matter, and β = 1. A firewall has low π_up, structural silence, or β = 0. Values for "high" and "low" are not fixed here; each tracker registers its Δ and its comparison before outcomes. These are candidate extensions for later integration into RICD's formal mathematics, not changes to the frozen Spine.

### The four observable signatures of permeability

-   Lag: how long after the container crosses a line the record shows it (estimates π_up).

-   Structural silence: whether the record can represent the failure at all (σ).

-   Responsiveness: whether a record change alters the operation, or findings accumulate while practice stays the same ("talk without action"; estimates π_down).

-   Two-way flow: whether operational signals ever revise the official story, or the story only flows down (β).

-   Apparent transparency is not permeability. A body may publish extensively, and present itself as open and science-led, while the meaning of what it publishes is shaded; Type C systems in particular perform the signature of health (mirroring). The volume or visibility of published data therefore never counts toward a membrane reading; only the four signatures above do.

## 4. Regimes as they would appear in a sector's records

## Throughout this section, the theoretical regime definitions are stronger than their observational proxies, and the two are kept distinct. Evidence that a body displays behaviour compatible with a regime is never equivalent to establishing its complete internal entropy regime. Formal empirical reports say "compatible with"; qualified discussion may say "appears to be"; neither implies certainty, and no reading says a body "is" a regime. Forcing a classification is forbidden (it would violate the Do No Harm principle as well as scientific integrity). Medium and high entropy are especially easy to mistake for each other, even in good data, and every regime reading carries that caution. Uncertainty about regime membership does not prevent a firm finding about a specific observable behaviour: a record can be shown to understate depletion systematically without the body being shown to be Type C. The evidence about the behaviour can be strong while the classification stays uncertain. Regimes differ in the relative frequency, combination, direction and persistence of behaviours, not in exclusive ownership of particular behaviours (ruled December 24): no individual route establishes a regime, and where the available observations cannot distinguish competing regimes, the result remains not distinguishable. Behaviours that cannot by themselves distinguish regimes, with the further evidence each needs (typical compatibilities, not exhaustive exclusions):

| Observed behaviour | Compatible regimes | Additional evidence needed |
|---|---|---|
| Delayed intervention | Medium, A, B, frozen C | Acknowledgment of deterioration, subsequent correction and persistence of delay. |
| Limits above scientific advice | All regimes, including low entropy where departure is justified | Scientific justification, effectiveness of alternative measures, responsiveness to corrective feedback and subsequent operation. |
| Downward biomass revisions | All regimes | Scientific basis, retrospective-pattern controls and systematic direction of revisions. |
| Downward changes to reference points | All regimes | Independent scientific justification and whether the changes weaken effective protection. |
| Adviser capture | A, fabricating C | Documented mechanism, accompanying claims and institutional trajectory. Capture alone does not establish internal self-accuracy. |
| Gradual or abrupt regulatory weakening | A, fabricating C | Documented pathway, relationship between claims and operation, and persistence. |
| Repeated rebuilding plans | Medium, frozen C, potentially B | Implementation, effectiveness, acknowledgment of failure and revision of ineffective measures. |
| Strong sustainability language | All regimes | Independently measured correspondence between claims and operation over time. |
| Misreported removals | A, fabricating C, potentially other regimes | Source of discrepancy, documented mechanism, correction following discovery and evidence distinguishing error from deliberate misreporting. |


### Low entropy

Healthy is its normal state. Distress is reported early; the record changes promptly; reference points move only with new science, in either direction; remediation follows, and units recover where the damage is reversible (recovery supports a healthy reading, but its absence does not count against one where outside damage is irreversible). Permeability is high in both directions and the record can represent failure. When a low-entropy sector fails, for example from an outside shock, it fails in plain view: its record tracks its own collapse as it happens. Divergence between container and record stays small and short throughout. This is the case that makes the scheme falsifiable: if the data show it, the scheme must report it. Low entropy shows itself quickly once it meets credible inconvenient evidence, by correcting effectively; a short period of apparent alignment is not enough. The response window is defined operationally before confirmatory use (in Sound, the next two decision cycles after a dated deterioration signal). Four safeguards: the clock begins with a dated, credible warning available to the decision-making body; correction must be operationally effective, not merely announced; a justified alternative to the scientific recommendation can qualify as correction; and a record ending before the two decision cycles have elapsed is censored, not counted as failure, which is distinct from a body that never met a qualifying warning and so remains untested; a record with no credible inconvenient evidence is untested, which is distinct from a failure to correct. A body that only looks low-entropy because its reporting is falsified is looked for through disagreement between independent channels. Such disagreement triggers investigation but does not by itself establish falsification, since measurement error, incompatible scope and legitimate scientific revision remain possible explanations; only independently established falsification supports the reading of high entropy in disguise, compatible with fabricating Type C or Type A, the two separated by the story told and the path taken. Unexplained disagreement alone establishes neither fraud nor a regime.

### Medium entropy

Healing: distress acknowledged; an anchor used openly as a bridge and withdrawn as recovery proceeds; divergence closing over time. Collapsing honestly: failure acknowledged and remediation attempted, but too little or too late; divergence small, outcome poor. Drift toward high entropy ("talk without action"): plans, reviews and consultations multiply while the operation does not change (low π_down despite a responsive-looking record). Long discussion without change points to high rather than medium entropy, because a growing gap between stated intent and operation is growing divergence. Medium entropy's defining trait is acknowledging distress and responding; a pessimistic lean in its predictions (later revisions finding the container healthier than first reported) is a registered hypothesis, not a defining observation, and a medium-entropy body without it is not thereby reclassified.

### Type A (aligned, self-accurate, closed)

No healthy version. The record reports depletion accurately and the operation continues to extract: little or no divergence between record and container, yet the container fails. Honest reporting alone is therefore never read as health: what separates medium entropy from Type A is whether honesty leads to remediation, and unwillingness or an openly accepted trade-off is distinguished from an inability to remediate effectively. How Type A handles unwelcome advice depends on whether it is bound. Where it is free to set limits as it chooses, it sets them openly above the advice, and its record shows no flattering revisions and no goalpost movement. Where regulation binds it to the advice, it captures the advisers and changes the advice or the reference points directly: targeted changes that coincide with changes in the advisory body's membership, funding or remit. Where it is free, Type A is easier to spot than Type C because nothing is hidden; where it is bound, its concealment is deliberate and aimed outward. Abruptness and capture-linked timing are supporting evidence, not a discriminator: a strategic Type A could capture advisers gradually, and a fabricating Type C could change abruptly after a crisis or legal reform. The main discriminators are the story told and the documented path, and documented capture establishes behaviour, not internal self-accuracy (ruled December 24).

### Type B (fully aligned, fully self-deceiving, reports its acts honestly)

No healthy version. Raw observations (catch, surveys, enrolment, finances) are reported honestly, and revised only as honest science revises (legitimate revision is permitted), but interpreted with persistent optimism: forecasts and assumptions miss in the same direction year after year, and the shortfall grows without protective rewriting of past data. The self-deception lives in the conclusions, not the numbers. Type B is the easiest high-entropy regime to spot, because its errors are visible in its own honest record.

### Type C (self-deceptive, entropic core, negentropic official layer, firewall between)

### "No healthy version" is a theoretical characterisation of the high-entropy regimes; it is never used to override contrary empirical observations.

No healthy version, but two stages. Frozen: the official layer stops updating; standards, limits and reference points stay fixed while the container declines; reports become routine; divergence grows steadily, ending in drift collapse. Fabricating: the official layer is actively rewritten: goalposts moved down as the container falls, rebuilding deadlines extended, failure redefined; divergence large and hidden, ending in shock collapse. A fabricating reading requires evidence of protective distortion beyond ordinary assessment revision. Frozen and fabricating are registered as separate signatures and may then be grouped under Type C. The movement from frozen toward fabricating is a directional hypothesis, not a required sequence.

## 5. Further patterns

-   Decline-associated measurement withdrawal: assessment or reporting stops as a unit declines, so it becomes data-poor exactly where the distress is (informative missingness). It may reflect funding withdrawal, changed assessment priorities, administrative failure or deliberate omission; deliberateness requires registered markers beyond the timing, and without them the cause is reported as unknown (data limitation kind 2, accidental or deliberate undetermined).

-   Displacement: a unit is closed or restricted and effort moves to neighbouring units, which then decline (serial depletion). The record shows one problem handled while the extraction has moved. Visible only across units, so it is read at the level of the body.

-   Displacement under binding advice: a legal duty to follow the advice strengthens the passage from advice to decision only. Divergence may move upstream (more permissive advice), downstream (compliant decisions failing to constrain the operation) or laterally (extraction moving to other units). Measuring divergence in those routes is not evidence that binding displaced it there: displacement needs its own registered comparison (before and after binding, or binding against advisory), and a displacement finding never rescues a failed upstream-drift hypothesis.

-   Justified departure: a body departs from advice for documented scientific or practical reasons, with a specified alternative open to scrutiny, and responds if the alternative fails. Compatible with low or medium entropy; without this case every departure would read as entropy.

-   Changes in revision behaviour: a persistent within-body change in the direction of comparable revisions is a candidate change in reporting behaviour, compatible with drift toward high entropy only where it coincides with rising divergence, weaker correction and independently observed protective changes. Retrospective revisions of past estimates are distinguished from forecasts scored against outcomes; later estimates are not automatically ground truth; a change of direction alone does not date a transition, and no prior toward any regime resolves an ambiguous reading.

-   Two containers diverging: an anchor (subsidy, rescue funding, protected allocation) keeps one container upright, such as a fleet or an institution's finances, while another it depends on collapses, such as the stock or the educational operation. The anchor holds the wrong container. Continued extraction while the container is depleted is an anchoring signature; demonstrating the anchor itself needs its own evidence of the sustaining mechanism.

-   Precautionary or political closure: a closure while the container is still above its floor. It may be healthy precaution (a low- or medium-entropy signature when followed by stability or recovery) or a reallocation; it is classified by the container state and what follows, never by the body's stated reason alone.

-   Recovery after collapse: honest reporting and real remediation after the fall (a reset). Its presence is evidence that the scheme can record more than collapse.

## 6. Telling neighbours apart

## Several distinctions below turn on whether decision-makers sincerely believe an interpretation or knowingly accept a trade-off, which routine records do not show. Every reading therefore separates documented statements, observable actions and inferred states. Where two regimes would produce the same records under the available measures, the result is reported as not identifiable from the available evidence; that is a valid finding, never a gap to be filled with the most plausible label.

-   Type A versus medium entropy, collapsing honestly: both report accurately. Medium entropy remediates (π_down \> 0, removals or spending move as the record requires); Type A does not.

-   Type B versus Type C: both are optimistic. Type B's errors lie in forecasts and interpretation; its revisions of past data are legitimate scientific revisions, in either direction as the science requires. Type C shows systematic protective rewriting (goalposts lowered, estimates revised in the protective direction without adequate scientific explanation) or freezes its standards while the container moves. The story told about a low threshold is evidence, read under the partial-identification safeguards: presented as safe, compatible with Type C; set openly as an accepted trade-off, compatible with Type A; set in the stated belief that the science shows it safe, compatible with Type B. An official statement cannot by itself establish sincere belief. Limitation: where forecasts are not measured directly, Type B often cannot be told from Type C, and openly recorded contradictions can also come from mistakes, different meanings of compliance or strategy.

-   Type A bound versus Type C fabricating: both move reference points or advice in the flattering direction. Type A's changes tend to coincide with changes in the advisory body's membership, funding or remit and may be abrupt; Type C's tend to arrive as gradual, cumulative drift, each step defensible on its own, following documented pressure for leniency. Timing supports the distinction but does not decide it: the main discriminators are the story told (Type C's claims grow louder as divergence grows) and the documented path, and documented capture establishes behaviour, not self-accuracy.

-   Type C frozen versus fabricating: frozen shows no updating of standards; fabricating shows updating in the flattering direction.

-   Low entropy versus medium entropy, healing: both recover. Low entropy reports promptly and needs anchors briefly or not at all; medium entropy shows an acknowledged anchor and a longer lag that shortens over time.

-   Medium entropy drifting versus high entropy: drift shows a responsive record with an unresponsive operation that is still discussed openly as a problem; high entropy shows the record itself protected (structural silence, revision, frozen standards).

## 7. Safeguards against post-hoc reading

-   Every classification uses the registered signatures above, applied blind, before the outcome data are opened. A body whose records fit no case, or fit two, is reported as ambiguous, never assigned.

-   The scheme can find health. Low entropy, medium entropy healing and recovery after collapse are registered outcomes with their own signatures; if the data show them, they are reported as found.

-   Trackers are scored on Youden's J (hit rate minus false-alarm rate), so a theory that called every unit doomed would score zero. Whatever the regime of a sector, RICD passes only by telling units apart.

-   Intent is never inferred. The key measures what a layer does to the signal; whether a silence is designed or habitual is reported as unknown unless registered markers of deliberateness are present.

-   Each data gap is classified first, as kind 1 (reported, but not through the channel used), kind 2 (not reported when it should be, accidentally or deliberately) or kind 3 (impossible to measure), and the kind is carried beside every reading that depends on it.

-   Failure to find divergence is not evidence of equivalence unless the estimate is precise enough to show it.

-   Missing evidence is not evidence that a regime signature is absent.

-   Regime readings may be partial, mixed or non-identifiable, and are reported as such.

-   Reclassification rules are never used to rescue a failed registered directional hypothesis: a precise result in the opposite direction counts against the hypothesis.

-   Tracker performance, divergence hypotheses and regime hypotheses each keep their own success and failure criteria, so separating the tracker from regime classification never makes RICD's regime claims immune to disconfirmation.

-   Findings about observable behaviour (for example, a systematic understatement of depletion in the record) are reported at their own strength, separately from any regime reading drawn from them.

## 8. Registered expectation for future designs

Official records that understate distress are expected to recur across RICD's tests: closures undercounted, failure defined narrowly, goalposts moved, records unable to represent collapse. Where a sector's official record diverges from its container state in this way, that divergence is a clue, to be tested and never assumed, that the sector may be compatible with the high-entropy Type C regime: an entropic operation behind a negentropic official layer, separated by a firewall. The general design rule: every tracker distinguishes the state of the container from the official representation of that state wherever the distinction is empirically meaningful; outcome definitions are justified independently of the institutional incentives being investigated, and the degree of measurement independence is disclosed; where independent outcome ascertainment is impossible, that limitation is carried into the interpretation. The official record is kept as an object of measurement in its own right, with a registered divergence test between the two. Many bureaucracies are expected to show firewall signatures, because a thick administrative layer often separates the public story from the operation; the test is permeability, so a bureaucracy with membrane signatures counts against the expectation.

## Appendix: candidate sectors for future study

Hypotheses chosen for what their records would let a tracker see; none is a verdict. Each would enter a future tracker only as the starting hypothesis for channel choice. They are never used as established regime labels to calibrate likelihoods for probabilistic regime typing without independent empirical validation.

-   Low entropy: commercial aviation safety (non-punitive incident reporting; independent accident investigation boards whose findings change practice); Dutch flood management (standards reassessed continuously and raised as risk understanding improves).

-   Medium entropy, healing: the phase-out of ozone-depleting substances (damage acknowledged, remediation agreed, recovery measurable); sulphur emissions and acid deposition in Europe and North America.

-   Medium entropy, collapsing honestly: rural hospitals (closures counted openly by independent trackers); local newspapers (decline reported and discussed at length, and a useful case for watching talk without action).

-   Type A: groundwater mining from fossil aquifers, such as parts of the High Plains aquifer (depletion measured and published; extraction continuing as accepted, planned drawdown).

-   Type B: public pension systems that report assets and liabilities honestly while assuming investment returns that fall short in the same direction year after year.

-   Fisheries: Type C, the registered hypothesis for RICD-Sound (records that cannot represent closure as a class; formal closure rare and political; limits that may be set low and presented as safe), to be tested by the divergence test. Higher education: Type B or Type C, to be distinguished by a divergence test (RICD-Tell: measured anchoring strain; closures concentrated among institutions that stopped reporting).
