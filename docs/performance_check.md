# Performance: the measurements

Written by `make performance`. Do not edit by hand. PostgreSQL 17.12, 4 processor cores. [performance.md](performance.md) says what was changed and why.

Times are planning plus execution, from `EXPLAIN (ANALYZE, BUFFERS)`. A page is 8 kB.

## Before and after

Median of 21 runs, in three rounds.

| Query | Variant | Median, ms | Fastest to slowest, ms | Pages read | How the tables are read |
|---|---|---|---|---|---|
| Freight in the 20 categories with the most items | Before: join items to products | 55.6 | 51.9 to 60.6 | 5,629 | Seq Scan on fct_order_items, Seq Scan on dim_product |
| Freight in the 20 categories with the most items | **Kept:** read the sums from `fct_category_orders` | 36.4 | 36.0 to 43.6 | 2,527 | Seq Scan on fct_category_orders |
| Revenue per month | Before: no index | 43.3 | 38.8 to 56.0 | 3,880 | Seq Scan on fct_orders, Seq Scan on dim_date |
| Revenue per month | Index on `purchase_date` alone | 42.9 | 39.7 to 44.9 | 3,880 | Seq Scan on fct_orders, Seq Scan on dim_date |
| Revenue per month | **Kept:** index that holds every column of the monthly charts | 37.8 | 34.2 to 39.0 | 700 | Index Only Scan on fct_orders, Seq Scan on dim_date |
| Freight ratio by state | Before: read every item | 38.4 | 36.6 to 39.8 | 4,158 | Seq Scan on fct_order_items |
| Freight ratio by state | Index on `delivery_state, freight_ratio` | 22.6 | 21.4 to 23.3 | 431 | Index Only Scan on fct_order_items |
| Freight ratio by state | **Kept:** read the sums from `fct_category_orders` | 32.6 | 30.0 to 34.1 | 2,527 | Seq Scan on fct_category_orders |

## The same on 10 times the data

**A scale test, not real data:** every order was copied 10 times. Median of 5 runs.

| Query | Variant | Median, ms | Fastest to slowest, ms | Pages read | How the tables are read |
|---|---|---|---|---|---|
| Freight in the 20 categories with the most items | Before: join items to products | 258.3 | 253.8 to 261.7 | 43,414 | Seq Scan on fct_order_items, Seq Scan on dim_product |
| Freight in the 20 categories with the most items | **Kept:** read the sums from `fct_category_orders` | 140.7 | 138.4 to 142.3 | 25,680 | Seq Scan on fct_category_orders |
| Revenue per month | Before: no index | 254.6 | 251.9 to 256.4 | 38,263 | Seq Scan on fct_orders, Seq Scan on dim_date |
| Revenue per month | Index on `purchase_date` alone | 254.3 | 247.6 to 270.8 | 38,263 | Seq Scan on fct_orders, Seq Scan on dim_date |
| Revenue per month | **Kept:** index that holds every column of the monthly charts | 216.7 | 213.0 to 230.1 | 32,018 | Index Only Scan on fct_orders, Seq Scan on dim_date |
| Freight ratio by state | Before: read every item | 154.5 | 153.0 to 155.6 | 41,872 | Seq Scan on fct_order_items |
| Freight ratio by state | Index on `delivery_state, freight_ratio` | 142.9 | 141.7 to 144.1 | 34,984 | Index Only Scan on fct_order_items |
| Freight ratio by state | **Kept:** read the sums from `fct_category_orders` | 131.5 | 130.1 to 132.9 | 25,680 | Seq Scan on fct_category_orders |

## The marts as tables or as views

| | Tables | Views |
|---|---|---|
| Build all 17 marts | 13.9 s | 0.0 s |
| Run all 53 dashboard queries once | 1.0 s | 70.4 s |
| Slowest query | 38 ms | 3,509 ms |

## The cost of row-level security

*Revenue per month*, for the South region. Median of 21 runs.

