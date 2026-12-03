# RFM Analysis for ERPNext: Customer Segmentation, Churn Alerts and Win-Back

**RFM Intelligence** is a free, open-source customer analysis app for ERPNext and Frappe. It scores every customer on Recency, Frequency and Monetary value (RFM analysis), places them in segments such as Champions, Loyal Customers, At Risk and Cannot Lose Them, and shows the result in a visual workspace and on the standard ERPNext Customer list and form. It is built to stop silent customer drop-off: you see who is slipping away while there is still time to win them back.

It runs on any ERPNext site, reads only standard doctypes (Sales Invoice, Customer), and needs no data export, spreadsheet or BI tool.

![RFM analysis workspace for ERPNext: segments, RFM grid, migration and customer drill-down](docs/images/rfm-workspace-tour.gif)

[Watch the same tour as an MP4](docs/images/rfm-workspace-tour.mp4)

## Why RFM analysis in ERPNext

Most ERPNext sites already hold everything needed to understand repeat buying, but the standard reports answer "what did we sell" and not "who stopped buying". RFM analysis answers the second question with three numbers per customer taken straight from submitted Sales Invoices.

- **Recency**: days since the customer last bought.
- **Frequency**: how many orders they placed in the window.
- **Monetary**: how much they spent in the window, net of returns.

Each number becomes a 1 to 5 score, the three scores form a code such as `255`, and the code maps to a segment with a recommended action. A customer who bought often and spent a lot but has gone quiet (R2, F5, M5) is exactly the one a sales team wants to call this week.

## Features

- **Configurable RFM scoring.** Choose quantile scoring (equal-sized score groups) or threshold scoring (your own cut-offs per metric). Set the lookback window, frequency rule, returns handling, minimum orders and minimum spend per profile.
- **D2C and B2B presets.** The D2C preset uses a 365-day window with quintile scores. The B2B preset uses a 730-day window with fixed thresholds that suit slower, higher-value buying cycles.
- **Editable segment rules.** Seven default segments with priority and health rank, fully editable as a child table. When rules overlap, the lowest priority number wins, so a customer is never in two segments.
- **Visual RFM workspace.** A Vue 3 and Frappe UI page with KPI cards, customers by segment, revenue by segment, an RFM grid, a recency by frequency heatmap, a segment migration matrix and a filterable customer table.
- **The RFM grid.** A 5 by 5 recency and frequency map where each cell is named and coloured by its most common segment, with customer count and revenue. Click a cell to filter the customer table.
- **Segment migration.** Every run records the previous segment and a movement label: new entry, unchanged, upgraded or slipped. See who moved from Loyal to At Risk since the last run.
- **Lost customers reported once.** A customer seen in the last run who has no sale in the window is reported as Lost one time, then dropped, so churn is visible instead of silently disappearing.
- **RFM on the Customer list and form.** An RFM Segment column and standard filter on the Customer list, a coloured status badge, and a banner on the Customer form with scores, last order, orders, spend and the recommended action.
- **Follow-up actions.** Create a ToDo for the customer's segment action from the form, or for many selected customers from the list. At Risk and Cannot Lose Them get a High priority ToDo due in 2 days, other segments in 7. Duplicate open follow-ups are never created.
- **Point-in-time history.** Each run is stored as an RFM Run with one RFM Snapshot per customer, so you can compare any two dates.
- **Safe by default.** Only submitted invoices, only the profile's company, internal customers excluded, credit notes netted out. One source per profile avoids double counting.

## Screenshots

### RFM grid: who is where, at a glance

![RFM grid for ERPNext showing recency and frequency cells named by segment](docs/images/rfm-grid.png)

### Heatmaps: score pairs and segment migration

![Recency by frequency heatmap and segment migration matrix](docs/images/rfm-heatmaps.png)

### Customer drill-down with movement

![ERPNext customer table with RFM segment, previous segment, RFM code, last order, orders and spend](docs/images/rfm-customer-table.png)

### RFM segment on the ERPNext Customer list

Filter the standard Customer list by RFM Segment, see the status badge, and create follow-ups for the selected customers.

![ERPNext Customer list filtered by RFM segment At Risk](docs/images/erpnext-customer-list-rfm-segment.png)

### RFM banner and follow-up action on the Customer form

![ERPNext Customer form with RFM segment, scores, spend and recommended action](docs/images/erpnext-customer-form-rfm-banner.png)

## RFM segments and what to do about them

| Segment | Typical profile | Recommended action |
|---|---|---|
| Champions | Bought recently, often, and spend the most | Reward, ask for a referral, do not discount |
| Loyal Customers | Buy often and recently | Upsell, cross-sell, loyalty programme |
| Potential Loyalists | Recent, a few orders so far | Nudge a repeat purchase or offer membership |
| New Customers | Very recent, first order | Welcome message and a second-order incentive |
| At Risk | Used to buy often and a lot, now quiet | Win-back now with a personal call or offer |
| Cannot Lose Them | Your best customers by value, gone longest | Account manager reaches out personally this week |
| Hibernating | Low recent activity and low spend | Low-cost reactivation, then stop spending on them |
| Lost | Seen last run, no sale in the window | One last attempt, then suppress |

Segment names, score ranges, priority and health rank are all editable per RFM Profile.

## Installation

Install on a Frappe bench that already has ERPNext (Frappe and ERPNext version 16 are the development target).

```bash
cd $PATH_TO_YOUR_BENCH
bench get-app https://github.com/OneBook-ERP/rfm_erpnext --branch develop
bench --site your-site.local install-app rfm_erpnext
bench --site your-site.local migrate
```

Installing adds two read-only fields to Customer (`rfm_segment` and `rfm_code`) and a small script on the Customer list and form. No ERPNext core file is modified.

