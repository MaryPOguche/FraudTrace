import os
import sys
import warnings
from pathlib import Path

import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pyodbc
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parent))
from theme import (  # noqa: E402
    AMBER, BLUE, GREEN, PINK, RED, VIOLET, apply_theme, style_axes,
)

warnings.filterwarnings('ignore', message='pandas only supports SQLAlchemy.*')

# The live instance is SQLEXPRESS02 (.env); source .env so DB_SERVER is
# authoritative instead of relying on a matching hardcoded default.
load_dotenv(Path(__file__).resolve().parent.parent / '.env')

server = os.environ.get('DB_SERVER', r'localhost\SQLEXPRESS02')
driver = os.environ.get('DB_DRIVER', '{ODBC Driver 17 for SQL Server}')

CHARTS_DIR = Path('data/charts')
REPORTS_DIR = Path('data/reports')

# Categorical order for the fraud-pattern breakdown. Red leads because fraud is
# the subject; red and green are kept non-adjacent so no neighbouring pair is a
# red-green confusion risk. Shared with src/theme.py and the Power BI theme.
PALETTE = [RED, AMBER, BLUE, VIOLET, PINK, GREEN]

report_lines = []

OVERVIEW_SQL = """
SELECT
    COUNT(*) AS total_transactions,
    SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions
"""

HOURLY_SQL = """
SELECT
    DATEPART(HOUR, transaction_time) AS hour,
    COUNT(*) AS total_transactions,
    SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions
GROUP BY DATEPART(HOUR, transaction_time)
ORDER BY hour
"""

COUNTRY_SQL = """
SELECT
    c.country AS country,
    COUNT(*) AS transactions,
    SUM(CASE WHEN t.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN t.is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions t
JOIN dim_customers c ON t.customer_id = c.customer_id
GROUP BY c.country
ORDER BY fraud_rate_pct DESC
"""

DEVICE_SQL = """
SELECT TOP 10
    CONCAT(d.device_type, ' | ', d.operating_system) AS device,
    COUNT(*) AS transactions,
    SUM(CASE WHEN t.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN t.is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions t
JOIN dim_devices d ON t.device_id = d.device_id
GROUP BY CONCAT(d.device_type, ' | ', d.operating_system)
ORDER BY fraud_count DESC
"""

FRAUD_TYPE_SQL = """
SELECT
    fraud_type,
    COUNT(*) AS fraud_count
FROM fact_transactions
WHERE is_fraud = 1
GROUP BY fraud_type
ORDER BY fraud_count DESC
"""

AVG_AMOUNT_SQL = """
SELECT
    CASE WHEN is_fraud = 1 THEN 'Fraud' ELSE 'Legitimate' END AS class,
    COUNT(*) AS transaction_count,
    CAST(AVG(amount) AS DECIMAL(18,2)) AS average_amount,
    CAST(SUM(amount) AS DECIMAL(18,2)) AS total_amount
FROM fact_transactions
GROUP BY is_fraud
"""

CHANNEL_SQL = """
SELECT
    channel,
    COUNT(*) AS transactions,
    SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions
GROUP BY channel
ORDER BY fraud_rate_pct DESC
"""

TXN_TYPE_SQL = """
SELECT
    transaction_type,
    COUNT(*) AS transactions,
    SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions
GROUP BY transaction_type
ORDER BY fraud_rate_pct DESC
"""

TOP_ACCOUNTS_SQL = """
SELECT TOP 10
    account_id,
    COUNT(*) AS fraud_count,
    CAST(AVG(amount) AS DECIMAL(18,2)) AS avg_fraud_amount
FROM fact_transactions
WHERE is_fraud = 1
GROUP BY account_id
ORDER BY fraud_count DESC
"""

RAPID_ACCOUNTS_SQL = """
SELECT TOP 10
    account_id,
    COUNT(*) AS rapid_transfer_count,
    CAST(AVG(amount) AS DECIMAL(18,2)) AS avg_amount
FROM fact_transactions
WHERE fraud_type = 'RAPID_TRANSFER'
GROUP BY account_id
ORDER BY rapid_transfer_count DESC
"""

DOW_SQL = """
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
ORDER BY t2.day_of_week
"""

WEEKEND_SQL = """
SELECT
    CASE WHEN t2.is_weekend = 1 THEN 'Weekend' ELSE 'Weekday' END AS day_type,
    COUNT(*) AS transactions,
    SUM(CASE WHEN t1.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN t1.is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions t1
JOIN dim_time t2 ON t1.time_key = t2.time_key
GROUP BY t2.is_weekend
"""

RISK_SQL = """
SELECT
    c.risk_profile,
    COUNT(*) AS transactions,
    SUM(CASE WHEN t.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN t.is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions t
JOIN dim_customers c ON t.customer_id = c.customer_id
GROUP BY c.risk_profile
"""

