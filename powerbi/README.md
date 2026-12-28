# Executive overview in Power BI

How to rebuild the first Metabase page in Power BI Desktop on Windows. It takes seven steps, and an eighth adds access rules per region. The menu names below are the English ones.

![The page to build](target_layout.png)

This picture is a drawing made from the exported files, not a Power BI screenshot. Your fonts and spacing will differ slightly. The numbers must not. Here is [a finished page in Power BI Desktop](../docs/screenshots/powerbi_executive_overview.png).

| File | What it is for |
|---|---|
| `data/*.parquet` | The five tables the page needs, already cleaned and calculated by dbt, and the list of users for step 8 |
| `measures.tmdl` | The 10 measures and 5 relationships, to paste |
| `check.dax` | A query that compares Power BI with the reference numbers |
| `theme.json` | Colours and fonts |

In the repository, the Parquet files and `check.dax` are written to `data/powerbi/` instead.

## 1. Prepare Power BI Desktop

1. Update Power BI Desktop to the latest version. You need no account to build and save a report.
2. Unzip the package to a short path, such as `C:\olist`.
3. Open a blank report and save it as `executive_overview.pbix`.
4. Go to **File > Options and settings > Options**. Under **Current File**, change two settings:
   - **Time intelligence**: turn off **Auto date/time**. The model has its own date table.
   - **Data Load**: turn off **Autodetect new relationships after data is loaded**. The script in step 3 creates them.

## 2. Load the five files

Do this once per file:

1. **Home > Get data > More**, choose **Parquet**, then **Connect**.
2. In the **URL** box, type the full path, for example `C:\olist\data\fct_orders.parquet`. Select **OK**, then **Load**.
3. In the **Data** pane, check the table name. If it is not exactly the name below, right-click the table and rename it. The script in step 3 needs these names.

| Table | Rows |
|---|---|
| `fct_orders` | 99,441 |
| `fct_seller_orders` | 100,010 |
| `dim_customer` | 96,096 |
| `dim_date` | 1,096 |
| `dim_state` | 27 |

The row count is at the bottom left in **Table view**.

## 3. Add the measures and relationships

1. Open **TMDL view** from the icons on the left.
2. Open `measures.tmdl` in Notepad, copy all of it, and paste it into the empty script.
3. Select **Preview** to see what will be added, then **Apply**.
4. Open **Model view**. It should match this table, with every filter arrow pointing at the fact or customer table.

| From (many) | To (one) |
|---|---|
| `fct_orders[purchase_date]` | `dim_date[date_day]` |
| `fct_orders[delivery_state]` | `dim_state[state]` |
| `fct_seller_orders[purchase_date]` | `dim_date[date_day]` |
| `fct_seller_orders[delivery_state]` | `dim_state[state]` |
| `dim_customer[state]` | `dim_state[state]` |

`dim_customer` and `fct_orders` are not linked on purpose. A state would otherwise reach the orders by two routes.

If **Apply** fails, the usual cause is a table name that differs from step 2. The measures can also be typed one by one with **New measure**:

| Measure | Table | DAX | Format |
|---|---|---|---|
| Revenue (GMV) | `fct_orders` | `SUM(fct_orders[revenue])` | `R$ 0` |
| Orders | `fct_orders` | `SUM(fct_orders[is_revenue_status])` | whole number |
| Average order value | `fct_orders` | `DIVIDE(SUM(fct_orders[revenue]), SUM(fct_orders[is_revenue_status]))` | `R$ 0.00` |
| Average review score | `fct_orders` | `AVERAGE(fct_orders[review_score])` | 2 decimals |
| Late-delivery rate | `fct_orders` | `DIVIDE(SUM(fct_orders[is_late]), SUM(fct_orders[is_delivered_with_dates]))` | %, 2 decimals |
| Cancellation rate | `fct_orders` | `DIVIDE(SUM(fct_orders[is_canceled]), COUNTROWS(fct_orders))` | %, 2 decimals |
| Revenue at risk | `fct_seller_orders` | `SUM(fct_seller_orders[revenue_at_risk])` | `R$ 0` |
| Repeat-purchase rate | `dim_customer` | `DIVIDE(SUM(dim_customer[is_repeat]), SUM(dim_customer[has_purchased]))` | %, 2 decimals |
| Customers | `dim_customer` | `COUNTROWS(dim_customer)` | whole number |
| Customer revenue | `dim_customer` | `SUM(dim_customer[revenue])` | `R$ 0` |

No measure decides what counts as late, canceled or at risk. Those rules are in the dbt models, so Power BI and Metabase cannot disagree on them.

## 4. Check the numbers before drawing anything

1. Open **DAX query view** and paste the content of `check.dax`.
2. Select **Run**. You get 24 lines: 8 KPIs without a filter, for the state RJ, and for the year 2018.
3. The last column, **Same**, must say `yes` on every line. Use **Copy** above the results to keep them.

If only the RJ or 2018 lines say `NO`, a relationship is missing. If the lines without a filter say `NO`, a file did not load completely.

## 5. Set up the page

1. **View > Themes > Browse for themes**, and choose `theme.json`.
2. Click an empty part of the page. In the **Format** pane, under **Canvas settings**, set **Type** to **Custom**, width 1280, height 960. New pages start at 1920 x 1080.
3. **View > Page view > Fit to width**.

## 6. Add the visuals

Set position and size under **Format > General > Properties**.

