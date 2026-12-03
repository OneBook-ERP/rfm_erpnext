# Fit-Gap and Decisions

## Decisions

| Topic | Decision |
|---|---|
| Business models | D2C and B2B through two presets on one engine: D2C uses quantile scoring over 365 days, B2B uses thresholds over 730 days. |
| Transaction source | One source per profile, default `Sales Invoice`. Summing sources double counts because a Sales Order becomes a Delivery Note and then an invoice. |
| Roll-up | Deferred. Slice by `Customer Group` and `Territory`. Results key on a generic entity so roll-up can be added later without a migration. |
| Monetary | Net sales by default. Margin optional, with a coverage check on `incoming_rate`. |
| Host | Any ERPNext site. Standard doctypes only, no dependency on Propel customisations. |
| Versions | v16 first. Use stable APIs so a v15 branch stays cheap. |
| UI | Vue 3 and Frappe UI inside a desk Page. Backend exposed through whitelisted methods. |
| Test data | Synthetic personas only until approval to test with customer data. |

## Fit per PRD input

| # | Input | Fit | Gap |
|---|---|---|---|
| 1 | Source scope | Partial | Selector and default exclusions are new. |
| 2 | Lookback | Partial | Settings are new. |
| 3 | Recency event | Partial | Date field choice per source. |
| 4 | Frequency rule | Fit | Implemented in the engine. |
| 5 | Monetary basis | Partial | Margin needs `incoming_rate`. |
| 6 | Returns | Fit | Three modes implemented in the engine. |
| 7 | Scoring method | Fit | Quantile and threshold implemented. Settings doctype is new. |
| 8 | Roll-up | Gap | Deferred by decision. |
| 9 | Segment matrix | Fit | Rules and priority implemented. Doctype is new. |
| 10 | Cold start | Fit | Implemented in the engine. |
| 11 | Cadence and history | Gap | Snapshot doctypes and scheduler job are new. |
| 12 | Action routing | Gap | Phase 2. |

## Findings from the engine

- A lookback of 365 days makes R=1 unreachable under the standard recency bands, so "Cannot Lose Them" can never occur. The B2B preset uses 730 days.
- Quantile segments depend on the population. A customer near a boundary can land in the neighbouring segment when the population changes. Threshold scoring is stable.
- Cold-start customers still take part in quantile ranking. Only their segment is overridden.
- Customers with only returns in the window are not evaluated.
- Customers whose last order leaves the lookback window drop out of the next run instead of moving to a lapsed segment, so their slip is invisible in migration views. Open decision: carry them forward as a lapsed segment (for example `Lost`).
- `Cannot Lose Them` ranks below `At Risk` in health order, so a move from one to the other reads as a slip.

## Risks

- Real invoice volume is unknown, so the compute location (SQL or background job) is undecided.
- B2B monetary bands are in company currency and need tuning per site.
- Margin accuracy depends on how complete `incoming_rate` is.
