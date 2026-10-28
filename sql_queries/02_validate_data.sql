USE fraudtrace;

GO



-- Q1: Row counts for all tables

PRINT '=== ROW COUNTS ===';

SELECT 'dim_customers' AS table_name, COUNT(*) AS rows_count FROM dim_customers

UNION ALL

SELECT 'dim_accounts', COUNT(*) FROM dim_accounts

UNION ALL

SELECT 'dim_devices', COUNT(*) FROM dim_devices

UNION ALL

SELECT 'dim_locations', COUNT(*) FROM dim_locations

UNION ALL

SELECT 'dim_time', COUNT(*) FROM dim_time

UNION ALL

SELECT 'fact_transactions', COUNT(*) FROM fact_transactions;

GO



-- Q2: Duplicate transaction IDs (must be 0)

PRINT '=== DUPLICATE CHECK ===';

SELECT COUNT(*) AS duplicate_transaction_ids

FROM (

    SELECT transaction_id

    FROM fact_transactions

    GROUP BY transaction_id

    HAVING COUNT(*) > 1

) d;

GO



-- Q3: Null foreign keys (must be 0)

PRINT '=== NULL KEY CHECK ===';

SELECT COUNT(*) AS null_key_rows

FROM fact_transactions

WHERE customer_id IS NULL

   OR account_id IS NULL

   OR time_key IS NULL

   OR device_id IS NULL

   OR location_id IS NULL;

GO



-- Q4: Non-positive amounts (must be 0)

PRINT '=== NEGATIVE AMOUNT CHECK ===';

SELECT COUNT(*) AS negative_amount_rows

FROM fact_transactions

WHERE amount <= 0;

GO



-- Q5: Fraud rate

PRINT '=== FRAUD RATE ===';

SELECT

    COUNT(*) AS total_transactions,

    SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,

    CAST(100.0 * SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct

FROM fact_transactions;

GO



-- Q6: Fraud type distribution

PRINT '=== FRAUD TYPE DISTRIBUTION ===';

SELECT

    fraud_type,

    COUNT(*) AS fraud_count

FROM fact_transactions

WHERE is_fraud = 1

GROUP BY fraud_type

ORDER BY fraud_count DESC;

GO

