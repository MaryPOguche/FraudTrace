USE fraudtrace;

GO

-- ============================================================
-- Q1: Fraud rate by country
-- ============================================================

PRINT '=== Q1: Fraud Rate by Country ===';

SELECT
    c.country,
    COUNT(*) AS transactions,
    SUM(CASE WHEN t.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN t.is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions t
JOIN dim_customers c ON t.customer_id = c.customer_id
GROUP BY c.country
ORDER BY fraud_rate_pct DESC;

GO

-- ============================================================
-- Q2: High-risk devices
-- ============================================================

PRINT '=== Q2: High-Risk Devices ===';

SELECT
    d.device_type,
    d.operating_system,
    SUM(CASE WHEN t.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count
FROM fact_transactions t
JOIN dim_devices d ON t.device_id = d.device_id
GROUP BY d.device_type, d.operating_system
ORDER BY fraud_count DESC;

GO

-- ============================================================
-- Q3: Fraud by hour of day
-- ============================================================

PRINT '=== Q3: Fraud by Hour ===';

SELECT
    DATEPART(HOUR, transaction_time) AS hour_of_day,
    COUNT(*) AS total_transactions,
    SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions
GROUP BY DATEPART(HOUR, transaction_time)
ORDER BY hour_of_day;

GO

-- ============================================================
-- Q4: Rapid transfers (5+ in 10 minutes) — rolling window function
-- ============================================================

PRINT '=== Q4: Rapid Transfers ===';

WITH transfers AS (
    SELECT
        account_id,
        transaction_id,
        transaction_time,
        LAG(transaction_time, 4) OVER (
            PARTITION BY account_id
            ORDER BY transaction_time, transaction_id
        ) AS window_start
    FROM fact_transactions
    WHERE transaction_type = 'TRANSFER'
)
SELECT
    account_id,
    window_start,
    transaction_time AS window_end,
    DATEDIFF(SECOND, window_start, transaction_time) AS window_seconds
FROM transfers
WHERE window_start IS NOT NULL
  AND DATEDIFF(SECOND, window_start, transaction_time) <= 600
ORDER BY window_seconds ASC, account_id;

GO

-- ============================================================
-- Q5: Average legitimate vs fraudulent amounts
-- ============================================================

PRINT '=== Q5: Average Amounts ===';

SELECT
    is_fraud,
    COUNT(*) AS transaction_count,
    CAST(AVG(amount) AS DECIMAL(18,2)) AS average_amount,
    CAST(SUM(amount) AS DECIMAL(18,2)) AS total_amount
FROM fact_transactions
GROUP BY is_fraud;

GO

-- ============================================================
-- Q6: Fraud rate by channel
-- ============================================================

PRINT '=== Q6: Fraud Rate by Channel ===';

SELECT
    channel,
    COUNT(*) AS transactions,
    SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions
GROUP BY channel
ORDER BY fraud_rate_pct DESC;

GO

-- ============================================================
-- Q7: Fraud by transaction type
-- ============================================================

PRINT '=== Q7: Fraud by Transaction Type ===';

SELECT
    transaction_type,
    COUNT(*) AS transactions,
    SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions
GROUP BY transaction_type
ORDER BY fraud_rate_pct DESC;

GO

-- ============================================================
-- Q8: Top 10 accounts by fraud count
-- ============================================================

PRINT '=== Q8: Top 10 Fraud Accounts ===';

SELECT TOP 10
    account_id,
    COUNT(*) AS total_transactions,
    SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count
FROM fact_transactions
WHERE is_fraud = 1
GROUP BY account_id
ORDER BY fraud_count DESC;

GO

-- ============================================================
-- Q9: Fraud by day of week
-- ============================================================

PRINT '=== Q9: Fraud by Day of Week ===';

SELECT
    t2.day_of_week,
    CASE t2.day_of_week
        WHEN 1 THEN 'Monday' WHEN 2 THEN 'Tuesday' WHEN 3 THEN 'Wednesday'
        WHEN 4 THEN 'Thursday' WHEN 5 THEN 'Friday' WHEN 6 THEN 'Saturday'
        WHEN 7 THEN 'Sunday'
    END AS day_name,
    COUNT(*) AS transactions,
    SUM(CASE WHEN t1.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN t1.is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions t1
JOIN dim_time t2 ON t1.time_key = t2.time_key
GROUP BY t2.day_of_week
ORDER BY t2.day_of_week;

GO

-- ============================================================
-- Q10: Weekend vs weekday fraud
-- ============================================================

PRINT '=== Q10: Weekend vs Weekday Fraud ===';

SELECT
    t2.is_weekend,
    CASE WHEN t2.is_weekend = 1 THEN 'Weekend' ELSE 'Weekday' END AS day_type,
    COUNT(*) AS transactions,
    SUM(CASE WHEN t1.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN t1.is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions t1
JOIN dim_time t2 ON t1.time_key = t2.time_key
GROUP BY t2.is_weekend;

GO

-- ============================================================
-- Q11: Fraud by risk profile
-- ============================================================

PRINT '=== Q11: Fraud by Risk Profile ===';

SELECT
    c.risk_profile,
    COUNT(*) AS transactions,
    SUM(CASE WHEN t.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN t.is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions t
JOIN dim_customers c ON t.customer_id = c.customer_id
GROUP BY c.risk_profile
ORDER BY fraud_rate_pct DESC;

GO

-- ============================================================
-- Q12: Fraud by age group
-- ============================================================

PRINT '=== Q12: Fraud by Age Group ===';

SELECT
    CASE
        WHEN c.age BETWEEN 18 AND 25 THEN '18-25'
        WHEN c.age BETWEEN 26 AND 35 THEN '26-35'
        WHEN c.age BETWEEN 36 AND 45 THEN '36-45'
        WHEN c.age BETWEEN 46 AND 55 THEN '46-55'
        WHEN c.age BETWEEN 56 AND 65 THEN '56-65'
        ELSE '65+'
    END AS age_group,
    COUNT(*) AS transactions,
    SUM(CASE WHEN t.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN t.is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions t
JOIN dim_customers c ON t.customer_id = c.customer_id
GROUP BY
    CASE
        WHEN c.age BETWEEN 18 AND 25 THEN '18-25'
        WHEN c.age BETWEEN 26 AND 35 THEN '26-35'
        WHEN c.age BETWEEN 36 AND 45 THEN '36-45'
        WHEN c.age BETWEEN 46 AND 55 THEN '46-55'
        WHEN c.age BETWEEN 56 AND 65 THEN '56-65'
        ELSE '65+'
    END
ORDER BY fraud_rate_pct DESC;

GO

-- ============================================================
-- Q13: Monthly fraud trend
-- ============================================================

PRINT '=== Q13: Monthly Fraud Trend ===';

SELECT
    t2.year,
    t2.month,
    COUNT(*) AS transactions,
    SUM(CASE WHEN t1.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN t1.is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions t1
JOIN dim_time t2 ON t1.time_key = t2.time_key
GROUP BY t2.year, t2.month
ORDER BY t2.year, t2.month;

GO

-- ============================================================
-- Q14: Salary day fraud vs other days
-- ============================================================

PRINT '=== Q14: Salary Day Fraud ===';

SELECT
    t2.is_salary_day,
    CASE WHEN t2.is_salary_day = 1 THEN 'Salary Day' ELSE 'Other Day' END AS day_type,
    COUNT(*) AS transactions,
    SUM(CASE WHEN t1.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN t1.is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions t1
JOIN dim_time t2 ON t1.time_key = t2.time_key
GROUP BY t2.is_salary_day;

GO

-- ============================================================
-- Q15: Amount distribution for fraud vs legit
-- ============================================================

PRINT '=== Q15: Amount Distribution ===';

SELECT
    is_fraud,
    CAST(MIN(amount) AS DECIMAL(18,2)) AS min_amount,
    CAST(AVG(amount) AS DECIMAL(18,2)) AS avg_amount,
    CAST(MAX(amount) AS DECIMAL(18,2)) AS max_amount,
    CAST(STDEV(amount) AS DECIMAL(18,2)) AS stddev_amount
FROM fact_transactions
GROUP BY is_fraud;

GO

PRINT '=== All 15 business questions completed ===';

GO
