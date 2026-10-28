"""Rebuild the fraudtrace database end to end and emit validation evidence.

Usage (from repo root):
    python src/rebuild_database.py                  # full rebuild
    python src/rebuild_database.py --evidence-only  # verify existing DB + write evidence

Steps: create database -> create tables -> bulk load CSVs -> create indexes
-> verify row counts and integrity -> write 3 evidence PNGs to portfolio/evidence/.
With --evidence-only the load steps are skipped and only verify + evidence run.
"""

import argparse
import os
import re
import sys
from pathlib import Path

import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pyodbc
from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = REPO_ROOT / 'sql_queries'
DATA_DIR = REPO_ROOT / 'data' / 'raw'
EVIDENCE_DIR = REPO_ROOT / 'portfolio' / 'evidence'

load_dotenv(REPO_ROOT / '.env')

SERVER = os.environ.get('DB_SERVER', r'localhost\SQLEXPRESS02')
DATABASE = os.environ.get('DB_DATABASE', 'fraudtrace')
DRIVER = os.environ.get('DB_DRIVER', '{ODBC Driver 17 for SQL Server}')

RED = '#b91c1c'
BLUE = '#1e40af'
GREY = '#6b7280'
GREEN = '#15803d'

EXPECTED_COUNTS = {
    'dim_customers': 10000,
    'dim_accounts': 15000,
    'dim_devices': 20000,
    'dim_locations': 500,
    'dim_time': 1095,
    'fact_transactions': 1000000,
}

EXPECTED_FRAUD_COUNT = 29907
EXPECTED_FRAUD_RATE = 2.99


def connect(database):
    return pyodbc.connect(
        f'DRIVER={DRIVER};SERVER={SERVER};DATABASE={database};'
        'Trusted_Connection=yes;',
        timeout=30,
    )


def split_batches(text):
    return [b for b in re.split(r'(?im)^[ \t]*GO[ \t]*$', text) if b.strip()]


def run_script(conn, filename):
    path = SQL_DIR / filename
    sql = path.read_text(encoding='utf-8')
    sql = sql.replace('__DATA_DIR__', str(DATA_DIR).replace('\\', '/'))
    batches = split_batches(sql)
    for i, batch in enumerate(batches, 1):
        try:
            conn.cursor().execute(batch)
        except pyodbc.Error as exc:
            raise SystemExit(
                f'FAILED in {filename} batch {i}/{len(batches)}:\n{exc}'
            )
    print(f'  {filename}: {len(batches)} batches executed')


def create_database():
    conn = connect('master')
    conn.autocommit = True
    row = conn.cursor().execute(
        f"SELECT name FROM sys.databases WHERE name = '{DATABASE}'"
    ).fetchone()
    if row:
        print(f'  database {DATABASE} already exists')
    else:
        conn.cursor().execute(f'CREATE DATABASE {DATABASE}')
        print(f'  database {DATABASE} created')
    conn.close()


def check_source_files():
    missing = [f for f in [
        'customers.csv', 'accounts.csv', 'devices.csv',
        'locations.csv', 'time.csv', 'transactions.csv',
    ] if not (DATA_DIR / f).exists()]
    if missing:
        raise SystemExit(f'FAILED: missing source CSVs: {missing}')
    for f in ['transactions.csv']:
        size = (DATA_DIR / f).stat().st_size
        if size < 1000:
            raise SystemExit(
                f'FAILED: {f} is only {size} bytes - likely a OneDrive '
                'placeholder. Open the file in Explorer and wait to sync.'
            )
    print(f'  all 6 source CSVs present in {DATA_DIR}')


