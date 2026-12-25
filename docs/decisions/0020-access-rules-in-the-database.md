# 0020: Access rules live in the database

**Status:** accepted, 2026-12-25

## Context
Regional teams must only see orders delivered in their region. The rule can be applied by PostgreSQL or by each BI tool.

## Decision
- PostgreSQL applies it with row-level security, on the marts. dbt adds the policies after building each table.
- The region is the one of the delivery address.
- One list of users and regions is the source for PostgreSQL and for Power BI.
- Access is closed by default: a new mart is for head office until its model says otherwise.

## Rejected
- **Rules in the BI tool only:** anyone who connects with another tool would see everything, and each tool would need its own copy of the rule. In Metabase it also needs a paid plan.
- **One schema or view per region:** five copies of each table to build and test, and a sixth region would mean new code instead of a new line in a list.
- **The region of the seller:** it fits the seller success team, but most KPIs describe what the customer received.
- **Leaving totals over all regions open:** a regional team could read the revenue of sellers in other regions from `seller_scorecard`.

## Consequences
- Power BI imports a copy of the data, so it needs its own role. It reads the same list, but the rule is written a second time.
- A tool must connect with the team's own role. A shared administrator login bypasses the rule.
- dbt must be allowed to create roles in PostgreSQL.
