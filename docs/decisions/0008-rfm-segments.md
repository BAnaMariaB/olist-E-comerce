# 0008: RFM segments split one-time from repeat customers

**Status:** accepted, 2026-12-25

## Context
RFM usually scores recency, frequency and monetary value from 1 to 5. Here 97% of customers bought once, so fifths of frequency would split identical customers at random.

## Decision
- Frequency is one-time or repeat (two or more orders).
- Recency and money are scored in fifths of customers, and equal values always get the same score. "Recent" and "high value" mean a score of 4 or 5.
- Repeat customers are split by recency only, because the group is small: 2,887 people.
- Recency is counted from the last purchase in the data, not from today.

## Rejected
- **The standard five scores with named segments such as "Champions":** the names suggest differences in frequency that the data does not have.
- **Fixed limits, such as 90 days or BRL 200:** easier to explain, but there is no business rule behind them.

## Consequences
- "Recent" is relative to the other customers. It does not mean active.
- Segments change when data is added, because the fifths move.