## Quick start

1. Open **RFM Profile** in the desk and create a profile for your company, or create one from a preset in the bench console: `from rfm_erpnext.runner.presets import create_profile; create_profile("Retail", "My Company", "D2C")` (use `"B2B"` for distribution and wholesale).
2. Open the **RFM Workspace** page and choose the profile, then press **Run now** (this needs a running background worker), or run it from the console with `rfm_erpnext.runner.run.execute_profile`.
3. Explore the workspace, then open **Customer** and filter by **RFM Segment**.
4. Open a customer in At Risk, use the **RFM** menu, and create a follow-up.

Run again on a later date to see segment migration and Lost customers.

## Try it with demo data

On a development site you can load synthetic customers with realistic names, item-level invoices and two runs, so every chart has data. This writes data, so it needs an explicit confirmation and should never be used on a production site.

```bash
bench --site your-site.local execute rfm_erpnext.demo.seed_demo_data --kwargs '{"confirm": True}'
```

## How the scoring works

- **Window.** Invoices from `as_of - lookback_days` to `as_of`, inclusive.
- **Recency** is inverted, so fewer days since the last order gives a higher score.
- **Quantile scoring** gives each customer a percentile in the population, with ties sharing a score.
- **Threshold scoring** uses explicit bands per metric and fails loudly if bands overlap or leave a gap.
- **Cold start.** Customers below the minimum orders or minimum spend are still scored but are assigned the cold-start segment (New Customers by default) instead of a rule-based segment.
- **Returns.** Credit notes can reduce monetary value, reduce both monetary value and frequency, or be tracked separately.

The scoring engine is plain Python with no Frappe imports, so it is fast to test and easy to read. See [docs/rfm-overview.md](docs/rfm-overview.md) for RFM basics and [docs/erpnext-mapping.md](docs/erpnext-mapping.md) for how each input maps to ERPNext doctypes.

## Who this is for

- **E-commerce, D2C and retail teams on ERPNext** who want repeat-purchase and retention analysis without exporting to a spreadsheet.
- **B2B distributors and wholesalers** who need to see which accounts have stopped ordering before the account goes cold.
- **Sales and customer success managers** who need a daily list of customers to call.
- **ERPNext implementers and partners** who want a configurable customer segmentation module to offer clients.

RFM works for repeat, non-contractual buying: retail, food and grocery, pharmacy, distribution, B2B supply, services with repeat visits, education and subscriptions billed by invoice. It is a weak fit for one-off purchases such as a single large project sale.

## FAQ

### What is RFM analysis in ERPNext?

RFM analysis ranks customers by how recently they bought, how often they buy and how much they spend. This app calculates those three values from submitted Sales Invoices and turns them into segments and recommended actions inside ERPNext.

### Does ERPNext have built-in customer segmentation or RFM?

ERPNext has Customer Groups and sales reports, but no RFM scoring, segment migration or churn view. This app adds them as a separate installable app and does not modify ERPNext core.

### How do I find customers who are about to churn in ERPNext?

Look at the At Risk and Cannot Lose Them segments in the RFM Workspace or filter the Customer list by RFM Segment. These are customers with strong past frequency and value whose recency has dropped. Customers who then leave the window entirely are reported once as Lost.

### Can I set my own RFM score thresholds?

Yes. Use threshold scoring with your own bands for recency, frequency and monetary value, or quantile scoring with a configurable number of score levels (5 by default). The D2C and B2B presets are only starting points.

### Which ERPNext data does it use?

Submitted Sales Invoices (including credit notes) for the profile's company, and the Customer record. It uses base-currency net or grand totals, so multi-currency sites are handled consistently.

### Does it send emails or run campaigns?

No. It tells you who to contact and creates a ToDo with the recommended action. Campaign sending and machine-learning churn prediction are out of scope.

### Is it free?

Yes, it is open source under the MIT licence.

## Roadmap

Built now: configurable scoring, segments, runs and snapshots, the visual workspace, RFM on the Customer list and form, and ToDo follow-ups.

Planned:

- A scheduled run cadence (daily or weekly).
- An action queue with owners, SLAs, outcome reason codes and suppression rules.
- Win-back measurement against customers who were not worked.
- Rule tuning suggestions based on outcomes.
- Parent customer roll-up for B2B branches and groups.
- Optional margin-based monetary value with a coverage check.

## Documentation

- [RFM overview](docs/rfm-overview.md)
- [Mapping to ERPNext doctypes](docs/erpnext-mapping.md)
- [Fit-gap and design decisions](docs/fit-gap.md)
- [Generic RFM compared with the product requirements](docs/prd-comparison.md)

## Development

The scoring engine, the Frappe layer and the page are covered by tests: Python unit tests, Frappe integration tests that run against a real site, and Node tests for the page's data helpers.

```bash
# unit tests (engine)
python -m pytest rfm_erpnext/tests --ignore=rfm_erpnext/tests/integration

# integration tests (needs a site with ERPNext)
bench --site your-site.local run-tests --app rfm_erpnext

# page helpers
node --test rfm_erpnext/tests/js/rfm_data.test.mjs
```

This app uses `pre-commit` for formatting and linting with ruff, eslint, prettier and pyupgrade.

```bash
cd apps/rfm_erpnext
pre-commit install
```

Pull requests are welcome. CI installs the app and runs the tests on every push to `develop`, and runs Frappe Semgrep rules and pip-audit on pull requests.

## Keywords

ERPNext RFM analysis, ERPNext customer analysis, ERPNext customer segmentation, ERPNext customer retention, ERPNext churn analysis, ERPNext customer analytics dashboard, Frappe app for RFM, RFM segmentation open source, repeat customer analysis, customer win-back for ERPNext.

## License

MIT
