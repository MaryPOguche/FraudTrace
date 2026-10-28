"""Build a small, self-consistent sample export for fast Power BI iteration.

Build a fast-iteration subset of the Power BI exports, then swap to the full
data once the report works.

Why it reads CSVs rather than SQL
---------------------------------
`transactions_full.csv` is ~238 MB. Power BI Desktop needs roughly 2 GB of RAM
to load it, which is painful on a small machine. This script streams that file
in chunks and recomputes every aggregate over the *same* subset, so the sample
is internally consistent: the fraud count, the rate and the country/hour/channel
breakdowns all describe the same 200,000 rows.

Memory
------
Rows are processed in chunks and only the aggregate counters are carried
forward, so peak usage stays near one chunk (~200k rows) regardless of file
size. Nothing accumulates a 1M-row frame.

Usage
-----
    python src/make_sample_exports.py              # 200,000 rows (default)
    python src/make_sample_exports.py --rows 50000
    python src/make_sample_exports.py --out-dir data/exports/sample
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'src'))

DEFAULT_SOURCE = ROOT / 'data' / 'exports'
DEFAULT_OUT = ROOT / 'data' / 'exports' / 'sample'
CHUNK = 100_000

# The six-hour forensic hotspot: the sample must keep 2-4 AM for the
# OFF_HOURS pattern to be visible at all.
AGE_GROUPS = ['18-25', '26-35', '36-45', '46-55', '56-65', '65+']


def age_group(age):
    for lo, hi, label in [(18, 25, '18-25'), (26, 35, '26-35'), (36, 45, '36-45'),
                          (46, 55, '46-55'), (56, 65, '56-65')]:
        if lo <= age <= hi:
            return label
    return '65+'


def rate(fraud, total):
    return round(100.0 * fraud / total, 2) if total else 0.0


class Agg:
    """Accumulates the six aggregate tables in O(distinct keys) memory."""

    def __init__(self):
        self.total = 0
        self.fraud = 0
        self.total_amount = 0.0
        self.fraud_amount = 0.0
        self.customers = set()
        self.accounts = set()
        self.daily = {}
        self.country = {}
        self.channel = {}
        self.hour = {}
        self.demographics = {}

    def _bump(self, store, key, count, amount, is_fraud):
        row = store.setdefault(key, [0, 0, 0.0])
        row[0] += count
        row[1] += is_fraud
        row[2] += amount

    def add(self, df):
        fraud = df['is_fraud'].to_numpy()
        amount = df['amount'].to_numpy(dtype='float64')
        self.total += len(df)
        self.fraud += int(fraud.sum())
        self.total_amount += float(amount.sum())
        self.fraud_amount += float(amount[fraud == 1].sum())
        self.customers.update(df['customer_id'].unique().tolist())
        self.accounts.update(df['account_id'].unique().tolist())

        dt = pd.to_datetime(df['transaction_time'])
        for full_date, g in df.groupby(dt.dt.date):
            self._bump(self.daily, str(full_date), len(g), g['amount'].sum(),
                       int(g['is_fraud'].sum()))
        for country, g in df.groupby('customer_country'):
            self._bump(self.country, country, len(g), g['amount'].sum(),
                       int(g['is_fraud'].sum()))
        for channel, g in df.groupby('channel'):
            self._bump(self.channel, channel, len(g), g['amount'].sum(),
                       int(g['is_fraud'].sum()))
        for hour, g in df.groupby(dt.dt.hour):
            self._bump(self.hour, int(hour), len(g), g['amount'].sum(),
                       int(g['is_fraud'].sum()))
        for key, g in df.groupby(['risk_profile', 'gender', 'age']):
            self._bump(self.demographics,
                       (key[0], key[1], age_group(int(key[2]))),
                       len(g), g['amount'].sum(), int(g['is_fraud'].sum()))


def build_sample(src, out, rows):
    source = src / 'transactions_full.csv'
    if not source.exists():
        sys.exit(f'ERROR: {source} not found. Run python src/export_for_powerbi.py first.')

    out.mkdir(parents=True, exist_ok=True)
    written = 0
    header_written = False
    agg = Agg()

    for chunk in pd.read_csv(source, chunksize=CHUNK,
                             usecols=['transaction_id', 'customer_id', 'account_id',
                                      'transaction_time', 'amount', 'channel',
                                      'customer_country', 'age', 'gender',
                                      'risk_profile', 'is_fraud']):
        take = chunk.head(rows - written)
        if take.empty:
            break
        # utf-8-sig on the first write so Power BI detects the header cleanly,
        # matching src/export_for_powerbi.py
        take.to_csv(out / 'transactions_sample.csv', mode='w' if not header_written else 'a',
                    header=not header_written, index=False,
                    encoding='utf-8-sig' if not header_written else 'utf-8')
        header_written = True
        agg.add(take)
        written += len(take)
        print(f'  read {written:,} / {rows:,} rows')
        if written >= rows:
            break

    return agg, written


def write_aggregates(agg, out):
    out.mkdir(parents=True, exist_ok=True)

    pd.DataFrame([{
        'total_transactions': agg.total,
        'fraud_count': agg.fraud,
        'fraud_rate_pct': rate(agg.fraud, agg.total),
        'total_amount': round(agg.total_amount, 2),
        'fraud_amount': round(agg.fraud_amount, 2),
        'avg_transaction_amount': round(agg.total_amount / agg.total, 2) if agg.total else 0,
        'unique_customers': len(agg.customers),
        'unique_accounts': len(agg.accounts),
    }]).to_csv(out / 'fraud_summary.csv', index=False, encoding='utf-8-sig')

    daily = pd.DataFrame([
        {'full_date': k, 'total_transactions': v[0], 'fraud_count': v[1],
         'fraud_rate_pct': rate(v[1], v[0]), 'total_amount': round(v[2], 2)}
        for k, v in sorted(agg.daily.items())
    ])
    daily.insert(1, 'year', daily['full_date'].str[:4])
    daily.insert(2, 'month', daily['full_date'].str[5:7])
    daily.to_csv(out / 'daily_fraud_trend.csv', index=False, encoding='utf-8-sig')

    def simple(store, keyname, sort_by_rate=True):
        rows = [{keyname: k, 'total_transactions': v[0], 'fraud_count': v[1],
                 'fraud_rate_pct': rate(v[1], v[0]), 'total_amount': round(v[2], 2)}
                for k, v in store.items()]
        df = pd.DataFrame(rows)
        return df.sort_values('fraud_rate_pct', ascending=False) if sort_by_rate else df

    simple(agg.country, 'country').to_csv(out / 'fraud_by_country.csv',
                                          index=False, encoding='utf-8-sig')
    simple(agg.channel, 'channel').to_csv(out / 'fraud_by_channel.csv',
                                          index=False, encoding='utf-8-sig')
    hour = simple(agg.hour, 'hour_of_day', sort_by_rate=False).sort_values('hour_of_day')
    hour.to_csv(out / 'fraud_by_hour.csv', index=False, encoding='utf-8-sig')

    demo = pd.DataFrame([
        {'risk_profile': k[0], 'gender': k[1], 'age_group': k[2],
         'total_transactions': v[0], 'fraud_count': v[1],
         'fraud_rate_pct': rate(v[1], v[0])}
        for k, v in sorted(agg.demographics.items())
    ])
    demo.to_csv(out / 'fraud_by_demographics.csv', index=False, encoding='utf-8-sig')

    return daily


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--rows', type=int, default=200_000)
    ap.add_argument('--src-dir', type=Path, default=DEFAULT_SOURCE)
    ap.add_argument('--out-dir', type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()

    print(f'Streaming {args.rows:,} rows from {args.src_dir / "transactions_full.csv"}')
    agg, written = build_sample(args.src_dir, args.out_dir, args.rows)
    daily = write_aggregates(agg, args.out_dir)

    print('\n=== Sample summary ===')
    print(f'  transactions      {agg.total:>12,}')
    print(f'  fraud             {agg.fraud:>12,}')
    print(f'  fraud rate        {rate(agg.fraud, agg.total):>12}%')
    print(f'  fraud volume      {agg.fraud_amount:>12,.2f}   (mixed currencies - no symbol)')
    print(f'  avg legit amount  {agg.total_amount / agg.total:>12,.2f}')
    print(f'  unique customers  {len(agg.customers):>12,}')
    print(f'  unique accounts   {len(agg.accounts):>12,}')
    print(f'  days covered      {len(daily):>12,}')

    top = sorted(agg.hour.items(), key=lambda kv: -rate(kv[1][1], kv[1][0]))[:3]
    print('\n  busiest fraud hours: ' + ', '.join(
        f'{h:02d}:00 at {rate(v[1], v[0]):.1f}%' for h, v in top))

    print(f'\nWrote 7 files to {args.out_dir}')
    print('\nNOTE: these are the SAMPLE values, so KPI totals will differ from')
    print('  the full-data figures documented in the README.')


if __name__ == '__main__':
    main()