| | Median, ms |
|---|---|
| Owner, filter written in the query | 26.2 |
| `south_team`, filter added by the policy | 21.8 |

## Every dashboard query

After the changes, slowest first. Tables: median of 7 runs. Views: one run.

| Query | Tables, ms | Pages read | Views, ms |
|---|---|---|---|
| Average order value per month | 37.8 | 700 | 879 |
| Average review score per month | 36.7 | 700 | 1,050 |
| The 20 largest categories | 36.4 | 2,535 | 2,498 |
| Freight in the 20 categories with the most items | 36.3 | 2,527 | 1,744 |
| Orders per month | 36.1 | 700 | 568 |
| Revenue per month | 35.7 | 700 | 901 |
| Late-delivery rate per month (delivery page) | 35.0 | 700 | 736 |
| Late-delivery rate per month | 34.3 | 700 | 731 |
| Average review score by delivery outcome | 32.7 | 3,825 | 1,171 |
| Freight ratio by state | 32.1 | 2,527 | 1,660 |
| Revenue by segment | 31.1 | 2,529 | 2,664 |
| Revenue at risk by category | 31.1 | 2,527 | 2,388 |
| Average days per leg, by delivery outcome | 30.5 | 3,841 | 1,114 |
| Late-delivery rate by seller handover | 28.8 | 2,942 | 1,700 |
| Delivery by state | 28.0 | 3,841 | 899 |
| Customers by lifecycle stage (synthetic data) | 26.2 | 2,529 | 2,101 |
| Customers by segment | 25.9 | 2,529 | 2,546 |
| Late orders by state | 24.4 | 603 | 594 |
| Seller leg (days) | 24.1 | 3,825 | 713 |
| Share of revenue at risk | 23.3 | 2,527 | 2,402 |
| Delivery time (days) | 23.1 | 3,825 | 554 |
| Carrier leg (days) | 22.9 | 3,825 | 648 |
| Freight ratio | 21.5 | 2,527 | 1,673 |
| Average order value | 19.6 | 603 | 776 |
| Revenue at risk | 19.6 | 2,942 | 2,230 |
| Cancellation rate | 19.4 | 3,825 | 442 |
| Revenue (GMV) | 19.2 | 603 | 775 |
| Revenue (category page) | 19.0 | 2,527 | 1,681 |
| Late-handover rate | 18.7 | 2,942 | 1,462 |
| At-risk customers (synthetic data) | 17.6 | 2,529 | 3,026 |
| Late-delivery rate | 16.7 | 603 | 641 |
| Average review score | 16.6 | 603 | 947 |
| Orders | 16.4 | 603 | 450 |
| Late-delivery rate (delivery page) | 16.2 | 603 | 631 |
| Late orders | 15.8 | 603 | 582 |
| Repeat-purchase rate | 15.8 | 2,529 | 2,131 |
| At-risk customers by segment (synthetic data) | 11.9 | 2,529 | 3,509 |
| Support by category (synthetic data) | 2.7 | 192 | 1,236 |
| Support by state (synthetic data) | 2.3 | 192 | 1,223 |
| Return rate by SLA outcome (synthetic data) | 1.7 | 192 | 1,839 |
| SLA breach rate (synthetic data) | 1.5 | 192 | 1,230 |
| Sellers in the ranking | 0.9 | 71 | 2,538 |
| Recoverable from the top 20 | 0.9 | 71 | 2,362 |
| Deals by account tier (synthetic data) | 0.8 | 40 | 12 |
| Revenue at risk (all sellers) | 0.7 | 71 | 2,429 |
| Deals by stage (synthetic data) | 0.5 | 40 | 9 |
| The 20 sellers to fix first | 0.4 | 71 | 2,560 |
| Late handovers and review score, sellers in the ranking | 0.4 | 71 | 2,475 |
| Win rate (synthetic data) | 0.4 | 40 | 9 |
| Channel results (synthetic data) | 0.1 | 1 | 319 |
| Conversions per R$ 1,000 (synthetic data) | 0.1 | 1 | 303 |
| Campaign conversion rate (synthetic data) | 0.0 | 1 | 319 |
| Campaign results (synthetic data) | 0.0 | 1 | 329 |

