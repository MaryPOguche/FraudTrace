# FraudTrace - Index Performance Notes

Generated 2026-11-23 against the live `fraudtrace` database on `localhost\SQLEXPRESS02`.

## Environment

| Item | Value |
|---|---|
| SQL Server | Microsoft SQL Server 2025 (RTM) - 17.0.1000.7 (X64) |
| Database | `fraudtrace` |
| `fact_transactions` rows | 1,000,000 |
| Fraud rows (`is_fraud = 1`) | 29,907 |
| Indexes under test | the six nonclustered indexes in `sql_queries/03_create_indexes.sql` |
| Benchmark query | account + date-window lookup (below) |

The clustered primary key on `transaction_id` stays in place in both runs;
"before indexes" means before the six nonclustered indexes are added.

## Query

```sql
-- FT_BENCH_LOOKUP (indexed account + date-window lookup)
SELECT
    account_id,
    COUNT(*) AS transactions,
    SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*)
         AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions
WHERE account_id = 14559
  AND transaction_time >= '2025-01-01'
GROUP BY account_id
```

## Method

1. `ALTER INDEX ... DISABLE` on all six nonclustered indexes for the baseline
   (a reversal of `sql_queries/03_create_indexes.sql`, not a table rebuild).
2. `DBCC DROPCLEANBUFFERS` + `DBCC FREEPROCCACHE` before each of three runs;
   reported wall clock and server-side figures are the medians of those runs.
3. Server-side elapsed time, CPU time and logical reads are per-run deltas from
   `sys.dm_exec_query_stats`, since the cache is cleared before each run.
4. The actual plan is captured with `SET STATISTICS XML ON`; the PNGs are rendered
   from that XML, and the raw `.sqlplan` files are kept alongside them.
5. `ALTER INDEX ... REBUILD` + `UPDATE STATISTICS` restore the indexed state,
   and steps 2-4 are repeated. The script restores the original index state in
   a `finally` block if anything fails.

## Results

| Metric | Before indexes | After indexes | Change |
|---|---:|---:|---|
| Median wall clock (ms) | 262 | 25 | 10.5x faster |
| Median server elapsed (ms) | 256 | 21 | 12.5x faster |
| Median CPU time (ms) | 144 | 6 |  |
| Median logical reads / execution | 10,028 | 361 | 28x fewer |

| Phase | Plan operators |
|---|---|
| Before | Compute Scalar -> Compute Scalar -> Stream Aggregate -> Compute Scalar -> Clustered Index Scan |
| After | Compute Scalar -> Compute Scalar -> Stream Aggregate -> Compute Scalar -> Nested Loops -> Index Seek -> Clustered Index Seek |

The query returned 1 row(s) in each run.

## Observations

- Without `idx_transactions_account_time`, SQL Server scans the clustered index
  to find the rows for one account in the date window; with it, the plan seeks
  the composite `(account_id, transaction_time)` index and uses key lookups for
  `is_fraud`, reading far fewer pages.
- Median wall clock improved from 262 ms to
  25 ms (10.5x). Logical reads per execution fell
  from 10,028 to 361
  (28x).
- Timings are from a local SQL Server instance with synthetic data and a cold
  buffer cache; rerun on your hardware before quoting them elsewhere. In SQL
  Server the equivalent of `EXPLAIN` is the actual execution plan.

## Artifacts

- `portfolio/evidence/04_explain_before_indexes.png`
- `portfolio/evidence/05_explain_after_indexes.png`
- `portfolio/evidence/04_explain_before_indexes.sqlplan` (+ `.xml`, `.txt`)
- `portfolio/evidence/05_explain_after_indexes.sqlplan` (+ `.xml`, `.txt`)
- `portfolio/evidence/explain_plans.html` (opens in a browser without SSMS)

Reproduce with `python src/benchmark_indexes.py` from the repository root.
