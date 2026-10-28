# FraudTrace - Power BI Dashboard

Build guide for the interactive fraud analytics dashboard. Data comes from the
CSV exports in `data/exports/` (regenerate anytime with
`python src/export_for_powerbi.py`).

The built report is saved as `dashboard/FraudTrace.pbix` (5 pages). It is a
binary artifact and is git-ignored (`.gitignore`), so it lives alongside the
project but is not version-controlled. Export the five pages to images for the
public portfolio rather than shipping the `.pbix`.

**Guides in this folder:**

| Guide | What it covers |
|---|---|
| `README.md` | This file - full build guide |
| `BUILD_CHECKLIST.md` | Quick checklist against verified DB values |

## 1. Load the Data

In Power BI Desktop:

1. **Get Data** -> **Text/CSV**
2. Connect each file from `data/exports/` and click **Load** (no transformations
   needed - columns are already typed correctly in most cases):

| File | Contents | Rows | Role |
|------|----------|------|------|
| `transactions_full.csv` | Denormalized fact + all dimensions | 1,000,000 | Main table for all interactive visuals |
| `fraud_summary.csv` | Portfolio-wide KPIs | 1 | Reference / validation |
| `daily_fraud_trend.csv` | Per-day transaction & fraud counts | 1,095 | Trend line (static) |
| `fraud_by_country.csv` | Country-level fraud rates | 8 | Map / bar (static) |
| `fraud_by_channel.csv` | Channel-level fraud rates | 6 | Bar (static) |
| `fraud_by_hour.csv` | Hourly fraud distribution | 24 | Column chart (static) |
| `fraud_by_demographics.csv` | Age group x gender x risk profile | small | Matrix (static) |
| `dim_customers.csv` | Customer dimension | 10,000 | Star-schema dimension |
| `dim_accounts.csv` | Account dimension | 15,000 | Star-schema dimension |
| `dim_devices.csv` | Device dimension | 20,000 | Star-schema dimension |
| `dim_locations.csv` | Location dimension | 500 | Star-schema dimension |
| `dim_time.csv` | Date dimension | 1,095 | Star-schema dimension |

The five `dim_*.csv` files are the base dimension tables, exported as-is so you
can model a proper star schema (relate `dim_customers[customer_id]` to
`transactions_full[customer_id]`, etc.). They are optional if you only want the
denormalized `transactions_full` table.

For fast iteration on a small machine, `python src/make_sample_exports.py`
builds a self-consistent 200,000-row subset in `data/exports/sample/`; swap to
the full export once the report works.

3. After loading, verify data types in **Transform data**:
   - `transaction_time`, `full_date` -> **Date/Time** / **Date**
   - `amount`, `balance` -> **Decimal Number**
   - `is_fraud`, `is_weekend`, `is_month_end`, `is_salary_day` -> keep as **Whole Number** (0/1)

### Alternative: Direct MSSQL connection

Instead of CSVs you can connect live: **Get Data** -> **SQL Server** -> server
`localhost\SQLEXPRESS02`, database `fraudtrace`, Windows authentication. Import
the same 7 views (`vw_*`) plus, optionally, the 5 `dim_*` tables. The views
already exist via `sql_queries/05_create_views.sql`.

### Design note: main table vs aggregate tables

- Build all **interactive** visuals (slicers, cross-filtering) from
  `transactions_full` + the DAX measures below.
- The pre-aggregated files are static snapshots - visuals built on them do NOT
  respond to slicers. Use them for fixed reference cards or to validate that DAX
  measures reproduce the SQL results.

## 2. DAX Measures

Create these as measures on `transactions_full` (**Modeling** -> **New measure**):

```dax
Total Transactions = COUNTROWS(transactions_full)

Fraud Count = SUM(transactions_full[is_fraud])

Fraud Rate % = DIVIDE([Fraud Count], [Total Transactions])

Total Volume = SUM(transactions_full[amount])

Fraud Volume =
CALCULATE(SUM(transactions_full[amount]), transactions_full[is_fraud] = 1)

Avg Transaction Amount = AVERAGE(transactions_full[amount])

Avg Fraud Amount =
CALCULATE(AVERAGE(transactions_full[amount]), transactions_full[is_fraud] = 1)

Avg Legit Amount =
CALCULATE(AVERAGE(transactions_full[amount]), transactions_full[is_fraud] = 0)
```

Format `Fraud Rate %` as a percentage with 2 decimals.

> **Amounts are in 8 different currencies - never attach a currency symbol.**
> `dim_accounts.currency` contains NGN, ZAR, KES, EGP, GHS, TZS, UGX and RWF, so
> any `SUM` of `amount` blends them. `Total Volume` = 979,802,233.63 is the
> arithmetic sum of eight currencies and is not a meaningful amount of money.
> Format these measures as plain numbers (`#,0.0` or `#,0.0,, "M"`) and label
> the cards "volume", not a currency. The measures are named *Volume* rather
> than *Amount* to make that explicit.
>
> Rates and ratios stay valid because they are unitless: `Fraud Rate %`, and the
> 13.7x ratio of `Avg Fraud Amount` to `Avg Legit Amount` are unaffected.

## 3. Suggested Pages

### Page 1 - Executive Summary
- **Cards**: Total Transactions, Fraud Count, Fraud Rate %, Fraud Volume
- **Donut**: Fraud count by `fraud_type`
- **Line**: monthly trend (`full_date` hierarchy -> Month) with Fraud Rate %
- Expected values: 1,000,000 txns / 29,907 fraud / 2.99% / ~290.3M fraud volume

### Page 2 - Temporal Patterns
- **Column chart**: Fraud Rate % by hour (`hour` derived from `transaction_time`)
- **Matrix**: rows = hour, columns = `channel`, values = Fraud Rate % (the 2-4 AM heatmap)
- **Column chart**: day of week vs weekend split
- **Clustered column**: salary-day (`is_salary_day`) vs other days

### Page 3 - Geography
- **Map**: bubble size = Total Transactions, color = Fraud Rate %, location = `transaction_country`
- **Bar**: top countries by fraud rate
- Slicer: `region`

### Page 4 - Channel & Transaction Type
- **Bar**: Fraud Rate % by `channel` (MOBILE 4.14% leads)
- **Bar**: Fraud Rate % by `transaction_type` (TRANSFER 6.44%, DEPOSIT 0%)
- **Clustered column**: Avg Fraud vs Avg Legit amount per channel

### Page 5 - Demographics & Devices
- **Matrix**: rows = `age_group`, columns = `gender`, values = Fraud Rate %
- **Column**: Fraud Rate % by `risk_profile`
- **Table**: device type / OS breakdown
- Slicers: `customer_country`, date range

## 4. Global Elements

- Add a **date range slicer** and **country slicer** to every page (or use Sync Slicers).
- Conditional formatting: red gradient on Fraud Rate % above ~3%.
- Target look for all five pages: `portfolio/dashboard_preview/page1..page5.png`.
  Build to those rectangles for a consistent dark layout.

## 5. Export the portfolio previews

The public-facing previews in `portfolio/dashboard_preview/` are rasterized from
a PDF export of the report:

1. **File -> Export -> Export to PDF**, pages in order (leave out any
   drillthrough page), and save to `portfolio/FraudTrace Dashboard Preview.pdf`.
2. Run:
   ```bash
   python src/export_dashboard_images.py --pdf "portfolio/FraudTrace Dashboard Preview.pdf"
   ```
   This overwrites `page1..page5.png` at 1920px wide.