## Query plans

The queries are in [performance/queries](../performance/queries), as Metabase writes them.

<details>
<summary>Freight in the 20 categories with the most items. Before: join items to products</summary>

```
Limit  (cost=7992.55..7992.60 rows=20 width=61) (actual time=50.868..55.162 rows=20 loops=1)
  Buffers: shared hit=4383 read=1246
  ->  Sort  (cost=7992.55..7992.73 rows=74 width=61) (actual time=50.867..55.158 rows=20 loops=1)
        Sort Key: (count(*)) DESC, dim_product.category
        Sort Method: top-N heapsort  Memory: 27kB
        Buffers: shared hit=4383 read=1246
        ->  Finalize GroupAggregate  (cost=7969.80..7990.58 rows=74 width=61) (actual time=50.680..55.131 rows=74 loops=1)
              Group Key: dim_product.category
              Buffers: shared hit=4383 read=1246
              ->  Gather Merge  (cost=7969.80..7987.06 rows=148 width=61) (actual time=50.664..55.009 rows=221 loops=1)
                    Workers Planned: 2
                    Workers Launched: 2
                    Buffers: shared hit=4383 read=1246
                    ->  Sort  (cost=6969.77..6969.96 rows=74 width=61) (actual time=38.423..38.429 rows=74 loops=3)
                          Sort Key: dim_product.category
                          Sort Method: quicksort  Memory: 33kB
                          Buffers: shared hit=4383 read=1246
                          Worker 0:  Sort Method: quicksort  Memory: 33kB
                          Worker 1:  Sort Method: quicksort  Memory: 33kB
                          ->  Partial HashAggregate  (cost=6966.55..6967.48 rows=74 width=61) (actual time=38.327..38.349 rows=74 loops=3)
                                Group Key: dim_product.category
                                Batches: 1  Memory Usage: 80kB
                                Buffers: shared hit=4367 read=1246
                                Worker 0:  Batches: 1  Memory Usage: 48kB
                                Worker 1:  Batches: 1  Memory Usage: 80kB
                                ->  Hash Left Join  (cost=1224.40..6497.17 rows=46938 width=24) (actual time=10.503..29.859 rows=37550 loops=3)
                                      Hash Cond: (fct_order_items.product_id = dim_product.product_id)
                                      Buffers: shared hit=4367 read=1246
                                      ->  Parallel Seq Scan on fct_order_items  (cost=0.00..4627.38 rows=46938 width=44) (actual time=0.023..4.180 rows=37550 loops=3)
                                            Buffers: shared hit=2912 read=1246
                                      ->  Hash  (cost=812.51..812.51 rows=32951 width=46) (actual time=10.364..10.365 rows=32951 loops=3)
                                            Buckets: 65536  Batches: 1  Memory Usage: 3049kB
                                            Buffers: shared hit=1449
                                            ->  Seq Scan on dim_product  (cost=0.00..812.51 rows=32951 width=46) (actual time=0.008..3.230 rows=32951 loops=3)
                                                  Buffers: shared hit=1449
Planning Time: 0.200 ms
Execution Time: 55.222 ms
```

</details>

<details>
<summary>Freight in the 20 categories with the most items. Kept: read the sums from fct_category_orders</summary>

