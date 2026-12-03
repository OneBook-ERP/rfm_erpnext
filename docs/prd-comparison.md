# Generic RFM vs Product Requirements

## Shared

- Inputs: customer, date, order count, amount (PRD FR-1 items 1-5).
- 1-5 quintile scoring (FR-1 #7, FR-2).
- Segment names: Champions, Loyal, Potential Loyalists, New, At Risk, Cannot Lose Them, Hibernating.
- Segment-to-action mapping (FR-4).
- Net returns out of Monetary (FR-1 #6).
- New-customer handling (FR-1 #10).
- Segment trend over time (FR-2, FR-3).
- Per-business cut-offs (FR-1 #7).
- RFM is rule-based, not predictive.
- Suppression of cold segments (FR-4).

## Added by the requirements

- 12 configurable inputs instead of one fixed method.
- Entity roll-up for B2B branches, groups and territories.
- Point-in-time snapshots and an audit trail.
- Deterministic segment priority when rules overlap.
- Closed loop: owned tasks with SLAs, reason codes, effectiveness against unworked peers, rule tuning.
- Personas and ownership per role.
- Phasing (config and visuals, action queue, measurement) and success metrics.
- Visual workspace requirements.
- Explicit exclusions: campaign orchestration, ML churn models.

## Not in the requirements

- Industry and tool survey beyond D2C and B2B.
- Statement of when RFM is a poor fit.
- Score profiles per segment (the PRD leaves these configurable).
- Promising, Need Attention and Lost as separate segments (PRD merges Hibernating and Lost).
- Predictive extension (BG/NBD).

## Notes

- The PRD allows collapsing same-day orders into one purchase event; generic RFM counts every order.
- Neither gives default recency cut-offs per industry. Configurability handles this.
