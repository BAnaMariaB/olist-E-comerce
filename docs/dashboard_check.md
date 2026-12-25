# Dashboard check

Written by `make check-dashboards`. The reference queries read the staging views, not the marts, and are listed in `metabase/check.py`.

- Charts and tiles that return data: 53 of 53
- KPI values that match the reference: 26 of 26

| KPI | Filter | Reference SQL | Metabase | Same |
|---|---|---|---|---|
| Revenue (GMV) | All of Brazil | 15,735,527.0300 | 15,735,527.0300 | yes |
| Orders | All of Brazil | 98,202.0000 | 98,202.0000 | yes |
| Average order value | All of Brazil | 160.2363 | 160.2363 | yes |
| Late-delivery rate | All of Brazil | 0.0677 | 0.0677 | yes |
| Late orders | All of Brazil | 6,534.0000 | 6,534.0000 | yes |
| Delivery time (days) | All of Brazil | 12.5582 | 12.5582 | yes |
| Average review score | All of Brazil | 4.0863 | 4.0863 | yes |
| Cancellation rate | All of Brazil | 0.0124 | 0.0124 | yes |
| Freight ratio | All of Brazil | 0.3209 | 0.3209 | yes |
| Revenue at risk | All of Brazil | 2,970,556.3700 | 2,970,556.3700 | yes |
| Repeat-purchase rate | All of Brazil | 0.0304 | 0.0304 | yes |
| At-risk customers (synthetic data) | All of Brazil | 8,609.0000 | 8,609.0000 | yes |
| Campaign conversion rate (synthetic data) | All of Brazil | 0.0034 | 0.0034 | yes |
| SLA breach rate (synthetic data) | All of Brazil | 0.2366 | 0.2366 | yes |
| Win rate (synthetic data) | All of Brazil | 0.2888 | 0.2888 | yes |
| Revenue (GMV) | RJ | 2,115,667.5600 | 2,115,667.5600 | yes |
| Orders | RJ | 12,697.0000 | 12,697.0000 | yes |
| Average order value | RJ | 166.6274 | 166.6274 | yes |
| Late-delivery rate | RJ | 0.1211 | 0.1211 | yes |
| Late orders | RJ | 1,495.0000 | 1,495.0000 | yes |
| Delivery time (days) | RJ | 15.3094 | 15.3094 | yes |
| Average review score | RJ | 3.8771 | 3.8771 | yes |
| Cancellation rate | RJ | 0.0120 | 0.0120 | yes |
| Freight ratio | RJ | 0.3273 | 0.3273 | yes |
| Revenue at risk | RJ | 539,865.6700 | 539,865.6700 | yes |
| SLA breach rate (synthetic data) | RJ | 0.2099 | 0.2099 | yes |