def verify(conn):
    results = []

    counts = pd.read_sql(
        'SELECT \'dim_customers\' AS table_name, COUNT(*) AS rows_count FROM dim_customers '
        'UNION ALL SELECT \'dim_accounts\', COUNT(*) FROM dim_accounts '
        'UNION ALL SELECT \'dim_devices\', COUNT(*) FROM dim_devices '
        'UNION ALL SELECT \'dim_locations\', COUNT(*) FROM dim_locations '
        'UNION ALL SELECT \'dim_time\', COUNT(*) FROM dim_time '
        'UNION ALL SELECT \'fact_transactions\', COUNT(*) FROM fact_transactions',
        conn,
    )
    for _, r in counts.iterrows():
        expected = EXPECTED_COUNTS[r['table_name']]
        results.append((r['table_name'], int(r['rows_count']), expected,
                        int(r['rows_count']) == expected))

    dups = int(pd.read_sql(
        'SELECT COUNT(*) AS n FROM (SELECT transaction_id FROM fact_transactions '
        'GROUP BY transaction_id HAVING COUNT(*) > 1) d', conn
    )['n'].iloc[0])
    nulls = int(pd.read_sql(
        'SELECT COUNT(*) AS n FROM fact_transactions WHERE customer_id IS NULL '
        'OR account_id IS NULL OR time_key IS NULL OR device_id IS NULL '
        'OR location_id IS NULL', conn
    )['n'].iloc[0])
    results.append(('duplicate_transaction_ids', dups, 0, dups == 0))
    results.append(('null_key_rows', nulls, 0, nulls == 0))

    neg = int(pd.read_sql(
        'SELECT COUNT(*) AS n FROM fact_transactions WHERE amount <= 0', conn
    )['n'].iloc[0])
    results.append(('negative_amount_rows', neg, 0, neg == 0))

    rate = pd.read_sql(
        'SELECT COUNT(*) AS total_transactions, '
        'SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count, '
        'CAST(100.0 * SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) '
        'AS DECIMAL(5,2)) AS fraud_rate_pct FROM fact_transactions', conn
    )
    total = int(rate['total_transactions'].iloc[0])
    fraud = int(rate['fraud_count'].iloc[0])
    pct = float(rate['fraud_rate_pct'].iloc[0])
    results.append(('total_transactions', total, 1000000, total == 1000000))
    results.append(('fraud_count', fraud, EXPECTED_FRAUD_COUNT,
                    fraud == EXPECTED_FRAUD_COUNT))
    results.append(('fraud_rate_pct', pct, EXPECTED_FRAUD_RATE,
                    abs(pct - EXPECTED_FRAUD_RATE) < 0.01))

    types = pd.read_sql(
        'SELECT fraud_type, COUNT(*) AS fraud_count FROM fact_transactions '
        'WHERE is_fraud = 1 GROUP BY fraud_type ORDER BY fraud_count DESC', conn
    )
    return results, counts, types, total, fraud, pct


def style_axis(ax, title):
    ax.set_title(title, fontsize=13, fontweight='bold', color='#111827', pad=18)
    ax.axis('off')


def draw_table(ax, df, title, col_colors=None, number_formats=None):
    col_colors = col_colors or {}
    number_formats = number_formats or {}
    style_axis(ax, title)
    tbl = ax.table(
        cellText=df.astype(str).values,
        colLabels=list(df.columns),
        loc='center',
        cellLoc='left',
        colLoc='left',
    )
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(11)
    tbl.scale(1, 1.7)
    ncols = len(df.columns)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor('#e5e7eb')
        cell.set_linewidth(0.8)
        if r == 0:
            cell.set_facecolor('#f3f4f6')
            cell.set_text_props(weight='bold', color='#111827')
        else:
            cell.set_facecolor('#ffffff' if r % 2 else '#fafafa')
        if c in col_colors and r > 0:
            cell.set_text_props(color=col_colors[c], weight='bold')
    tbl.auto_set_column_width(col=list(range(ncols)))
    return tbl


