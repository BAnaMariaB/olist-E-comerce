# Dashboard check

Written by `make check-dashboards`. The reference queries read the staging views, not the marts, and are listed in `metabase/check.py`. [kpi_reconciliation.md](kpi_reconciliation.md) adds Power BI.

- Charts and tiles that return data: 53 of 53
- KPI values that match the reference: 38 of 38

| KPI | Filter | Reference SQL | Metabase | Same |
|---|---|---|---|---|
| Revenue (GMV) | No filter | 15,735,527.0300 | 15,735,527.0300 | yes |
| Orders | No filter | 98,202.0000 | 98,202.0000 | yes |
| Average order value | No filter | 160.2363 | 160.2363 | yes |
| Late-delivery rate | No filter | 0.0677 | 0.0677 | yes |
| Late orders | No filter | 6,534.0000 | 6,534.0000 | yes |
| Delivery time (days) | No filter | 12.5582 | 12.5582 | yes |
| Average review score | No filter | 4.0863 | 4.0863 | yes |
| Cancellation rate | No filter | 0.0124 | 0.0124 | yes |
| Freight ratio | No filter | 0.3209 | 0.3209 | yes |
| Revenue at risk | No filter | 2,970,556.3700 | 2,970,556.3700 | yes |
| Repeat-purchase rate | No filter | 0.0304 | 0.0304 | yes |
| At-risk customers (synthetic data) | No filter | 8,609.0000 | 8,609.0000 | yes |
| Campaign conversion rate (synthetic data) | No filter | 0.0034 | 0.0034 | yes |
| SLA breach rate (synthetic data) | No filter | 0.2366 | 0.2366 | yes |
| Win rate (synthetic data) | No filter | 0.2888 | 0.2888 | yes |
| Revenue (GMV) | State RJ | 2,115,667.5600 | 2,115,667.5600 | yes |
| Orders | State RJ | 12,697.0000 | 12,697.0000 | yes |
| Average order value | State RJ | 166.6274 | 166.6274 | yes |
| Late-delivery rate | State RJ | 0.1211 | 0.1211 | yes |
| Late orders | State RJ | 1,495.0000 | 1,495.0000 | yes |
| Delivery time (days) | State RJ | 15.3094 | 15.3094 | yes |
| Average review score | State RJ | 3.8771 | 3.8771 | yes |
| Cancellation rate | State RJ | 0.0120 | 0.0120 | yes |
| Freight ratio | State RJ | 0.3273 | 0.3273 | yes |
| Revenue at risk | State RJ | 539,865.6700 | 539,865.6700 | yes |
| Repeat-purchase rate | State RJ | 0.0338 | 0.0338 | yes |
| SLA breach rate (synthetic data) | State RJ | 0.2099 | 0.2099 | yes |
| Revenue (GMV) | Year 2018 | 8,593,303.9600 | 8,593,303.9600 | yes |
| Orders | Year 2018 | 53,531.0000 | 53,531.0000 | yes |
| Average order value | Year 2018 | 160.5295 | 160.5295 | yes |
| Late-delivery rate | Year 2018 | 0.0773 | 0.0773 | yes |
| Late orders | Year 2018 | 4,078.0000 | 4,078.0000 | yes |
| Delivery time (days) | Year 2018 | 12.1377 | 12.1377 | yes |
| Average review score | Year 2018 | 4.0891 | 4.0891 | yes |
| Cancellation rate | Year 2018 | 0.0089 | 0.0089 | yes |
| Freight ratio | Year 2018 | 0.3229 | 0.3229 | yes |
| Revenue at risk | Year 2018 | 1,701,634.0000 | 1,701,634.0000 | yes |
| Repeat-purchase rate | Year 2018 | 0.0304 | 0.0304 | yes |
