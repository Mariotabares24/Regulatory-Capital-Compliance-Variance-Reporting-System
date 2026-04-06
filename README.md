# Regulatory Capital & Compliance Variance Reporting System
> Automated Basel III Capital Adequacy Pipeline — Simulating a Bank's Quarterly Regulatory Reporting Cycle

![Python](https://img.shields.io/badge/Python-3.12-blue) ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-18-blue) ![Plotly Dash](https://img.shields.io/badge/Dash-2.14-blue) ![License](https://img.shields.io/badge/License-MIT-green)

## Executive Summary

This system automates the quarterly Basel III regulatory capital reporting cycle for a portfolio of 10 FDIC-insured banks across 12 quarters (Q1 2021 through Q4 2023). The pipeline computes CET1, Tier 1, Total Capital, and Leverage ratios from source financial data, performs multi-driver variance decomposition isolating numerator (capital) and denominator (RWA) effects, and generates 760 variance records with natural-language commentary. As of Q4 2023, all 10 banks are classified as Well Capitalized with a portfolio-average CET1 ratio of 11.23%, though Zions Bancorporation triggered a Near Breach alert in Q3 2022 when its CET1 dropped to 7.50% — within 50bps of the regulatory effective minimum.

## Key Findings

- **Zions Bancorporation's CET1 ratio dropped to 7.50% in Q3 2022**, within 50 basis points of the 7.0% regulatory effective minimum, triggering a Near Breach alert. The leverage ratio simultaneously fell to 4.46%, just 46bps above the 4.0% minimum. The bank recovered to 9.50% CET1 by Q4 2023.
- **M&T Bank experienced a 144bps Tier 1 ratio decline in Q2 2023** (12.38% to 10.93%), driven by a 17.2% RWA surge ($172.6B to $202.3B) from balance sheet expansion. Variance decomposition shows the denominator effect (-188bps) dominated the numerator effect (+44bps).
- **Glacier Bancorp maintained CET1 above 13.00% across all 12 quarters**, demonstrating the conservative capital management typical of well-capitalized community banks.
- **G-SIB banks maintained strong buffers** throughout the observation period, with JPMorgan Chase leading at 12.94% CET1 in Q4 2023 — well above its 11.5% effective minimum (including 4.5% G-SIB surcharge).

## Dashboard Preview

<!-- Add screenshots after running the dashboard -->
![Portfolio Overview](screenshots/dashboard_portfolio_overview.png)

![Bank Deep Dive — Zions Bancorporation](screenshots/dashboard_bank_deep_dive.png)

![Variance Waterfall Chart](screenshots/dashboard_waterfall.png)

![Variance Commentary](screenshots/dashboard_commentary.png)

## Sample Excel Report Preview

![Excel Portfolio Summary](screenshots/excel_portfolio_summary.png)

![Excel Bank Sheet](screenshots/excel_bank_sheet.png)

## Architecture

```
FDIC Call Report Data (Synthetic)
        |
        v
[generate_data.py] -----> data/raw/call_report_data.csv (120 rows)
        |
        v
[ingest.py] ------------> PostgreSQL: quarterly_financials (120 rows)
        |
        v
[compute_ratios.py] ----> PostgreSQL: capital_ratios (120 rows, 4 ratios + statuses)
        |
        v
[variance_engine.py] ---> PostgreSQL: variance_log (760 records, QoQ + YoY)
        |                  with natural-language commentary
        v
[validation.py] --------> PostgreSQL: validation_checks (12 checks, all passing)
        |
        +------> [excel_report.py] ----> capital_adequacy_report.xlsx (13 sheets)
        |
        +------> [dashboard.py] -------> localhost:8051 (2-page interactive dashboard)
```

## Regulatory Framework

Basel III requires banks to maintain minimum capital ratios to absorb losses and protect depositors. This pipeline computes and monitors four key ratios. See [docs/basel3_reference.md](docs/basel3_reference.md) for a full explanation.

| Ratio | Minimum | With Conservation Buffer | Well-Capitalized |
|---|---|---|---|
| CET1 | 4.5% | 7.0% | 6.5% |
| Tier 1 | 6.0% | 8.5% | 8.0% |
| Total Capital | 8.0% | 10.5% | 10.0% |
| Leverage | 4.0% | N/A | 5.0% |

G-SIB banks face additional surcharges: JPMorgan Chase (+4.5%), Bank of America (+3.0%), Citigroup (+3.0%), Wells Fargo (+2.0%).

## Tech Stack

| Component | Tool |
|---|---|
| Database | PostgreSQL 18 |
| Data Processing | Python 3.12 (pandas, NumPy) |
| Report Generation | openpyxl (Excel with charts and conditional formatting) |
| Dashboard | Plotly Dash with dash-bootstrap-components |
| Visualization | Plotly (waterfall, line, bar charts) |
| Version Control | Git |

## Setup & Reproduction

### Prerequisites

- Python 3.9+
- PostgreSQL 15+

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/regulatory-capital-reporting.git
cd regulatory-capital-reporting

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install dependencies
pip install -r requirements.txt

# Create the database
psql -U postgres -c "CREATE DATABASE capital_reporting_db;"

# Configure environment (edit .env with your PostgreSQL credentials)
# DB_HOST=localhost
# DB_PORT=5432
# DB_NAME=capital_reporting_db
# DB_USER=postgres
# DB_PASSWORD=yourpassword
```

### Running the Pipeline

```bash
# Step 1: Create database schema and seed reference data
psql -U postgres -d capital_reporting_db -f sql/01_create_schema.sql

# Step 2: Generate synthetic Call Report data
python src/generate_data.py

# Step 3: Ingest data into PostgreSQL
python src/ingest.py

# Step 4: Compute capital ratios and compliance statuses
python src/compute_ratios.py

# Step 5: Run variance analysis and generate commentary
python src/variance_engine.py

# Step 6: Run data validation checks
python src/validation.py

# Step 7: Generate Excel report
python src/excel_report.py

# Step 8: Run tests
pytest tests/ -v

# Step 9: Launch dashboard
python src/dashboard.py
# Dashboard available at http://localhost:8051
```

## Methodology

Capital ratios are computed as:

```
CET1 Ratio          = CET1 Capital / Risk-Weighted Assets
Tier 1 Ratio        = Tier 1 Capital / Risk-Weighted Assets
Total Capital Ratio  = Total Capital / Risk-Weighted Assets
Leverage Ratio       = Tier 1 Capital / Total Leverage Exposure
```

Quarter-over-quarter variances are decomposed into numerator (capital change) and denominator (RWA change) effects using the formula:

```
Numerator Effect  = (C2 - C1) / R1         (capital change contribution)
Denominator Effect = C2 * (1/R2 - 1/R1)    (RWA change contribution)
```

Banks within 50 basis points of the effective minimum are flagged as Near Breach. See [docs/methodology.md](docs/methodology.md) for complete formulas, status classification logic, and commentary generation templates.

## Data Quality & Governance

12 validation checks verify data integrity across four dimensions:

| Check Type | Count | Description |
|---|---|---|
| Cross-foot | 3 | Tier 1 = CET1 + AT1, Total Capital = Tier 1 + Tier 2, ratio recalculation |
| Bounds | 4 | Ratios in [0, 1], positive assets, positive RWA, RWA <= 1.5x assets |
| Completeness | 3 | No missing quarters, no null ratios, no null financials |
| Consistency | 2 | Status matches thresholds, variance direction matches sign |

All 12 checks passing. See [docs/data_lineage.md](docs/data_lineage.md) for the full data flow.

## Future Enhancements

- Add stress testing scenarios (adverse, severely adverse) per CCAR/DFAST frameworks
- Integrate with SAS for cross-platform validation
- Add email/Slack alerting for threshold breaches
- Build Monte Carlo simulation for capital planning
- Add CECL (Current Expected Credit Loss) provisioning analysis
- Automate data pull from FFIEC API
