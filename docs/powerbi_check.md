# Power BI check

Run on 2026-12-25 in Power BI Desktop, in DAX query view, on the five exported files. The query is `check.dax`, written by `powerbi/export.py`. The reference queries read the staging views, not the marts, so a mistake in the marts or in the Power BI model shows up as a difference.

**24 of 24 values match.** The filtered lines also test the relationships: a missing one would leave the RJ or 2018 value unfiltered.

| KPI | Filter | Reference SQL | Power BI | Same |
|---|---|---|---|---|
| Revenue (GMV) | No filter | 15,735,527.03 | 15,735,527.03 | yes |
| Orders | No filter | 98,202 | 98,202 | yes |
| Average order value | No filter | 160.236319 | 160.236319 | yes |
| Revenue at risk | No filter | 2,970,556.37 | 2,970,556.37 | yes |
| Average review score | No filter | 4.086265 | 4.086265 | yes |
| Late-delivery rate | No filter | 0.067731 | 0.067731 | yes |
| Cancellation rate | No filter | 0.012409 | 0.012409 | yes |
| Repeat-purchase rate | No filter | 0.030394 | 0.030394 | yes |
| Revenue (GMV) | State RJ | 2,115,667.56 | 2,115,667.56 | yes |
| Orders | State RJ | 12,697 | 12,697 | yes |
| Average order value | State RJ | 166.627358 | 166.627358 | yes |
| Revenue at risk | State RJ | 539,865.67 | 539,865.67 | yes |
| Average review score | State RJ | 3.877118 | 3.877118 | yes |
| Late-delivery rate | State RJ | 0.121053 | 0.121053 | yes |
| Cancellation rate | State RJ | 0.011983 | 0.011983 | yes |
| Repeat-purchase rate | State RJ | 0.033829 | 0.033829 | yes |
| Revenue (GMV) | Year 2018 | 8,593,303.96 | 8,593,303.96 | yes |
| Orders | Year 2018 | 53,531 | 53,531 | yes |
| Average order value | Year 2018 | 160.529487 | 160.529487 | yes |
| Revenue at risk | Year 2018 | 1,701,634.00 | 1,701,634.00 | yes |
| Average review score | Year 2018 | 4.089084 | 4.089084 | yes |
| Late-delivery rate | Year 2018 | 0.077269 | 0.077269 | yes |
| Cancellation rate | Year 2018 | 0.008869 | 0.008869 | yes |
| Repeat-purchase rate | Year 2018 | 0.030394 | 0.030394 | yes |

Two values count as the same when they differ by less than 0.000001. The table rounds them for reading.

The repeat-purchase rate for 2018 equals the one without a filter on purpose: it describes a customer's whole history, so the date filter does not reach it.

[dashboard_check.md](dashboard_check.md) does the same for Metabase.

The finished page, seen on 2026-12-28 without a filter, shows the same eight values, rounded: [screenshot](screenshots/powerbi_executive_overview.png).
