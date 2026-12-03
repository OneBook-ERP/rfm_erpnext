# RFM Overview

RFM scores each customer on three behaviours from transaction history: Recency (how long ago they last bought), Frequency (how often they buy) and Monetary (how much they spend). Scores are usually 1-5 by quintile, and the combination maps to a segment with a recommended action.

## Inputs

| Field | Used for |
|---|---|
| Customer ID | grouping |
| Transaction date | Recency = days since last purchase |
| Order ID or count | Frequency = orders in the window |
| Amount | Monetary = total or average spend |

Optional: channel, product category, returns (net them out of Monetary), analysis window (12-24 months typical).

## Segments and actions

| Segment | R / F / M profile | Action |
|---|---|---|
| Champions | R5, F5, M5 | Reward, early access, referrals. Do not discount. |
| Loyal | R4+, F4+ | Upsell, loyalty programme, cross-sell. |
| Potential loyalists | R4+, F2-3 | Second-purchase nudge or membership offer. |
| New customers | R5, F1 | Welcome series, second-order incentive. |
| Promising | R3-4, F1, low M | Educate, product story. |
| Need attention | R3, F3, M3 | Limited-time offer, personalised recommendation. |
| At risk | R<=2, F4+, M4+ | Win-back now, personal call or offer. |
| Cannot lose them | R1, F5, M5 | Account-manager outreach. |
| Hibernating | R<=2, F<=2 | Low-cost reactivation, then stop spending. |
| Lost | R1, F1, M1 | Last attempt or suppress. |

## Where it fits

RFM suits repeat, non-contractual buying: e-commerce and D2C, retail and grocery, restaurants, banking and insurance, telecom, apps and gaming, travel, B2B distribution, pharmacy, ed-tech. It is a weak fit for one-off purchases and contract subscriptions.

## Caveats

- Recency cut-offs depend on the industry. Set bands per business instead of generic quintiles.
- Net returns and cancellations out of Monetary.
- RFM is descriptive. For lifetime value or churn probability, add a model such as BG/NBD.
