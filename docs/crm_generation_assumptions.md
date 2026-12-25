# How the synthetic CRM data is made

**Everything in the CRM tables is invented.** Olist publishes no campaigns, support tickets or seller deals. `crm/generate.py` creates them around real Olist keys, so that they join to the real orders. Any pattern in them comes from the assumptions below, not from Olist.

Only three things are real: the customers, sellers and orders that the data refers to, their purchase dates, and so whether a campaign touch was followed by a purchase.

`make crm` writes six files to `data/crm/` and loads them into `raw`. The random seed is fixed: the same Olist data always gives the same files. "Today" is 3 September 2018, the last purchase that counts as revenue.

The rates are my own round figures, chosen to look plausible. None comes from a study or from Olist. The same values are at the top of `crm/generate.py`; change both together.

## Accounts: 3,095, one per seller

| Column | Rule |
|---|---|
| `tier` | From the seller's real revenue over the last 90 days: gold from BRL 5,000, silver from BRL 1,000, bronze below. New accounts start as bronze |
| `status` | Active with a sale in the last 180 days, otherwise inactive |
| `onboarding_date` | 5 to 60 days before the seller's first order |
| `account_manager` | One of six invented names, at random. Each month, 2% of accounts move to another manager |
| `updated_at` | Day of the last change to the tier, the status or the manager. The onboarding date if nothing has changed |

Accounts are reviewed once a month, on the day of the month's last sale, starting the month after they opened. A sale made that same day already falls under the new version. A month without a sale changes nothing.

`make build` loads the accounts as they are at the end. `make replay` loads them as they were at the end of each month, which gives 10,306 versions. 620 accounts had more than one manager.

## Contacts: 96,096, one per customer

| Acquisition channel | Share of contacts | Accept marketing |
|---|---|---|
| Organic search | 34% | 50% |
| Paid search | 24% | 50% |
| Social media | 18% | 55% |
| Marketplace | 14% | 60% |
| Email referral | 10% | 75% |

`lifecycle_stage` follows real purchases. *Prospect*: no order that counts as revenue. *New*: one purchase, in the last 180 days. *Active*: several purchases, the last one in the last 180 days. *Lapsed*: everyone else.

## Campaigns: 18, in six waves

Each wave runs one campaign per channel, on the same dates, for 44 days. Waves never overlap, so a purchase cannot count for two campaigns.

| Wave | Dates |
|---|---|
| Mother's Day 2017 | 2 May to 15 June 2017 |
| Father's Day 2017 | 31 July to 13 September 2017 |
| Black Friday 2017 | 13 November to 27 December 2017 |
| Summer clearance 2018 | 29 January to 14 March 2018 |
| Mother's Day 2018 | 30 April to 13 June 2018 |
| Father's Day 2018 | 16 July to 29 August 2018 |

Everyone who accepts marketing and has bought before the wave starts gets one touch, in the first 10 days. The channel is drawn at random, so the three audiences are comparable.

| Channel | Share of the audience | Opened | Clicked, of those opened | Budget per campaign |
|---|---|---|---|---|
| Email | 50% | 22% | 12% | BRL 400 + 0.02 per touch |
| SMS | 30% | 80% | 5% | BRL 400 + 0.10 per touch |
| Paid social | 20% | 45% | 2% | BRL 400 + 0.45 per touch |

**`converted` is not drawn at random.** It is true when the same person really bought again after the touch and before the end date, and false otherwise. A click is not required. Since the touches never happened, these purchases were not caused by a campaign, and the real gap between channels is zero apart from chance.

## Support tickets: 7,270

The first row that fits an order decides its chance of a ticket.

| Order | Chance of a ticket | Delivery | Product | Payment |
|---|---|---|---|---|
| Canceled or unavailable | 20% | 40% | | 60% |
| Late | 30% | 85% | 10% | 5% |
| Review of 1 or 2 | 15% | 30% | 60% | 10% |
| Any other | 4% | 30% | 45% | 25% |

- A product ticket on an order that was never delivered becomes a delivery ticket.
- 8% of tickets are followed by a second one on the same order.
- Every ticket opens after the purchase: payment tickets within 4 days, product tickets within 14 days of delivery, and delivery tickets while waiting or just after the promised date.

| Category | Time limit (SLA) | Aimed share closed late |
|---|---|---|
| Payment | 24 hours | 12% |
| Delivery | 48 hours | 28% |
| Product | 72 hours | 18% |

- The share closed late is 1.4 times higher in the north and northeast.
- 90% of closed tickets are resolved. 5% of the tickets of the last 120 days were never closed.
- **Closing late does not depend on later purchases**, so question 10 has no built-in answer.

## Seller deals: 2,183

A deal is something Olist would sell to a seller, such as a paid listing plan.

| Tier | Chance of each of three possible deals | Won | Typical amount |
|---|---|---|---|
| Gold | 60% | 45% | BRL 4,000 |
| Silver | 40% | 35% | BRL 1,500 |
| Bronze | 20% | 25% | BRL 600 |

- A proposal comes 5 to 30 days after the deal is created, and the decision 7 to 45 days later. A deal is lost only after a proposal.
- Deals not decided by 3 September 2018 stay open. Inactive sellers get no deal after their last sale, so none of theirs is open.
- The deals were drawn from the seller's final tier, so they are reported by that tier, not by the one at the time of the deal. The owner is the manager on the day the deal was created.

## At-risk customers: 8,609

This KPI mixes both kinds of data: a customer is at risk after 180 days without a purchase, with a review of 1 or 2 (real) or an open ticket (synthetic). All 8,609 qualify through their real review. No customer is on the list only because of an invented ticket.
