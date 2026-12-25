# 0012: CRM conversions are real purchases, and channels are assigned at random

**Status:** accepted, 2026-12-25

## Context
The CRM layer is synthetic, but the brief says a touch converts only if the same person buys after it and before the campaign ends. Only 3% of customers buy again, so conversions are rare: 496 for 144,185 touches.

## Decision
- `converted` is read from the real orders, exactly as the rule says. A click is not required.
- Each campaign wave splits its audience at random between email, SMS and paid social, on the same dates.
- Results are shown with their base, and the answers to questions 9 and 10 with a margin of error.
- CRM answers sit in their own "method demonstration" section of the findings.

## Rejected
- **Drawing conversions at random, with a rate per channel:** the charts would look better, but they would contradict the orders in the same warehouse.
- **Requiring a click:** closer to how some tools count, but only 16 of the 496 conversions would be left.
- **Different dates or audiences per channel:** more like real life, but the channels could no longer be compared directly.

## Consequences
- Conversion rates do not really differ between channels. Only the assumed cost does, and it decides the ranking in question 9.
- `dim_customer` now holds synthetic contact columns, so `make model` needs `make crm` first. `make build` runs both.
