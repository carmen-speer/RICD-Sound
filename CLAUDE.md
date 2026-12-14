# Instructions for any Claude session working on RICD-Sound

Read this before touching any file in this repository.

## Blindness to measurement values (hard rule)

Sound's tests are registered before any outcome is looked up, so the people and agents who make discretionary decisions (crosswalk classifications, eligibility, thresholds, source and channel choices) must not see stock, catch, survey, advice, limit or outcome values.

1. **No web search for source checks.** Never use a search engine to check a stock, an assessment, a management unit or any other source for this repository. Why: search results return raw snippets that cannot be filtered, and on December 12, 2026 a crosswalk source check run through web search exposed numeric values for 11 stocks mid-review.
2. **Page fetches only, through a buffer.** Source checks use page fetches with an explicit instruction to return structural content only (boundaries, unit definitions, management arrangements, dates) and no numbers. The fetching is done by a separate agent that returns answers in a fixed structural format, so the session making the decision never sees a source page. Why: even a careful fetch can leak a number through a summary, and the decision-maker has to stay blind.
3. **Exposure excludes the reviewer.** Anyone, human or AI, who sees a value for a stock is excluded from discretionary decisions on that stock until independent adjudication. Every exposure is logged beside the affected records (URL, stock, kind of value), never deleted. Why: this is the channel-selection protocol's rule (§6); a decision made after exposure cannot be presented as blind.
4. **Metadata only for screening.** Use labels, years, counts and presence flags; never read measurement cells, `tsvalue` or `adviceSentence`. Why: the field-check and protocol specifications allow only these fields before registration.
5. **Calibration exception (declared December 14, 2026).** A threshold may be calibrated from ordinary reporting noise before registration by a script that reads measurement values, only when all three hold: its outputs are pooled statistics across stocks (no stock-level or year-level value is written, printed or committed); it reads no outcome data (closures, moratoria, collapse); and no person or agent sees a stock-level value. Every such run is listed in the protocol. Runs so far: field check 5 (catch and limit noise by region, from the archived RAM releases; run twice on December 14, the second adding the measure with each assessment pair's constant level shift removed, because a change of definition between assessments is not reporting noise) and two blind-agent checks of NOAA Stock SMART on December 13, 2026 (dated assessment counts and catch-revision noise, values held in program memory only). Why: a threshold set from the domain's own noise is more accurate than a round number, and declaring the exception before outcomes keeps the registration open to inspection; pooled noise statistics expose no stock's values to any decision-maker.

## Data limitations

Every data gap is classified as one of three kinds, carried as metadata beside its reason code: (1) reported, but not through the channel used; (2) not reported when it should be, accidentally or deliberately; (3) impossible to measure. Never force a channel to work where the data does not support it; report plainly which kind is responsible. Why: the three kinds look identical in the mathematics but have different remedies, and the distinction is lost unless it is recorded.

## Changes to this repository

Confirm the specific plan before any edit to a public file (README, reports, protocols). Never wait on a running workflow with sleep, polling or timers; schedule checks instead. Why: waiting blocks the conversation and spends paid usage.