| Visual | Fields | X, Y | Width x height |
|---|---|---|---|
| Text box "Executive overview" | | 24, 12 | 500 x 48 |
| Slicer, style Between | `dim_date[date_day]` | 800, 12 | 264 x 52 |
| Slicer, style Dropdown | `dim_state[state]` | 1076, 12 | 180 x 52 |
| Card | Revenue (GMV), Orders, Average order value, Revenue at risk | 24, 72 | 1232 x 66 |
| Card | Average review score, Late-delivery rate, Cancellation rate, Repeat-purchase rate | 24, 146 | 1232 x 66 |
| Line chart "Revenue per month" | X: `dim_date[month_start]`, Y: Revenue (GMV) | 24, 224 | 402 x 220 |
| Line chart "Orders per month" | X: `month_start`, Y: Orders | 439, 224 | 402 x 220 |
| Line chart "Average order value per month" | X: `month_start`, Y: Average order value | 854, 224 | 402 x 220 |
| Line chart "Average review score per month (axis does not start at 0)" | X: `month_start`, Y: Average review score | 24, 456 | 610 x 220 |
| Line chart "Late-delivery rate per month" | X: `month_start`, Y: Late-delivery rate | 646, 456 | 610 x 220 |
| Clustered bar chart "Customers by segment" | Y: `dim_customer[rfm_segment]`, X: Customers | 24, 688 | 610 x 232 |
| Clustered bar chart "Revenue by segment" | Y: `rfm_segment`, X: Customer revenue | 646, 688 | 610 x 232 |
| Text box with the note below | | 24, 926 | 1232 x 28 |

Build the first line chart completely, then copy it four times and swap the measure.

**Cards**
- **Callout values > Values > Display units: None**. Otherwise Power BI shortens the revenue to millions.

**Line charts**
- Drag `dim_date[is_trend_period]` to **Filters on this visual** and keep only 1. The months outside January 2017 to August 2018 hold too few orders to compare.
- **X-axis > Type: Continuous**.
- **Y-axis > Range**: minimum 0. Power BI may otherwise start higher and make small changes look large. Only the review score is different: minimum 3.6, maximum 4.4, as its title says.
- **Lines**: straight, not smooth. A smooth line shows values between months that do not exist.
- Late-delivery rate: set the line colour to `#F47230`.

**Bar charts**
- Sort by the measure, descending, from the **...** menu.
- Turn on **Data labels**, with **Display units: None**. Turn off the X-axis values.

**Note at the bottom**

> Monthly charts run from January 2017 to August 2018; the totals at the top cover all orders. The segment charts and the repeat-purchase rate ignore the date filter.

## 7. Test the page

1. Set the state slicer to RJ. The cards must show:

| Revenue (GMV) | Orders | Average order value | Revenue at risk | Score | Late | Canceled | Repeat |
|---|---|---|---|---|---|---|---|
| R$ 2,115,668 | 12,697 | R$ 166.63 | R$ 539,866 | 3.88 | 12.11% | 1.20% | 3.38% |

2. Clear the slicer. The cards must show the numbers in the picture at the top.
3. Save, and take a screenshot of the whole page.

## 8. Limit each team to its region

This gives the file the same access rules as the database ([security.md](../docs/security.md)). It does not change the page.

1. Copy `dim_state.parquet` and `security_user_region.parquet` into the `data` folder, replacing the old `dim_state.parquet`. Select **Home > Refresh**: `dim_state` gets a new column, `region`.
2. Load `security_user_region.parquet` as in step 2. It has 10 rows. Do not link it to another table.
3. Go to **Modeling > Manage roles** and select **New**. Name the role `Regional access`.
4. Select the table `dim_state`, then **Switch to DAX editor**, and paste:

   ```
   CONTAINS(security_user_region, security_user_region[user_email], USERPRINCIPALNAME(), security_user_region[region], [region])
   ```

5. In the same role, select the table `security_user_region` and paste:

   ```
   [user_email] = USERPRINCIPALNAME()
   ```

6. Select **Save**.
7. Go to **Modeling > View as**. Tick **Other user** and type `south@olist.example`. Tick `Regional access` too, then **OK**.
8. The cards must now show the values below, which are those that PostgreSQL gives to the same team. Before the page is finished, a table visual with the eight measures does the same.

| Other user | Revenue (GMV) | Orders | Average order value | Revenue at risk | Score | Late | Canceled | Repeat |
|---|---|---|---|---|---|---|---|---|
| `south@olist.example` | R$ 2,279,511 | 13,998 | R$ 162.85 | R$ 388,116 | 4.13 | 5.90% | 1.05% | 2.94% |
| `north@olist.example` | R$ 409,725 | 1,834 | R$ 223.41 | R$ 88,861 | 3.96 | 8.57% | 0.92% | 2.75% |
| `head.office@olist.example` | R$ 15,735,527 | 98,202 | R$ 160.24 | R$ 2,970,556 | 4.09 | 6.77% | 1.24% | 3.04% |

9. Select **Stop viewing** when you are done.

The relationships of step 3 carry the filter from `dim_state` to the orders and customers. Keep commas in the formulas, also on a computer with French settings.

## Good to know

- The date filter does not change the repeat-purchase rate or the segments. They describe a customer's whole history, as in Metabase.
- The file holds a copy of the data. It does not update when the database on the Mac changes.
- To export again after a change to the models, run `uv run --with pyarrow python -m powerbi.export` on the Mac, copy the Parquet files over the old ones on the Windows computer, and select **Refresh**. If you changed `POSTGRES_PORT`, put `PGPORT=<port>` in front of the command.