```
Limit  (cost=4769.94..4769.99 rows=20 width=61) (actual time=36.564..36.568 rows=20 loops=1)
  Buffers: shared hit=2527
  ->  Sort  (cost=4769.94..4770.12 rows=73 width=61) (actual time=36.562..36.564 rows=20 loops=1)
        Sort Key: (sum(item_count)) DESC, category
        Sort Method: top-N heapsort  Memory: 27kB
        Buffers: shared hit=2527
        ->  HashAggregate  (cost=4765.07..4767.99 rows=73 width=61) (actual time=36.465..36.524 rows=74 loops=1)
              Group Key: category
              Batches: 1  Memory Usage: 80kB
              Buffers: shared hit=2527
              ->  Seq Scan on fct_category_orders  (cost=0.00..3521.70 rows=99470 width=44) (actual time=0.007..6.916 rows=99470 loops=1)
                    Buffers: shared hit=2527
Planning Time: 0.092 ms
Execution Time: 36.606 ms
```

</details>

<details>
<summary>Revenue per month. Before: no index</summary>

```
Finalize GroupAggregate  (cost=5985.21..6151.05 rows=618 width=36) (actual time=37.158..40.957 rows=20 loops=1)
  Group Key: ((date_trunc('month'::text, (fct_orders.purchase_date)::timestamp with time zone))::date)
  Buffers: shared hit=3880
  ->  Gather Merge  (cost=5985.21..6129.42 rows=1236 width=36) (actual time=37.148..40.892 rows=60 loops=1)
        Workers Planned: 2
        Workers Launched: 2
        Buffers: shared hit=3880
        ->  Sort  (cost=4985.19..4986.73 rows=618 width=36) (actual time=23.714..23.717 rows=20 loops=3)
              Sort Key: ((date_trunc('month'::text, (fct_orders.purchase_date)::timestamp with time zone))::date)
              Sort Method: quicksort  Memory: 26kB
              Buffers: shared hit=3880
              Worker 0:  Sort Method: quicksort  Memory: 26kB
              Worker 1:  Sort Method: quicksort  Memory: 26kB
              ->  Partial HashAggregate  (cost=4944.18..4956.54 rows=618 width=36) (actual time=23.684..23.694 rows=20 loops=3)
                    Group Key: (date_trunc('month'::text, (fct_orders.purchase_date)::timestamp with time zone))::date
                    Batches: 1  Memory Usage: 49kB
                    Buffers: shared hit=3864
                    Worker 0:  Batches: 1  Memory Usage: 49kB
                    Worker 1:  Batches: 1  Memory Usage: 49kB
                    ->  Hash Join  (cost=32.30..4829.25 rows=22985 width=10) (actual time=0.180..18.575 rows=33031 loops=3)
                          Hash Cond: (fct_orders.purchase_date = dim_date.date_day)
                          Buffers: shared hit=3864
                          ->  Parallel Seq Scan on fct_orders  (cost=0.00..4239.34 rows=41434 width=10) (actual time=0.004..3.057 rows=33147 loops=3)
                                Buffers: shared hit=3825
                          ->  Hash  (cost=24.70..24.70 rows=608 width=4) (actual time=0.154..0.155 rows=608 loops=3)
                                Buckets: 1024  Batches: 1  Memory Usage: 30kB
                                Buffers: shared hit=33
                                ->  Seq Scan on dim_date  (cost=0.00..24.70 rows=608 width=4) (actual time=0.028..0.095 rows=608 loops=3)
                                      Filter: (is_trend_period = 1)
                                      Rows Removed by Filter: 488
                                      Buffers: shared hit=33
Planning Time: 0.156 ms
Execution Time: 41.003 ms
```

</details>

<details>
<summary>Revenue per month. Index on purchase_date alone</summary>

