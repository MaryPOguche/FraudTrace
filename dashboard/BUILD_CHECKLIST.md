# FraudTrace - Power BI Build Checklist

Use this checklist to build the dashboard in Power BI Desktop. It is verified
against the live `fraudtrace` database (last checked 2026-10-14); expected
values come from the verified queries in `data/reports/fraud_analysis_summary.txt`.

See `dashboard/README.md` for the full build guide (data loading, DAX, page
design, and exporting the portfolio previews).

## -1. Before you start: set up the canvas

Set **Format -> Page size -> 16:9** (1920x1080) for every page and turn on
**View -> Snap to grid**. The reference images are the real screenshots in
`portfolio/dashboard_preview/page1..page5.png`.

## 0. Data source (pick one)

- **Recommended (live / low-RAM):** Get Data -> SQL Server -> Server
  `localhost\SQLEXPRESS02`, Database `fraudtrace`, Windows Authentication.
  Import the 7 `vw_*` views (plus the 5 `dim_*` tables for a star schema).
  Requires the `MSSQL$SQLEXPRESS02` service running.
- **CSV files (already exported, ~241 MB total):** Get Data -> Text/CSV, one per
  file in `data/exports/`. All 12 files are present and complete.

| File / View | Contents | Rows | Role |
|---|---|---|---|
| `transactions_full.csv` / `vw_transactions_full` | Denormalized fact + all dims | 1,000,000 | Main interactive table |
| `fraud_summary.csv` / `vw_fraud_summary` | Portfolio KPIs | 1 | KPI cards |
| `daily_fraud_trend.csv` / `vw_daily_fraud_trend` | Per-day trend | 1,095 | Trend line |
| `fraud_by_country.csv` / `vw_fraud_by_country` | Country fraud rates | 8 | Map / bar |
| `fraud_by_channel.csv` / `vw_fraud_by_channel` | Channel fraud rates | 6 | Bar |
| `fraud_by_hour.csv` / `vw_fraud_by_hour` | Hourly fraud | 24 | Column chart |
| `fraud_by_demographics.csv` / `vw_fraud_by_demographics` | Age x gender x risk | 67 | Matrix |
| `dim_customers.csv` / `dim_customers` | Customer dimension | 10,000 | Star-schema dimension |
| `dim_accounts.csv` / `dim_accounts` | Account dimension | 15,000 | Star-schema dimension |
| `dim_devices.csv` / `dim_devices` | Device dimension | 20,000 | Star-schema dimension |
| `dim_locations.csv` / `dim_locations` | Location dimension | 500 | Star-schema dimension |
| `dim_time.csv` / `dim_time` | Date dimension | 1,095 | Star-schema dimension |

## 1. Data type fixes (Transform data)

- `transaction_time`, `full_date` -> Date/Time (or Date).
- `amount`, `balance` -> Decimal Number.
- `is_fraud`, `is_weekend`, `is_month_end`, `is_salary_day` -> Whole Number (0/1).
- `year`, `month`, `quarter`, `day`, `day_of_week` -> Whole Number.

## 2. DAX measures (on `transactions_full`)

```dax
Total Transactions = COUNTROWS(transactions_full)
Fraud Count = SUM(transactions_full[is_fraud])
Fraud Rate % = DIVIDE([Fraud Count], [Total Transactions])
Total Volume = SUM(transactions_full[amount])
Fraud Volume = CALCULATE(SUM(transactions_full[amount]), transactions_full[is_fraud] = 1)
Avg Transaction Amount = AVERAGE(transactions_full[amount])
Avg Fraud Amount = CALCULATE(AVERAGE(transactions_full[amount]), transactions_full[is_fraud] = 1)
Avg Legit Amount = CALCULATE(AVERAGE(transactions_full[amount]), transactions_full[is_fraud] = 0)
```

Format `Fraud Rate %` as percentage, 2 decimals.

**Do not format the amount measures as currency.** The accounts hold 8
currencies (NGN, ZAR, KES, EGP, GHS, TZS, UGX, RWF), so `SUM(amount)` blends
them into a figure that is not a real amount of money. Use a plain number
format (`#,0.0` or `#,0.0,, "M"`) and call the cards "volume".

## 3. Verified KPI values (from live DB, 2026-10-14)

| KPI | Expected |
|---|---|
| Total transactions | 1,000,000 |
| Fraud count | 29,907 |
| Fraud rate | 2.99% |
| Total volume (mixed currencies) | 979,802,233.63 |
| Fraud volume (mixed currencies) | 290,251,366.81 |
| Avg fraud amount | 9,705.13 |
| Avg legit amount | 710.81 |
| Unique customers | 9,976 |
| Unique accounts | 14,935 |

## 4. Pages

### Page 1 - Executive Summary
- KPI cards: Total Transactions, Fraud Count, Fraud Rate %, Fraud Volume.
- Donut: Fraud count by `fraud_type`.
- Line: monthly trend (from `full_date`) with Fraud Rate %.

### Page 2 - Temporal Patterns
- Column: Fraud Rate % by hour (`transaction_time` -> hour).
- Matrix: rows = hour, columns = `channel`, values = Fraud Rate %.
- Column: day-of-week vs weekend.
- Clustered column: salary day vs other days (salary day = 6.06%, other = 2.51%).

### Page 3 - Geography
- Map: bubble size = Total Transactions, color = Fraud Rate %, location = `transaction_country`.
- Bar: top countries by fraud rate.
- Slicers: `region`, `customer_country`.

### Page 4 - Channel & Transaction Type
- Bar: Fraud Rate % by `channel` (MOBILE leads ~4.14%).
- Bar: Fraud Rate % by `transaction_type` (TRANSFER ~6.44%, DEPOSIT ~0%).
- Clustered column: Avg Fraud vs Avg Legit amount per channel.

### Page 5 - Demographics & Devices
- Matrix: rows = `age_group`, columns = `gender`, values = Fraud Rate %.
- Column: Fraud Rate % by `risk_profile` (LOW/MEDIUM/HIGH/CRITICAL).
- Table: device type / OS breakdown.
- Slicers: `customer_country`, date range.

## 5. Global

- Date range + country slicer on every page (or sync slicers).
- Conditional formatting: red gradient on Fraud Rate % above ~3%.
- Save as `dashboard/FraudTrace.pbix`.

## 6. Sanity checks

- [ ] Fraud Count measure returns 29,907.
- [ ] Fraud Rate % returns 2.99%.
- [ ] Total Volume returns 979,802,233.63.
- [ ] All pages respond to the date range and country slicers.

## 7. Export the portfolio previews

1. **File -> Export -> Export to PDF** (pages in order) and save it as
   `portfolio/FraudTrace Dashboard Preview.pdf`.
2. Rasterize to the five preview PNGs:
   ```bash
   python src/export_dashboard_images.py --pdf "portfolio/FraudTrace Dashboard Preview.pdf"
   ```
