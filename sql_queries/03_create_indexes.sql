USE fraudtrace;

GO

PRINT 'Creating indexes...';

GO

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_transactions_time')
    CREATE INDEX idx_transactions_time ON fact_transactions (transaction_time);

GO

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_transactions_account_time')
    CREATE INDEX idx_transactions_account_time ON fact_transactions (account_id, transaction_time);

GO

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_transactions_customer')
    CREATE INDEX idx_transactions_customer ON fact_transactions (customer_id);

GO

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_transactions_device')
    CREATE INDEX idx_transactions_device ON fact_transactions (device_id);

GO

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_transactions_location')
    CREATE INDEX idx_transactions_location ON fact_transactions (location_id);

GO

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_transactions_fraud')
    CREATE INDEX idx_transactions_fraud ON fact_transactions (is_fraud) WHERE is_fraud = 1;

GO

PRINT 'Updating statistics...';

GO

UPDATE STATISTICS dim_customers;
UPDATE STATISTICS dim_accounts;
UPDATE STATISTICS dim_time;
UPDATE STATISTICS dim_devices;
UPDATE STATISTICS dim_locations;
UPDATE STATISTICS fact_transactions;

GO

PRINT 'All 6 indexes created and statistics updated.';

GO