def save_evidence(counts, dups, nulls, total, fraud, pct, types, results):
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

    # 1. row counts
    df1 = counts.copy()
    df1.columns = ['table_name', 'rows_count']
    df1['expected'] = df1['table_name'].map(EXPECTED_COUNTS)
    df1['status'] = [
        'PASS' if a == b else 'FAIL' for a, b in zip(df1['rows_count'], df1['expected'])
    ]
    df1['rows_count'] = df1['rows_count'].map(lambda v: f'{v:,}')
    df1['expected'] = df1['expected'].map(lambda v: f'{v:,}')
    fig, ax = plt.subplots(figsize=(9, 4.4))
    draw_table(ax, df1, '01 - Table Row Counts  (fraudtrace)',
               col_colors={3: GREEN})
    fig.text(0.5, 0.015, 'Source: sql_queries/00_create_tables.sql + 01_load_data.sql',
             ha='center', fontsize=8, color=GREY)
    fig.savefig(EVIDENCE_DIR / '01_row_counts.png', dpi=160, bbox_inches='tight')
    plt.close(fig)

    # 2. duplicates + nulls
    df2 = pd.DataFrame({
        'check': ['duplicate_transaction_ids', 'null_key_rows'],
        'result': [f'{dups:,}', f'{nulls:,}'],
        'expected': ['0', '0'],
        'status': ['PASS' if dups == 0 else 'FAIL', 'PASS' if nulls == 0 else 'FAIL'],
    })
    fig, ax = plt.subplots(figsize=(9, 2.6))
    draw_table(ax, df2, '02 - Integrity Checks  (must be zero)',
               col_colors={1: GREEN, 3: GREEN})
    fig.text(0.5, 0.02, 'Source: sql_queries/02_validate_data.sql (Q2, Q3)',
             ha='center', fontsize=8, color=GREY)
    fig.savefig(EVIDENCE_DIR / '02_duplicates_and_nulls.png', dpi=160,
                bbox_inches='tight')
    plt.close(fig)

    # 3. fraud rate + type distribution
    df3 = pd.DataFrame({
        'metric': ['total_transactions', 'fraud_count', 'fraud_rate_pct'],
        'value': [f'{total:,}', f'{fraud:,}', f'{pct}%'],
    })
    df3b = types.copy()
    df3b.columns = ['fraud_type', 'fraud_count']
    df3b['pct_of_fraud'] = (
        df3b['fraud_count'] / df3b['fraud_count'].sum() * 100
    ).round(2)
    df3b['fraud_count'] = df3b['fraud_count'].map(lambda v: f'{v:,}')
    df3b['pct_of_fraud'] = df3b['pct_of_fraud'].map(lambda v: f'{v}%')

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 6.4))
    draw_table(ax1, df3, '03a - Fraud Rate', col_colors={1: RED})
    draw_table(ax2, df3b, '03b - Fraud Type Distribution', col_colors={1: RED})
    fig.text(0.5, 0.01, 'Source: sql_queries/02_validate_data.sql (Q4, Q5)',
             ha='center', fontsize=8, color=GREY)
    fig.tight_layout(rect=[0, 0.02, 1, 1])
    fig.savefig(EVIDENCE_DIR / '03_fraud_rate_and_types.png', dpi=160,
                bbox_inches='tight')
    plt.close(fig)

    print(f'  wrote 3 PNGs to {EVIDENCE_DIR}')


def report(conn):
    results, counts, types, total, fraud, pct = verify(conn)
    conn.close()

    width = max(len(r[0]) for r in results)
    all_pass = True
    print()
    for name, actual, expected, ok in results:
        all_pass &= ok
        print(f'  {name:<{width}}  {str(actual):>12}  '
              f'{"PASS" if ok else "FAIL"}  (expected {expected})')

    print(f'\n  fraud rate {pct}% - fraud types: '
          f'{", ".join(f"{r.fraud_type} {r.fraud_count:,}" for r in types.itertuples())}')

    print('\n7. evidence')
    save_evidence(counts, dict((r[0], r[1]) for r in results)['duplicate_transaction_ids'],
                  dict((r[0], r[1]) for r in results)['null_key_rows'],
                  total, fraud, pct, types, results)

    return all_pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--evidence-only', action='store_true',
        help='skip the rebuild and only verify + write evidence PNGs '
             'against the existing database',
    )
    args = parser.parse_args()

    if args.evidence_only:
        print(f'Generating evidence from existing {DATABASE} on {SERVER}\n')
        ok = report(connect(DATABASE))
        if not ok:
            print('\nEVIDENCE COMPLETED WITH FAILURES')
            return 1
        print('\nEVIDENCE OK - all checks passed')
        return 0

    print(f'Rebuilding {DATABASE} on {SERVER}\n')

    print('1. source CSVs')
    check_source_files()

    print('2. database')
    create_database()

    print('3. schema')
    conn = connect(DATABASE)
    conn.autocommit = True
    run_script(conn, '00_create_tables.sql')

    print('4. load (1M rows, expect ~10 min)')
    run_script(conn, '01_load_data.sql')

    print('5. indexes')
    run_script(conn, '03_create_indexes.sql')

    print('6. verify')
    ok = report(conn)

    if not ok:
        print('\nREBUILD COMPLETED WITH FAILURES')
        return 1
    print('\nREBUILD OK - all checks passed')
    return 0


if __name__ == '__main__':
    sys.exit(main())