```
Finalize GroupAggregate  (cost=5985.21..6151.05 rows=618 width=36) (actual time=36.656..40.626 rows=20 loops=1)
  Group Key: ((date_trunc('month'::text, (fct_orders.purchase_date)::timestamp with time zone))::date)
  Buffers: shared hit=3880
  ->  Gather Merge  (cost=5985.21..6129.42 rows=1236 width=36) (actual time=36.644..40.579 rows=60 loops=1)
        Workers Planned: 2
        Workers Launched: 2
        Buffers: shared hit=3880
        ->  Sort  (cost=4985.19..4986.73 rows=618 width=36) (actual time=24.057..24.060 rows=20 loops=3)
              Sort Key: ((date_trunc('month'::text, (fct_orders.purchase_date)::timestamp with time zone))::date)
              Sort Method: quicksort  Memory: 26kB
              Buffers: shared hit=3880
              Worker 0:  Sort Method: quicksort  Memory: 26kB
              Worker 1:  Sort Method: quicksort  Memory: 26kB
              ->  Partial HashAggregate  (cost=4944.18..4956.54 rows=618 width=36) (actual time=24.021..24.031 rows=20 loops=3)
                    Group Key: (date_trunc('month'::text, (fct_orders.purchase_date)::timestamp with time zone))::date
                    Batches: 1  Memory Usage: 49kB
                    Buffers: shared hit=3864
                    Worker 0:  Batches: 1  Memory Usage: 49kB
                    Worker 1:  Batches: 1  Memory Usage: 49kB
                    ->  Hash Join  (cost=32.30..4829.25 rows=22985 width=10) (actual time=0.200..18.850 rows=33031 loops=3)
                          Hash Cond: (fct_orders.purchase_date = dim_date.date_day)
                          Buffers: shared hit=3864
                          ->  Parallel Seq Scan on fct_orders  (cost=0.00..4239.34 rows=41434 width=10) (actual time=0.004..3.074 rows=33147 loops=3)
                                Buffers: shared hit=3825
                          ->  Hash  (cost=24.70..24.70 rows=608 width=4) (actual time=0.173..0.174 rows=608 loops=3)
                                Buckets: 1024  Batches: 1  Memory Usage: 30kB
                                Buffers: shared hit=33
                                ->  Seq Scan on dim_date  (cost=0.00..24.70 rows=608 width=4) (actual time=0.032..0.111 rows=608 loops=3)
                                      Filter: (is_trend_period = 1)
                                      Rows Removed by Filter: 488
                                      Buffers: shared hit=33
Planning:
  Buffers: shared hit=6
Planning Time: 0.174 ms
Execution Time: 40.677 ms
```

</details>

<details>
<summary>Revenue per month. Kept: index that holds every column of the monthly charts</summary>

```
Finalize GroupAggregate  (cost=5081.83..5247.67 rows=618 width=36) (actual time=36.038..39.167 rows=20 loops=1)
  Group Key: ((date_trunc('month'::text, (fct_orders.purchase_date)::timestamp with time zone))::date)
  Buffers: shared hit=700
  ->  Gather Merge  (cost=5081.83..5226.04 rows=1236 width=36) (actual time=36.027..39.139 rows=41 loops=1)
        Workers Planned: 2
        Workers Launched: 2
        Buffers: shared hit=700
        ->  Sort  (cost=4081.81..4083.35 rows=618 width=36) (actual time=22.646..22.650 rows=14 loops=3)
              Sort Key: ((date_trunc('month'::text, (fct_orders.purchase_date)::timestamp with time zone))::date)
              Sort Method: quicksort  Memory: 26kB
              Buffers: shared hit=700
              Worker 0:  Sort Method: quicksort  Memory: 25kB
              Worker 1:  Sort Method: quicksort  Memory: 25kB
              ->  Partial HashAggregate  (cost=4040.80..4053.16 rows=618 width=36) (actual time=22.616..22.626 rows=14 loops=3)
                    Group Key: (date_trunc('month'::text, (fct_orders.purchase_date)::timestamp with time zone))::date
                    Batches: 1  Memory Usage: 49kB
                    Buffers: shared hit=684
                    Worker 0:  Batches: 1  Memory Usage: 49kB
                    Worker 1:  Batches: 1  Memory Usage: 49kB
                    ->  Hash Join  (cost=32.72..3925.88 rows=22985 width=10) (actual time=0.285..16.833 rows=33031 loops=3)
                          Hash Cond: (fct_orders.purchase_date = dim_date.date_day)
                          Buffers: shared hit=684
                          ->  Parallel Index Only Scan using fct_orders_purchase_date_delivery_state_is_revenue_status_r_idx on fct_orders  (cost=0.42..3335.96 rows=41434 width=10) (actual time=0.021..4.620 rows=33147 loops=3)
                                Heap Fetches: 0
                                Buffers: shared hit=605
                          ->  Hash  (cost=24.70..24.70 rows=608 width=4) (actual time=0.222..0.223 rows=608 loops=3)
                                Buckets: 1024  Batches: 1  Memory Usage: 30kB
                                Buffers: shared hit=73
                                ->  Seq Scan on dim_date  (cost=0.00..24.70 rows=608 width=4) (actual time=0.066..0.147 rows=608 loops=3)
                                      Filter: (is_trend_period = 1)
                                      Rows Removed by Filter: 488
                                      Buffers: shared hit=73
Planning:
  Buffers: shared hit=8
Planning Time: 0.183 ms
Execution Time: 39.208 ms
```