AGE_SQL = """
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
"""

MONTHLY_SQL = """
SELECT
    t2.[year],
    t2.[month],
    COUNT(*) AS transactions,
    SUM(CASE WHEN t1.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN t1.is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions t1
JOIN dim_time t2 ON t1.time_key = t2.time_key
GROUP BY t2.[year], t2.[month]
ORDER BY t2.[year], t2.[month]
"""

SALARY_SQL = """
SELECT
    CASE WHEN t2.is_salary_day = 1 THEN 'Salary Day' ELSE 'Other Day' END AS day_type,
    COUNT(*) AS transactions,
    SUM(CASE WHEN t1.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(100.0 * SUM(CASE WHEN t1.is_fraud = 1 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,2)) AS fraud_rate_pct
FROM fact_transactions t1
JOIN dim_time t2 ON t1.time_key = t2.time_key
GROUP BY t2.is_salary_day
"""

AMOUNT_STATS_SQL = """
SELECT DISTINCT
    is_fraud,
    CAST(MIN(amount) OVER (PARTITION BY is_fraud) AS FLOAT) AS min_amount,
    CAST(PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY amount) OVER (PARTITION BY is_fraud) AS FLOAT) AS q1,
    CAST(PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY amount) OVER (PARTITION BY is_fraud) AS FLOAT) AS median,
    CAST(PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY amount) OVER (PARTITION BY is_fraud) AS FLOAT) AS q3,
    CAST(AVG(amount) OVER (PARTITION BY is_fraud) AS FLOAT) AS avg_amount,
    CAST(MAX(amount) OVER (PARTITION BY is_fraud) AS FLOAT) AS max_amount
FROM fact_transactions
"""


def fetch(conn, sql):
    return pd.read_sql(sql, conn)


def log(title, df):
    block = f'=== {title} ===\n{df.to_string(index=False)}'
    report_lines.append(block)
    print(f'\n{block}')


def save_fig(fig, filename):
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    path = CHARTS_DIR / filename
    fig.patch.set_facecolor('#0f172a')
    fig.savefig(path, dpi=160, bbox_inches='tight', facecolor='#0f172a')
    plt.close(fig)
    print(f'Chart saved to {path}')


def dual_axis_chart(df, x_col, title, filename, x_label=None, rotation=0, style='bar', figsize=(12, 6)):
    x = df[x_col].astype(str)
    y_count = df['fraud_count'].astype(float)
    y_rate = df['fraud_rate_pct'].astype(float)

    fig, ax1 = plt.subplots(figsize=figsize)
    style_axes(ax1)
    if style == 'bar':
        ax1.bar(x, y_count, color=RED, alpha=0.8, label='Fraud Count')
    else:
        positions = range(len(x))
        ax1.plot(positions, y_count, color=RED, marker='o', linewidth=2, label='Fraud Count')
        ax1.fill_between(positions, y_count, color=RED, alpha=0.12)
        ax1.set_xticks(list(positions))
        ax1.set_xticklabels(x)
    ax1.set_xlabel(x_label or x_col.replace('_', ' ').title())
    ax1.set_ylabel('Fraud Count', color=RED)
    ax1.tick_params(axis='y', labelcolor=RED)

    ax2 = ax1.twinx()
    style_axes(ax2)
    ax2.plot(range(len(x)), y_rate, color=BLUE, marker='o', linewidth=2, label='Fraud Rate %')
    ax2.set_ylabel('Fraud Rate %', color=BLUE)
    ax2.tick_params(axis='y', labelcolor=BLUE)

    if rotation:
        ha = 'center' if rotation == 90 else 'right'
        plt.setp(ax1.get_xticklabels(), rotation=rotation, ha=ha)

    plt.title(title, fontsize=14, fontweight='bold')
    handles = ax1.get_legend_handles_labels()[0] + ax2.get_legend_handles_labels()[0]
    fig.legend(handles, [h.get_label() for h in handles], loc='upper left', bbox_to_anchor=(0.12, 0.95))
    fig.tight_layout()
    save_fig(fig, filename)


def ranked_bar_chart(df, label_col, value_col, title, filename, value_label):
    d = df.sort_values(value_col, ascending=True)
    labels = d[label_col].astype(str)
    values = d[value_col].astype(float)

    fig, ax = plt.subplots(figsize=(10, max(4, 0.45 * len(d) + 1)))
    style_axes(ax, ygrid=False, xgrid=True)
    ax.barh(labels, values, color=RED, alpha=0.85)
    ax.set_xlabel(value_label)
    ax.set_ylabel(label_col.replace('_', ' ').title())
    for i, v in enumerate(values):
        ax.text(v, i, f'  {v:.2f}', va='center', fontsize=9)
    plt.title(title, fontsize=14, fontweight='bold')
    fig.tight_layout()
    save_fig(fig, filename)


