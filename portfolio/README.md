# FraudTrace - Portfolio Kit

A synthetic banking fraud-analytics portfolio project. Generates, stores,
validates, analyzes, and visualizes **1,000,000 synthetic banking transactions**
across **8 African countries** to surface fraud patterns.

## Verified project KPIs (from live DB)

| KPI | Value |
|---|---|
| Customers | 10,000 |
| Accounts | 15,000 |
| Devices | 20,000 |
| Locations | 500 |
| Time range | 1,095 days (3 years) |
| Transactions | 1,000,000 |
| Fraud transactions | 29,907 |
| Fraud rate | 2.99% |
| Total volume (mixed currencies) | 979,802,233.63 |
| Fraud volume (mixed currencies) | 290,251,366.81 |
| Duplicate transaction IDs | 0 |
| Null foreign keys | 0 |
| Negative amounts | 0 |

> **Note on the two volume figures.** The 15,000 accounts span 8 currencies
> (NGN, ZAR, KES, EGP, GHS, TZS, UGX, RWF), so `SUM(amount)` adds unlike units
> together. The totals above are reported as *volume* and are deliberately shown
> without a currency symbol. Fraud *rates* and the 13.7x ratio of average fraud
> to average legitimate amount are unitless and remain meaningful.

## Fraud patterns injected

| Pattern | Description |
|---|---|
| OFF_HOURS | Transactions 2-4 AM with high amounts (~47-48% fraud rate at those hours) |
| UNUSUAL_AMOUNT | Amounts 15-40x the account average |
| SHARED_DEVICE | Multiple accounts using the same device |
| SALARY_CYCLE | Suspicious activity on salary days (25th-28th; 6.06% fraud rate) |
| RAPID_TRANSFER | 5+ transfers from one account within 10 minutes |
| IMPOSSIBLE_TRAVEL | Two transactions in different countries within minutes |

## Headline findings

- **Off-hours** (2-4 AM) are extreme fraud hotspots (2 AM = 47.2%, 3 AM = 48.3% fraud rate).
- **Salary days** have 6.06% fraud vs 2.51% on other days.
- **MOBILE | Android** leads device fraud counts (13,937 fraud tx).
- Fraud avg amount (~9,705) is ~14x legitimate avg (~711).

## Deliverables map

| Item | Location |
|---|---|
| Data generation script | `data_generation/generate_data.py` |
| Raw CSVs | `data/raw/` (transactions.csv ~85 MB) |
| DDL / load / validate / index / views | `sql_queries/00-05_*.sql` |
| DDL evidence (throwaway DB) | `sql_queries/00_create_tables_evidence.sql` |
| Python analysis + charts | `src/analyze_fraud.py` + `data/charts/` |
| Analysis report | `data/reports/fraud_analysis_summary.txt` |
| Notebook (EDA) | `notebooks/eda_fraudtrace.ipynb` |
| Power BI exports | `data/exports/` |
| Power BI build guide | `dashboard/README.md`, `dashboard/BUILD_CHECKLIST.md` |
| Power BI report (binary) | `dashboard/FraudTrace.pbix` (git-ignored) |
| Dashboard previews (5 PNGs) | `portfolio/dashboard_preview/` |
| Dashboard PDF export | `portfolio/FraudTrace Dashboard Preview.pdf` |
| Evidence figures (3 PNGs) | `portfolio/evidence/` |
| CRISP-DM write-up | `portfolio/CRISP_DM_FraudTrace.md` |

## Portfolio contents

```
portfolio/
|-- README.md                          # this file
|-- CRISP_DM_FraudTrace.md             # narrative write-up
|-- FraudTrace Dashboard Preview.pdf   # Power BI 5-page export
|-- dashboard_preview/                 # real dashboard screenshots
|   |-- page1_executive_summary.png
|   |-- page2_temporal_patterns.png
|   |-- page3_geography.png
|   |-- page4_channel_transaction_type.png
|   `-- page5_demographics_devices.png
`-- evidence/                          # validation evidence
    |-- 01_row_counts.png
    |-- 02_duplicates_and_nulls.png
    `-- 03_fraud_rate_and_types.png
```

## Dashboard previews

The five PNGs in `dashboard_preview/` are **real screenshots** of the Power BI
report, produced from the PDF export. To regenerate after a report change:

1. In Power BI Desktop: **File -> Export -> Export to PDF**, save it to
   `portfolio/FraudTrace Dashboard Preview.pdf`.
2. Rasterize it (export pages in the same order as the preview filenames):
   ```bash
   python src/export_dashboard_images.py --pdf "portfolio/FraudTrace Dashboard Preview.pdf"
   ```

`src/render_dashboard_preview.py` can regenerate the original layout *mockups*
if you need a target look.

## Evidence

Validation figures are generated automatically against the live database:

```bash
python src/rebuild_database.py --evidence-only
```

This verifies all 12 checks and writes 3 PNGs to `portfolio/evidence/`:
`01_row_counts.png`, `02_duplicates_and_nulls.png`, `03_fraud_rate_and_types.png`.

In addition, the checklist asks for proof of the six tables being created:

1. **`00_create_tables_evidence.sql`** - runs against the throwaway database
   `fraudtrace_evidence` (the real `fraudtrace` DB is left untouched). In SSMS,
   press F5 and screenshot the **Messages** tab.
2. **Object Explorer** view of `fraudtrace_evidence -> Tables` showing the 6 tables:

   - `dim_accounts`
   - `dim_customers`
   - `dim_devices`
   - `dim_locations`
   - `dim_time`
   - `fact_transactions`

   Save both screenshots into `portfolio/evidence/`.

## Validation (02_validate_data.sql)

- 1,000,000 transactions, 0 duplicate transaction IDs, 0 null foreign keys,
  0 negative amounts, 2.99% fraud rate.

## Setup

See the root `README.md` for full setup. Quick path:

1. Start SQL Server: `Start-Service -Name 'MSSQL$SQLEXPRESS02'`
2. `00_create_tables.sql` -> `01_load_data.sql` -> `03_create_indexes.sql` -> `05_create_views.sql`
3. `python src/export_for_powerbi.py` (Power BI data)
4. `python src/analyze_fraud.py` (charts + report)
5. `python src/rebuild_database.py --evidence-only` (validation figures)
6. Export the dashboard to PDF and run `python src/export_dashboard_images.py` (previews)
7. Dashboard: built report is `dashboard/FraudTrace.pbix`; rebuild per `dashboard/README.md`

All data is synthetic and generated for educational purposes.
