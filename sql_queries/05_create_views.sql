USE fraudtrace;
GO

-- ============================================================
-- View 1: vw_transactions_full
-- Denormalized fact + all dimensions (1M rows)
-- Power BI main table - no relationships needed
-- ============================================================
CREATE OR ALTER VIEW vw_transactions_full AS
SELECT
    t.transaction_id,
    t.amount,
    t.transaction_type,
    t.channel,
    t.merchant,
    t.is_fraud,
    t.fraud_type,
    t.transaction_time,
    c.customer_id,
    c.first_name,
    c.last_name,
    c.country AS customer_country,
    c.city AS customer_city,
    c.age,
    c.gender,
    c.risk_profile,
    a.account_id,
    a.account_type,
    a.currency,
    a.balance,
    a.status AS account_status,
    tm.time_key,
    tm.full_date,
    tm.year,
    tm.quarter,
    tm.month,
    tm.day,
    tm.day_of_week,
    tm.is_weekend,
    tm.is_month_end,
    tm.is_salary_day,
    d.device_type,
    d.operating_system,
    d.browser,
    l.location_id,
    l.city AS transaction_city,
    l.country AS transaction_country,
    l.region,
    l.timezone
FROM fact_transactions t
JOIN dim_customers c ON t.customer_id = c.customer_id
JOIN dim_accounts a ON t.account_id = a.account_id
JOIN dim_time tm ON t.time_key = tm.time_key
JOIN dim_devices d ON t.device_id = d.device_id
JOIN dim_locations l ON t.location_id = l.location_id;
GO

-- ============================================================
-- View 2: vw_fraud_summary
-- Single-row KPI table for Executive Summary page
-- ============================================================
CREATE OR ALTER VIEW vw_fraud_summary AS
SELECT
    COUNT(*) AS total_transactions,
    SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct,
    CAST(SUM(amount) AS DECIMAL(18,2)) AS total_amount,
    CAST(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END) AS DECIMAL(18,2)) AS fraud_amount,
    CAST(AVG(amount) AS DECIMAL(18,2)) AS avg_transaction_amount,
    COUNT(DISTINCT customer_id) AS unique_customers,
    COUNT(DISTINCT account_id) AS unique_accounts
FROM fact_transactions;
GO

-- ============================================================
-- View 3: vw_daily_fraud_trend
-- Daily aggregation for trend line chart
-- ============================================================
CREATE OR ALTER VIEW vw_daily_fraud_trend AS
SELECT
    tm.full_date,
    tm.year,
    tm.month,
    COUNT(*) AS total_transactions,
    SUM(CASE WHEN t.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN t.is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct,
    CAST(SUM(t.amount) AS DECIMAL(18,2)) AS total_amount
FROM fact_transactions t
JOIN dim_time tm ON t.time_key = tm.time_key
GROUP BY tm.full_date, tm.year, tm.month;
GO

-- ============================================================
-- View 4: vw_fraud_by_country
-- Country-level fraud rates for map/visual
-- ============================================================
CREATE OR ALTER VIEW vw_fraud_by_country AS
SELECT
    c.country,
    COUNT(*) AS total_transactions,
    SUM(CASE WHEN t.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN t.is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct,
    CAST(SUM(t.amount) AS DECIMAL(18,2)) AS total_amount,
    CAST(AVG(t.amount) AS DECIMAL(18,2)) AS avg_amount,
    COUNT(DISTINCT t.customer_id) AS unique_customers
FROM fact_transactions t
JOIN dim_customers c ON t.customer_id = c.customer_id
GROUP BY c.country;
GO

-- ============================================================
-- View 5: vw_fraud_by_channel
-- Channel-level fraud breakdown
-- ============================================================
CREATE OR ALTER VIEW vw_fraud_by_channel AS
SELECT
    t.channel,
    COUNT(*) AS total_transactions,
    SUM(CASE WHEN t.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN t.is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct,
    CAST(SUM(t.amount) AS DECIMAL(18,2)) AS total_amount
FROM fact_transactions t
GROUP BY t.channel;
GO

-- ============================================================
-- View 6: vw_fraud_by_hour
-- Hourly fraud distribution
-- ============================================================
CREATE OR ALTER VIEW vw_fraud_by_hour AS
SELECT
    DATEPART(HOUR, t.transaction_time) AS hour_of_day,
    COUNT(*) AS total_transactions,
    SUM(CASE WHEN t.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN t.is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions t
GROUP BY DATEPART(HOUR, t.transaction_time);
GO

-- ============================================================
-- View 7: vw_fraud_by_demographics
-- Age group, gender, risk profile fraud rates
-- ============================================================
CREATE OR ALTER VIEW vw_fraud_by_demographics AS
SELECT
    c.risk_profile,
    c.gender,
    CASE
        WHEN c.age BETWEEN 18 AND 25 THEN '18-25'
        WHEN c.age BETWEEN 26 AND 35 THEN '26-35'
        WHEN c.age BETWEEN 36 AND 45 THEN '36-45'
        WHEN c.age BETWEEN 46 AND 55 THEN '46-55'
        WHEN c.age BETWEEN 56 AND 65 THEN '56-65'
        ELSE '65+'
    END AS age_group,
    COUNT(*) AS total_transactions,
    SUM(CASE WHEN t.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN t.is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions t
JOIN dim_customers c ON t.customer_id = c.customer_id
GROUP BY c.risk_profile, c.gender,
    CASE
        WHEN c.age BETWEEN 18 AND 25 THEN '18-25'
        WHEN c.age BETWEEN 26 AND 35 THEN '26-35'
        WHEN c.age BETWEEN 36 AND 45 THEN '36-45'
        WHEN c.age BETWEEN 46 AND 55 THEN '46-55'
        WHEN c.age BETWEEN 56 AND 65 THEN '56-65'
        ELSE '65+'
    END;
GO

PRINT 'All 7 views created successfully.';
GO
