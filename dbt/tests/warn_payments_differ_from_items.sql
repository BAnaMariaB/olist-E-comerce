-- Source oddity, 260 orders on the full data: the customer paid more or less than price plus freight.
-- Most were paid in installments, which suggests interest. Explained in docs/kpi_reconciliation.md.
-- Differences of up to 5 cents are rounding and are ignored.
{{ config(severity='warn') }}
select order_id, item_total, payment_total
from {{ ref('fct_orders') }}
where item_count > 0
    and abs(payment_total - item_total) > 0.05
