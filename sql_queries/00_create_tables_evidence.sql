-- ============================================================
-- 00_create_tables_evidence.sql
-- DDL proof for the portfolio: creates the 6-table star schema in a
-- throwaway database named `fraudtrace_evidence`, leaving the real
-- `fraudtrace` database completely untouched.
--
-- Run in SSMS and screenshot the Messages tab (F5). The final
-- SELECT lists the 6 tables that now exist in fraudtrace_evidence.
-- ============================================================

IF DB_ID('fraudtrace_evidence') IS NULL
BEGIN
    CREATE DATABASE fraudtrace_evidence;
    PRINT 'Database fraudtrace_evidence created.';
END
ELSE
BEGIN
    PRINT 'Database fraudtrace_evidence already exists - reusing it.';
END

GO

USE fraudtrace_evidence;

GO

-- Drop in dependency order (fact first, then dimensions)
DROP TABLE IF EXISTS fact_transactions;
DROP TABLE IF EXISTS dim_accounts;
DROP TABLE IF EXISTS dim_customers;
DROP TABLE IF EXISTS dim_devices;
DROP TABLE IF EXISTS dim_locations;
DROP TABLE IF EXISTS dim_time;

GO

CREATE TABLE dim_customers (
    customer_id INT PRIMARY KEY,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    email VARCHAR(200) NOT NULL UNIQUE,
    phone VARCHAR(20) NOT NULL,
    country VARCHAR(50) NOT NULL,
    city VARCHAR(100) NOT NULL,
    age SMALLINT NOT NULL CHECK (age BETWEEN 18 AND 100),
    gender VARCHAR(10) NOT NULL CHECK (gender IN ('FEMALE', 'MALE', 'OTHER')),
    risk_profile VARCHAR(10) NOT NULL CHECK (risk_profile IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    registration_date DATE NOT NULL
);

PRINT 'Created table: dim_customers';

GO

CREATE TABLE dim_accounts (
    account_id INT PRIMARY KEY,
    customer_id INT NOT NULL FOREIGN KEY REFERENCES dim_customers(customer_id),
    account_type VARCHAR(10) NOT NULL CHECK (account_type IN ('SAVINGS', 'CHECKING', 'BUSINESS', 'WALLET')),
    currency CHAR(3) NOT NULL,
    balance DECIMAL(18,2) NOT NULL CHECK (balance >= 0),
    status VARCHAR(10) NOT NULL CHECK (status IN ('ACTIVE', 'DORMANT', 'BLOCKED')),
    open_date DATE NOT NULL,
    avg_transaction_amount DECIMAL(18,2) NOT NULL CHECK (avg_transaction_amount > 0)
);

PRINT 'Created table: dim_accounts';

GO

CREATE TABLE dim_time (
    time_key INT PRIMARY KEY,
    full_date DATE NOT NULL UNIQUE,
    year SMALLINT NOT NULL,
    quarter SMALLINT NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    month SMALLINT NOT NULL CHECK (month BETWEEN 1 AND 12),
    day SMALLINT NOT NULL CHECK (day BETWEEN 1 AND 31),
    day_of_week SMALLINT NOT NULL CHECK (day_of_week BETWEEN 1 AND 7),
    is_weekend BIT NOT NULL,
    is_month_end BIT NOT NULL,
    is_salary_day BIT NOT NULL
);

PRINT 'Created table: dim_time';

GO

CREATE TABLE dim_devices (
    device_id INT PRIMARY KEY,
    device_type VARCHAR(10) NOT NULL CHECK (device_type IN ('MOBILE', 'DESKTOP', 'TABLET')),
    operating_system VARCHAR(20) NOT NULL,
    browser VARCHAR(20) NOT NULL
);

PRINT 'Created table: dim_devices';

GO

CREATE TABLE dim_locations (
    location_id INT PRIMARY KEY,
    city VARCHAR(100) NOT NULL,
    country VARCHAR(50) NOT NULL,
    region VARCHAR(50) NOT NULL,
    timezone VARCHAR(50) NOT NULL
);

PRINT 'Created table: dim_locations';

GO

CREATE TABLE fact_transactions (
    transaction_id BIGINT PRIMARY KEY,
    customer_id INT NOT NULL FOREIGN KEY REFERENCES dim_customers(customer_id),
    account_id INT NOT NULL FOREIGN KEY REFERENCES dim_accounts(account_id),
    time_key INT NOT NULL FOREIGN KEY REFERENCES dim_time(time_key),
    transaction_time DATETIME2 NOT NULL,
    device_id INT NOT NULL FOREIGN KEY REFERENCES dim_devices(device_id),
    location_id INT NOT NULL FOREIGN KEY REFERENCES dim_locations(location_id),
    amount DECIMAL(18,2) NOT NULL CHECK (amount > 0),
    transaction_type VARCHAR(15) NOT NULL CHECK (transaction_type IN ('TRANSFER', 'PAYMENT', 'WITHDRAWAL', 'DEPOSIT', 'AIRTIME', 'BILL_PAYMENT')),
    channel VARCHAR(15) NOT NULL CHECK (channel IN ('MOBILE', 'USSD', 'WEB', 'ATM', 'POS', 'BANK_TRANSFER')),
    merchant VARCHAR(100),
    is_fraud BIT NOT NULL DEFAULT 0,
    fraud_type VARCHAR(20) CHECK (fraud_type IN ('RAPID_TRANSFER', 'SHARED_DEVICE', 'UNUSUAL_AMOUNT', 'OFF_HOURS', 'SALARY_CYCLE', 'IMPOSSIBLE_TRAVEL') OR fraud_type IS NULL),
    CHECK ((is_fraud = 1 AND fraud_type IS NOT NULL) OR (is_fraud = 0 AND fraud_type IS NULL))
);

PRINT 'Created table: fact_transactions';

GO

PRINT 'All 6 tables created successfully in fraudtrace_evidence.';

GO

-- Proof: list the tables that now exist (expect exactly 6 rows)
SELECT name AS table_name, create_date
FROM sys.tables
ORDER BY name;

GO

-- Reminder: this throwaway database can be dropped when done:
--   USE master;
--   DROP DATABASE fraudtrace_evidence;