def comparison_chart(df, label_col, title, filename):
    labels = df[label_col].astype(str)
    values = df['fraud_rate_pct'].astype(float)
    highlight = ('fraud', 'weekend', 'salary')
    colors = [RED if any(h in label.lower() for h in highlight) else BLUE for label in labels]

    fig, ax = plt.subplots(figsize=(7, 5))
    style_axes(ax)
    ax.bar(labels, values, color=colors, alpha=0.85)
    ax.set_ylabel('Fraud Rate %')
    for i, v in enumerate(values):
        ax.text(i, v, f'{v:.2f}%', ha='center', va='bottom', fontsize=10, fontweight='bold')
    plt.title(title, fontsize=14, fontweight='bold')
    fig.tight_layout()
    save_fig(fig, filename)


def fraud_type_pie(df, title, filename):
    fig, ax = plt.subplots(figsize=(8, 8))
    ax.pie(
        df['fraud_count'].astype(float),
        labels=df['fraud_type'],
        autopct='%1.1f%%',
        startangle=90,
        colors=PALETTE[:len(df)],
        wedgeprops={'alpha': 0.85},
    )
    ax.axis('equal')
    plt.title(title, fontsize=14, fontweight='bold')
    fig.tight_layout()
    save_fig(fig, filename)


def avg_amount_chart(df, filename):
    d = df.copy()
    d['order'] = d['class'].map({'Legitimate': 0, 'Fraud': 1})
    d = d.sort_values('order')

    fig, ax = plt.subplots(figsize=(7, 5))
    style_axes(ax)
    ax.bar(d['class'], d['average_amount'].astype(float), color=[BLUE, RED], alpha=0.85)
    ax.set_ylabel('Average Amount')
    for i, v in enumerate(d['average_amount'].astype(float)):
        ax.text(i, v, f'{v:,.0f}', ha='center', va='bottom', fontsize=11, fontweight='bold')
    plt.title('Average Transaction Amount: Legitimate vs Fraud', fontsize=14, fontweight='bold')
    fig.tight_layout()
    save_fig(fig, filename)


def amount_boxplot(legit_row, fraud_row, filename):
    stats = []
    for row, label in ((legit_row, 'Legitimate'), (fraud_row, 'Fraud')):
        stats.append({
            'label': label,
            'med': float(row['median']),
            'q1': float(row['q1']),
            'q3': float(row['q3']),
            'whislo': float(row['min_amount']),
            'whishi': float(row['max_amount']),
            'mean': float(row['avg_amount']),
        })

    fig, ax = plt.subplots(figsize=(8, 6))
    style_axes(ax)
    ax.bxp(stats, showfliers=False, patch_artist=True,
           boxprops={'facecolor': BLUE, 'alpha': 0.6},
           medianprops={'color': RED, 'linewidth': 2})
    ax.set_ylabel('Transaction Amount')
    plt.title('Amount Distribution: Legitimate vs Fraud', fontsize=14, fontweight='bold')
    fig.tight_layout()
    save_fig(fig, filename)


