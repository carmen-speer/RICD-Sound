# Instructions for any Claude session working on RICD-Sound

Read this before touching any file in this repository.

## Blindness to measurement values (hard rule)

Sound's tests are registered before any outcome is looked up, so the people and agents who make discretionary decisions (crosswalk classifications, eligibility, thresholds, source and channel choices) must not see stock, catch, survey, advice, limit or outcome values.

1. **No web search for source checks.** Never use a search engine to check a stock, an assessment, a management unit or any other source for this repository. Why: search results return raw snippets that cannot be filtered, and on December 12, 2026 a crosswalk source check run through web search exposed numeric values for 11 stocks mid-review.
2. **Page fetches only, through a buffer.** Source checks use page fetches with an explicit instruction to return structural content only (boundaries,
