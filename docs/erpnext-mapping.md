# ERPNext Mapping

Maps the 12 configurable RFM inputs from the product requirements to ERPNext doctypes. Field names assume ERPNext v14/v15 and have not been checked against this bench. "New" means this app must add it.

| # | Input | ERPNext doctype and fields | Existing or new |
|---|---|---|---|
| 1 | Source transaction scope | `Sales Invoice` with `docstatus = 1`, `is_return = 0`, `company`, `is_pos`; alternatives `Sales Order`, `Delivery Note`; exclude `is_internal_customer = 1` | Fields exist; scope selector is new |
| 2 | Lookback window | `Sales Invoice.posting_date`; `Fiscal Year` for fiscal option | New settings: `lookback_days`, `as_of_date_mode`, `fiscal_year` |
| 3 | Recency definition | `as_of_date - MAX(date)`; date from `Sales Invoice.posting_date`, `Sales Order.transaction_date` or `Delivery Note.posting_date` | New setting: `recency_event` |
| 4 | Frequency rule | `COUNT(DISTINCT name)` or `COUNT(DISTINCT posting_date)` to collapse same-day invoices | New setting: `frequency_mode` |
| 5 | Monetary basis | `base_net_total`, `base_grand_total`; margin from `Sales Invoice Item.base_net_amount - incoming_rate * stock_qty` | New setting: `monetary_basis` |
| 6 | Returns and credit notes | `Sales Invoice` with `is_return = 1`, `return_against`, negative `base_net_total`; cancellations `docstatus = 2` | New setting: `returns_mode` |
| 7 | Scoring method | None | New: `scoring_method`; child table `RFM Threshold` (`metric`, `score`, `min_value`, `max_value`) |
| 8 | Entity roll-up grain | `Customer.customer_group`, `territory`, `account_manager`; `Sales Team` child table | Custom field `parent_customer` (Link Customer); setting `rollup_level` |
| 9 | Segment rule matrix | None | New: `RFM Segment` (`segment_name`, `priority`, `color`); child `RFM Segment Rule` (`r_min`..`m_max`) |
| 10 | Cold-start rule | `Customer.creation`; first invoice date | New settings: `min_orders`, `min_spend`, `new_customer_max_days` |
| 11 | Cadence and history | `scheduler_events` in `hooks.py` | New: `frequency` setting; `RFM Run` and `RFM Snapshot` doctypes |
| 12 | Action and routing policy | `ToDo`, `Assignment Rule`, `Customer.account_manager`, `Sales Team` | New: child table on `RFM Segment` (`action_type`, `owner_role`, `sla_days`, `priority`, `template`) |

## Outputs, actions and feedback loop

| Requirement | Mapping |
|---|---|
| R/F/M values, scores, segment, movement | `RFM Snapshot` (`recency_days`, `frequency`, `monetary`, `r_score`, `f_score`, `m_score`, `segment`, `previous_segment`, `movement`, `computed_on`); optional read-only `rfm_segment` custom field on `Customer` |
| Follow-up tasks | `RFM Action` (`customer`, `segment`, `snapshot`, `assigned_to`, `due_date`, `status`), optionally linked to `ToDo` |
| Outcome reason codes | `RFM Outcome Reason` master; `outcome` and `reason` on `RFM Action` |
| Win-back tracking | Next qualifying `Sales Invoice.posting_date` after `RFM Action.completed_on`, compared to unworked peers |
| Suppression | `exclude_from_queue` on `RFM Segment` |
| Permissions | Roles plus `User Permission` on `Territory`, `Customer Group`, `Customer` |
| Visual workspace | `Workspace`, `Number Card`, `Dashboard Chart` or a custom page |

## Open decisions

- Parent customer: standard Customer has no parent-account field, so B2B branch roll-up needs a custom field or mapping doctype.
- Margin depends on `incoming_rate` being stored on invoice items.
- POS: decide whether `POS Invoice` or consolidated `Sales Invoice` counts, to avoid double counting.
- Always use `base_*` fields and filter by `company`.
