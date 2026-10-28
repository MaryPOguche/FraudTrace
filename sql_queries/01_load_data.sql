USE fraudtrace;

GO

SET NOCOUNT ON;

PRINT 'Clearing existing data...';

TRUNCATE TABLE fact_transactions;

DELETE FROM dim_accounts;

DELETE FROM dim_customers;

DELETE FROM dim_devices;

DELETE FROM dim_locations;

DELETE FROM dim_time;

GO

PRINT 'Loading dim_customers...';

BULK INSERT dim_customers

FROM '__DATA_DIR__/customers.csv'

WITH (

    FORMAT='CSV',

    FIRSTROW=2,

    FIELDTERMINATOR=',',

    ROWTERMINATOR='0x0a',

    TABLOCK

);

PRINT 'COPY ' + CAST(@@ROWCOUNT AS VARCHAR(10));

GO

PRINT 'Loading dim_accounts...';

BULK INSERT dim_accounts

FROM '__DATA_DIR__/accounts.csv'

WITH (

    FORMAT='CSV',

    FIRSTROW=2,

    FIELDTERMINATOR=',',

    ROWTERMINATOR='0x0a',

    TABLOCK

);

PRINT 'COPY ' + CAST(@@ROWCOUNT AS VARCHAR(10));

GO

PRINT 'Loading dim_devices...';

BULK INSERT dim_devices

FROM '__DATA_DIR__/devices.csv'

WITH (

    FORMAT='CSV',

    FIRSTROW=2,

    FIELDTERMINATOR=',',

    ROWTERMINATOR='0x0a',

    TABLOCK

);

PRINT 'COPY ' + CAST(@@ROWCOUNT AS VARCHAR(10));

GO

PRINT 'Loading dim_locations...';

BULK INSERT dim_locations

FROM '__DATA_DIR__/locations.csv'

WITH (

    FORMAT='CSV',

    FIRSTROW=2,

    FIELDTERMINATOR=',',

    ROWTERMINATOR='0x0a',

    TABLOCK

);

PRINT 'COPY ' + CAST(@@ROWCOUNT AS VARCHAR(10));

GO

PRINT 'Loading dim_time (1,095 rows)...';

BULK INSERT dim_time

FROM '__DATA_DIR__/time.csv'

WITH (

    FORMAT='CSV',

    FIRSTROW=2,

    FIELDTERMINATOR=',',

    ROWTERMINATOR='0x0a',

    TABLOCK

);

PRINT 'COPY ' + CAST(@@ROWCOUNT AS VARCHAR(10));

GO

PRINT 'Loading fact_transactions (1M rows)...';

BULK INSERT fact_transactions

FROM '__DATA_DIR__/transactions.csv'

WITH (

    FORMAT='CSV',

    FIRSTROW=2,

    FIELDTERMINATOR=',',

    ROWTERMINATOR='0x0a',

    TABLOCK

);

PRINT 'COPY ' + CAST(@@ROWCOUNT AS VARCHAR(10));

GO

PRINT 'All data loaded successfully.';

GO