</details>

<details>
<summary>Freight ratio by state. Before: read every item</summary>

```
Sort  (cost=5848.73..5848.80 rows=27 width=35) (actual time=37.333..37.335 rows=27 loops=1)
  Sort Key: (avg(freight_ratio)) DESC, delivery_state
  Sort Method: quicksort  Memory: 25kB
  Buffers: shared hit=3904 read=254
  ->  HashAggregate  (cost=5847.75..5848.09 rows=27 width=35) (actual time=37.309..37.319 rows=27 loops=1)
        Group Key: delivery_state
        Batches: 1  Memory Usage: 32kB
        Buffers: shared hit=3904 read=254
        ->  Seq Scan on fct_order_items  (cost=0.00..5284.50 rows=112650 width=10) (actual time=0.016..8.262 rows=112650 loops=1)
              Buffers: shared hit=3904 read=254
Planning Time: 0.070 ms
Execution Time: 37.365 ms
```

</details>

<details>
<summary>Freight ratio by state. Index on delivery_state, freight_ratio</summary>

```
Sort  (cost=3986.40..3986.46 rows=27 width=35) (actual time=21.913..21.916 rows=27 loops=1)
  Sort Key: (avg(freight_ratio)) DESC, delivery_state
  Sort Method: quicksort  Memory: 25kB
  Buffers: shared hit=431
  ->  GroupAggregate  (cost=0.42..3985.76 rows=27 width=35) (actual time=0.033..21.901 rows=27 loops=1)
        Group Key: delivery_state
        Buffers: shared hit=431
        ->  Index Only Scan using fct_order_items_delivery_state_freight_ratio_idx on fct_order_items  (cost=0.42..3422.17 rows=112650 width=10) (actual time=0.011..10.080 rows=112650 loops=1)
              Heap Fetches: 0
              Buffers: shared hit=431
Planning Time: 0.058 ms
Execution Time: 21.932 ms
```

</details>

<details>
<summary>Freight ratio by state. Kept: read the sums from fct_category_orders</summary>

```
Sort  (cost=4269.04..4269.11 rows=27 width=11) (actual time=31.604..31.607 rows=27 loops=1)
  Sort Key: (((sum(freight_ratio_total))::double precision / NULLIF((sum(priced_item_count))::double precision, '0'::double precision))) DESC, delivery_state
  Sort Method: quicksort  Memory: 25kB
  Buffers: shared hit=2527
  ->  HashAggregate  (cost=4267.72..4268.40 rows=27 width=11) (actual time=31.577..31.592 rows=27 loops=1)
        Group Key: delivery_state
        Batches: 1  Memory Usage: 32kB
        Buffers: shared hit=2527
        ->  Seq Scan on fct_category_orders  (cost=0.00..3521.70 rows=99470 width=18) (actual time=0.004..6.369 rows=99470 loops=1)
              Buffers: shared hit=2527
Planning Time: 0.080 ms
Execution Time: 31.635 ms
```

</details>