def run_analyses(conn):
    overview = fetch(conn, OVERVIEW_SQL)
    log('Overview', overview)

    hourly = fetch(conn, HOURLY_SQL)
    log('Fraud by Hour of Day', hourly)
    dual_axis_chart(hourly, 'hour', 'Fraudulent Transactions by Hour of Day',
                    'fraud_by_hour.png', x_label='Hour of Day')

    country = fetch(conn, COUNTRY_SQL)
    log('Fraud Rate by Country', country)
    ranked_bar_chart(country, 'country', 'fraud_rate_pct',
                     'Fraud Rate by Country', 'fraud_by_country.png', 'Fraud Rate %')

    devices = fetch(conn, DEVICE_SQL)
    log('Top 10 Devices by Fraud Count', devices)
    ranked_bar_chart(devices, 'device', 'fraud_count',
                     'Top 10 Device Types by Fraud Count', 'fraud_by_device.png', 'Fraud Count')

    fraud_types = fetch(conn, FRAUD_TYPE_SQL)
    log('Fraud Cases by Pattern', fraud_types)
    fraud_type_pie(fraud_types, 'Fraud Cases by Pattern', 'fraud_by_pattern.png')

    avg_amounts = fetch(conn, AVG_AMOUNT_SQL)
    log('Average Amounts: Legitimate vs Fraud', avg_amounts)
    avg_amount_chart(avg_amounts, 'avg_amount_fraud_vs_legit.png')

    channels = fetch(conn, CHANNEL_SQL)
    log('Fraud Rate by Channel', channels)
    dual_axis_chart(channels, 'channel', 'Fraud by Channel',
                    'fraud_by_channel.png', x_label='Channel')

    txn_types = fetch(conn, TXN_TYPE_SQL)
    log('Fraud by Transaction Type', txn_types)
    dual_axis_chart(txn_types, 'transaction_type', 'Fraud by Transaction Type',
                    'fraud_by_transaction_type.png', x_label='Transaction Type', rotation=20)

    top_accounts = fetch(conn, TOP_ACCOUNTS_SQL)
    top_accounts['account'] = 'Acct ' + top_accounts['account_id'].astype(str)
    log('Top 10 Accounts by Fraud Count', top_accounts.drop(columns=['account']))
    ranked_bar_chart(top_accounts, 'account', 'fraud_count',
                     'Top 10 Accounts by Fraud Count', 'top10_fraud_accounts.png', 'Fraud Count')

    rapid = fetch(conn, RAPID_ACCOUNTS_SQL)
    rapid['account'] = 'Acct ' + rapid['account_id'].astype(str)
    log('Top 10 Accounts by Rapid Transfers', rapid.drop(columns=['account']))
    ranked_bar_chart(rapid, 'account', 'rapid_transfer_count',
                     'Top 10 Accounts by Rapid Transfer Frauds', 'top10_rapid_transfers.png',
                     'Rapid Transfer Frauds')

    dow = fetch(conn, DOW_SQL)
    log('Fraud by Day of Week', dow)
    dual_axis_chart(dow, 'day_name', 'Fraud by Day of Week',
                    'fraud_by_day_of_week.png', x_label='Day of Week')

    weekend = fetch(conn, WEEKEND_SQL)
    log('Weekend vs Weekday Fraud', weekend)
    comparison_chart(weekend, 'day_type', 'Weekend vs Weekday Fraud Rate',
                     'weekend_vs_weekday.png')

    risk = fetch(conn, RISK_SQL)
    risk['risk_profile'] = pd.Categorical(risk['risk_profile'],
                                          categories=['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'],
                                          ordered=True)
    risk = risk.sort_values('risk_profile').reset_index(drop=True)
    log('Fraud by Risk Profile', risk)
    dual_axis_chart(risk, 'risk_profile', 'Fraud by Customer Risk Profile',
                    'fraud_by_risk_profile.png', x_label='Risk Profile')

    age = fetch(conn, AGE_SQL)
    age['age_group'] = pd.Categorical(age['age_group'],
                                      categories=['18-25', '26-35', '36-45', '46-55', '56-65', '65+'],
                                      ordered=True)
    age = age.sort_values('age_group').reset_index(drop=True)
    log('Fraud by Age Group', age)
    dual_axis_chart(age, 'age_group', 'Fraud by Age Group',
                    'fraud_by_age_group.png', x_label='Age Group', rotation=20)

    monthly = fetch(conn, MONTHLY_SQL)
    monthly['period'] = monthly['year'].astype(int).astype(str) + '-' + monthly['month'].astype(int).astype(str).str.zfill(2)
    log('Monthly Fraud Trend', monthly)
    dual_axis_chart(monthly, 'period', 'Monthly Fraud Trend',
                    'monthly_fraud_trend.png', x_label='Month', rotation=90,
                    style='line', figsize=(14, 6))

    salary = fetch(conn, SALARY_SQL)
    log('Salary Day vs Other Day Fraud', salary)
    comparison_chart(salary, 'day_type', 'Salary Day vs Other Day Fraud Rate',
                     'salary_day_fraud.png')

    stats = fetch(conn, AMOUNT_STATS_SQL)
    legit_stats = stats[stats['is_fraud'] == 0].iloc[0]
    fraud_stats = stats[stats['is_fraud'] == 1].iloc[0]
    dist = pd.DataFrame([
        {'class': 'Legitimate', **{k: legit_stats[k] for k in
         ('min_amount', 'q1', 'median', 'q3', 'avg_amount', 'max_amount')}},
        {'class': 'Fraud', **{k: fraud_stats[k] for k in
         ('min_amount', 'q1', 'median', 'q3', 'avg_amount', 'max_amount')}},
    ])
    log('Amount Distribution Stats', dist)
    amount_boxplot(legit_stats, fraud_stats, 'amount_distribution.png')


def main():
    apply_theme()
    conn = pyodbc.connect(
        f'DRIVER={driver};SERVER={server};DATABASE=fraudtrace;Trusted_Connection=yes;',
        timeout=30
    )
    try:
        run_analyses(conn)
    finally:
        conn.close()

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report_path = REPORTS_DIR / 'fraud_analysis_summary.txt'
    report_path.write_text('\n\n'.join(report_lines) + '\n', encoding='utf-8')
    print(f'\nSummary report saved to {report_path}')


if __name__ == '__main__':
    main()
