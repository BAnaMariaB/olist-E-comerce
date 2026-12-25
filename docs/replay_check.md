# Monthly replay: the evidence

Written by `make replay`. Do not edit by hand. [monthly_replay.md](monthly_replay.md) explains the method.

| Check | Result |
|---|---|
| State of each order after the last batch, against the original export | 99,441 orders, all equal |
| `fct_orders`: replayed month by month, against one full rebuild | 99,441 rows, 0 only in the replayed table, 0 only in the rebuilt one |
| `fct_order_items`: replayed month by month, against one full rebuild | 112,650 rows, 0 only in the replayed table, 0 only in the rebuilt one |
| 2017-09 and 2018-10 loaded and built a second time | No row changed in the 15 tables compared |
| Orders carrying a date later than the end of their batch | 0 |
| Tests run after each of the 26 batches | No failure |

Whole replay: 5.9 minutes. Synthetic accounts: 10,306 versions of 3,095 accounts, 620 of them with more than one manager over time.

## Batch by batch

*Changed orders* arrived in an earlier month and came back because they were approved, shipped or delivered. The account columns are synthetic.

| Batch | New orders | Changed orders | Reviews | New account versions | Orders so far | Revenue so far, BRL |
|---|---|---|---|---|---|---|
| 2016-09 | 4 | 0 | 0 | 138 | 4 | 143.46 |
| 2016-10 | 324 | 3 | 179 | 134 | 328 | 51,634.21 |
| 2016-11 | 0 | 65 | 101 | 28 | 328 | 51,634.21 |
| 2016-12 | 1 | 3 | 45 | 155 | 329 | 51,653.83 |
| 2017-01 | 800 | 0 | 239 | 370 | 1,129 | 182,364.28 |
| 2017-02 | 1,780 | 458 | 1,412 | 423 | 2,909 | 467,749.04 |
| 2017-03 | 2,682 | 765 | 2,482 | 372 | 5,591 | 889,747.78 |
| 2017-04 | 2,404 | 890 | 2,055 | 315 | 7,995 | 1,292,789.47 |
| 2017-05 | 3,700 | 1,371 | 3,710 | 326 | 11,695 | 1,876,740.19 |
| 2017-06 | 3,245 | 1,162 | 3,440 | 293 | 14,940 | 2,380,897.59 |
| 2017-07 | 4,026 | 1,053 | 3,503 | 378 | 18,966 | 2,953,213.68 |
| 2017-08 | 4,331 | 1,466 | 4,503 | 453 | 23,297 | 3,614,451.44 |
| 2017-09 | 4,285 | 1,390 | 4,199 | 456 | 27,582 | 4,322,453.54 |
| 2017-10 | 4,631 | 1,575 | 4,424 | 492 | 32,213 | 5,092,455.31 |
| 2017-11 | 7,544 | 1,560 | 4,786 | 560 | 39,757 | 6,246,341.96 |
| 2017-12 | 5,673 | 4,019 | 7,982 | 442 | 45,430 | 7,132,729.44 |
| 2018-01 | 7,269 | 2,456 | 6,178 | 527 | 52,699 | 8,227,667.19 |
| 2018-02 | 6,728 | 2,853 | 6,101 | 528 | 59,427 | 9,197,713.04 |
| 2018-03 | 7,211 | 3,465 | 7,801 | 564 | 66,638 | 10,361,712.05 |
| 2018-04 | 6,939 | 3,698 | 7,290 | 648 | 73,577 | 11,494,922.82 |
| 2018-05 | 6,873 | 2,741 | 7,456 | 700 | 80,450 | 12,666,704.04 |
| 2018-06 | 6,167 | 2,423 | 6,715 | 686 | 86,617 | 13,691,223.29 |
| 2018-07 | 6,292 | 1,687 | 5,623 | 661 | 92,909 | 14,713,707.09 |
| 2018-08 | 6,512 | 2,010 | 8,981 | 560 | 99,421 | 15,735,360.57 |
| 2018-09 | 16 | 56 | 15 | 97 | 99,437 | 15,735,527.03 |
| 2018-10 | 4 | 3 | 4 | 0 | 99,441 | 15,735,527.03 |
