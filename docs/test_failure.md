# One failure, start to finish

Run on 2026-12-25 on the full Olist data, in a copy of the project. [test_proof.md](test_proof.md) covers every other test.

## The mistake

The geolocation file has 1,000,163 rows for about 19,000 zip codes. `int_zip_places` keeps one row per zip code. Removing `distinct on` makes it keep every spelling of every city:

```diff
 -- dbt/models/intermediate/int_zip_places.sql
-select distinct on (zip_code_prefix)
+select
```

The SQL still runs without an error.

## What it would have cost

| | Correct | With the mistake |
|---|---|---|
| Rows in `dim_geography` | 19,177 | 43,161 |
| Revenue, after joining orders to `dim_geography` | BRL 15,735,527.03 | BRL 39,495,097.55 |

## What the tests said

The unit test failed first, so `dbt build` skipped that model and the 11 steps that depend on it. `dim_geography` would have kept its last good version:

```
124 of 329 FAIL 1 int_zip_places::each_zip_prefix_has_one_place ... [FAIL 1 in 0.37s]

actual differs from expected:

@@ ,zip_code_prefix,city          ,state
   ,01001          ,sao paulo     ,SP
+++,01001          ,são paulo     ,SP
+++,20010          ,rio           ,RJ
   ,20010          ,rio de janeiro,RJ

Done. PASS=312 WARN=4 ERROR=1 SKIP=12 NO-OP=0 REUSED=0 TOTAL=329
```

Building the models anyway (`dbt run`, then `dbt test`) shows that three more tests catch it:

```
FAIL 1      joins_keep_every_row
FAIL 16039  unique_dim_geography_zip_code_prefix
FAIL 16039  unique_int_zip_places_zip_code_prefix
FAIL 1      int_zip_places::each_zip_prefix_has_one_place
```

`FAIL 16039` means that 16,039 zip codes had more than one row.

## The fix

Put `distinct on (zip_code_prefix)` back. The next build gave 325 passes, 4 expected warnings and no error.

**What this showed:** the revenue tests stayed green, because no mart joins revenue to `dim_geography`. The error would have appeared only in a dashboard. That is why row counts are tested after every join, and not only totals.
