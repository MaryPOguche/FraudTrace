import argparse
import os
import sys
import time
import warnings
from pathlib import Path

import pandas as pd
import pyodbc
from dotenv import load_dotenv

warnings.filterwarnings('ignore', message='pandas only supports SQLAlchemy.*')

# The live instance is SQLEXPRESS02 (.env); source .env so DB_SERVER is
# authoritative instead of relying on a matching hardcoded default.
load_dotenv(Path(__file__).resolve().parent.parent / '.env')

server = os.environ.get('DB_SERVER', r'localhost\SQLEXPRESS02')
database = os.environ.get('DB_DATABASE', 'fraudtrace')
driver = os.environ.get('DB_DRIVER', '{ODBC Driver 17 for SQL Server}')

EXPORTS_DIR = Path('data/exports')
CHUNK_SIZE = 200_000

EXPORT_JOBS = [
    ('vw_transactions_full', 'transactions_full.csv'),
    ('vw_fraud_summary', 'fraud_summary.csv'),
    ('vw_daily_fraud_trend', 'daily_fraud_trend.csv'),
    ('vw_fraud_by_country', 'fraud_by_country.csv'),
    ('vw_fraud_by_channel', 'fraud_by_channel.csv'),
    ('vw_fraud_by_hour', 'fraud_by_hour.csv'),
    ('vw_fraud_by_demographics', 'fraud_by_demographics.csv'),
]

# Base dimension tables, exported as-is. The views above are denormalized /
# pre-aggregated; these let the Power BI model build a proper star schema
# (fact + dims) and relate tables on the natural keys.
DIMENSION_JOBS = [
    ('dim_customers', 'dim_customers.csv'),
    ('dim_accounts', 'dim_accounts.csv'),
    ('dim_devices', 'dim_devices.csv'),
    ('dim_locations', 'dim_locations.csv'),
    ('dim_time', 'dim_time.csv'),
]

ALL_JOBS = EXPORT_JOBS + DIMENSION_JOBS


def count_rows(conn, view):
    return int(pd.read_sql(f'SELECT COUNT(*) AS n FROM {view}', conn)['n'].iloc[0])


BIT_COLUMNS = ('is_fraud', 'is_weekend', 'is_month_end', 'is_salary_day')


def normalize_bits(chunk):
    """Write SQL BIT columns as 0/1, not True/False.

    `fact_transactions.is_fraud` (and the three flags on `dim_time`) are BIT.
    pyodbc hands those back to pandas as real booleans, so a plain `to_csv`
    emits `True`/`False` into the CSV. Power BI then loads them as *text*:

        Fraud Count = SUM(transactions_full[is_fraud])   -> blank (can't sum text)
        CALCULATE(..., transactions_full[is_fraud] = 1) -> matches nothing

    which silently empties every fraud visual, including the fraud-type donut.
    The data itself is fine; only the exported literal was wrong. Coerce to
    int8 so the documented DAX works against the CSV as written.
    """
    for col in BIT_COLUMNS:
        if col not in chunk.columns:
            continue
        s = chunk[col]
        if s.dtype == bool:
            chunk[col] = s.astype('int8')
        elif s.dtype == object:
            values = set(s.dropna().unique())
            if values and values <= {'True', 'False'}:
                chunk[col] = s.map({'True': 1, 'False': 0}).astype('int8')
    return chunk


def export_view(conn, view, filename):
    target = EXPORTS_DIR / filename
    rows_written = 0
    first_chunk = True
    start = time.time()
    for chunk in pd.read_sql(f'SELECT * FROM {view}', conn, chunksize=CHUNK_SIZE):
        chunk = normalize_bits(chunk)
        encoding = 'utf-8-sig' if first_chunk else 'utf-8'
        chunk.to_csv(
            target,
            mode='w' if first_chunk else 'a',
            header=first_chunk,
            index=False,
            encoding=encoding,
        )
        rows_written += len(chunk)
        first_chunk = False
    elapsed = time.time() - start
    return rows_written, elapsed


def main():
    parser = argparse.ArgumentParser(
        description='Export FraudTrace views and dimension tables to CSV.')
    parser.add_argument(
        '--dims-only', action='store_true',
        help='Export only the base dimension tables (skip the large views).')
    args = parser.parse_args()

    jobs = DIMENSION_JOBS if args.dims_only else ALL_JOBS

    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)

    conn = pyodbc.connect(
        f'DRIVER={driver};SERVER={server};DATABASE={database};Trusted_Connection=yes;',
        timeout=30
    )
    results = []
    try:
        for view, filename in jobs:
            expected = count_rows(conn, view)
            if expected == 0:
                print(f'ABORT: {view} has 0 rows. Refusing to overwrite {filename}.')
                sys.exit(2)
            print(f'Exporting {view} -> data/exports/{filename} ({expected:,} rows)')
            written, elapsed = export_view(conn, view, filename)
            size_mb = (EXPORTS_DIR / filename).stat().st_size / 1_048_576
            status = 'OK' if written == expected else f'MISMATCH expected {expected:,}'
            results.append((view, filename, written, expected, size_mb, elapsed, status))
            print(f'  wrote {written:,} rows | {size_mb:.2f} MB | {elapsed:.1f}s | {status}')
    finally:
        conn.close()

    print('\n=== Export Summary ===')
    for view, filename, written, expected, size_mb, elapsed, status in results:
        print(f'{filename:28} {written:>10,} rows  {size_mb:>8.2f} MB  {status}')

    failed = [r for r in results if r[6] != 'OK']
    total_mb = sum(r[4] for r in results)
    print(f'\n{len(results) - len(failed)}/{len(results)} files exported, total {total_mb:.1f} MB')

    if failed:
        for view, *_ , status in failed:
            print(f'FAILED: {view}: {status}')
        sys.exit(1)

    print('All exports verified against source row counts.')


if __name__ == '__main__':
    main()
