# Data Dictionary

Regulatory Capital and Compliance Variance Reporting System

This document describes every field in the six database tables that make up the
Basel III capital adequacy pipeline. All tables are defined in
`sql/01_create_schema.sql`.

---

## 1. banks

Reference/dimension table holding the master list of institutions tracked by
the system.

| Field Name | Data Type | Description | Example Value | Source |
|---|---|---|---|---|
| bank_id | SERIAL (PK) | Auto-incrementing unique identifier for each bank. | 1 | System-generated |
| bank_name | VARCHAR(100) | Legal or common name of the banking institution. Must be unique. | JPMorgan Chase | FDIC institution list / Call Report header |
| size_category | VARCHAR(30) | Classification tier based on asset size and systemic importance. | G-SIB | Internal classification policy |
| ticker | VARCHAR(10) | Stock exchange ticker symbol, if publicly traded. Nullable. | JPM | NYSE / NASDAQ listings |
| is_gsib | BOOLEAN | Flag indicating whether the bank is designated a Global Systemically Important Bank. Defaults to FALSE. | TRUE | FSB G-SIB annual list |
| gsib_surcharge | NUMERIC(6,4) | Additional CET1 capital surcharge required for G-SIBs, expressed as a decimal fraction. Nullable for non-G-SIBs. | 0.0450 | FSB G-SIB Assessment Methodology |
| created_at | TIMESTAMP | Timestamp of when the bank record was inserted. Defaults to NOW(). | 2024-01-15 09:30:00 | System-generated |

---

## 2. quarterly_financials

Raw reported financial figures ingested each quarter from Call Reports or
equivalent regulatory filings. One row per bank per reporting quarter.

| Field Name | Data Type | Description | Example Value | Source |
|---|---|---|---|---|
| financial_id | SERIAL (PK) | Auto-incrementing unique identifier for each quarterly record. | 42 | System-generated |
| bank_id | INTEGER (FK) | Foreign key referencing `banks.bank_id`. | 1 | System join key |
| report_quarter | VARCHAR(7) | Reporting period label in YYYY-QN format. Part of unique constraint with bank_id. | 2023-Q4 | Call Report filing period |
| report_date | DATE | Last calendar day of the reporting quarter. Nullable. | 2023-12-31 | Derived from report_quarter |
| total_assets | NUMERIC(18,2) | Total on-balance-sheet assets in thousands of USD. | 3874500000.00 | FFIEC Call Report Schedule RC |
| risk_weighted_assets | NUMERIC(18,2) | Total risk-weighted assets computed under Basel III standardized or advanced approach, in thousands of USD. | 1720350000.00 | FFIEC Call Report Schedule RC-R |
| cet1_capital | NUMERIC(18,2) | Common Equity Tier 1 capital after regulatory adjustments, in thousands of USD. | 230500000.00 | FFIEC Call Report Schedule RC-R |
| additional_tier1_capital | NUMERIC(18,2) | Additional Tier 1 capital instruments (e.g., non-cumulative preferred stock), in thousands of USD. | 18200000.00 | FFIEC Call Report Schedule RC-R |
| tier1_capital | NUMERIC(18,2) | Tier 1 capital (CET1 + Additional Tier 1), in thousands of USD. | 248700000.00 | FFIEC Call Report Schedule RC-R |
| tier2_capital | NUMERIC(18,2) | Tier 2 capital (subordinated debt, qualifying loan-loss reserves), in thousands of USD. | 31500000.00 | FFIEC Call Report Schedule RC-R |
| total_capital | NUMERIC(18,2) | Total regulatory capital (Tier 1 + Tier 2), in thousands of USD. | 280200000.00 | FFIEC Call Report Schedule RC-R |
| total_leverage_exposure | NUMERIC(18,2) | Denominator for the supplementary leverage ratio, including on- and off-balance-sheet exposures, in thousands of USD. | 4150000000.00 | FFIEC Call Report Schedule RC-R |
| net_income | NUMERIC(18,2) | Net income for the quarter, in thousands of USD. | 12400000.00 | FFIEC Call Report Schedule RI |
| loan_loss_provisions | NUMERIC(18,2) | Provision for credit losses recognized in the quarter, in thousands of USD. | 2100000.00 | FFIEC Call Report Schedule RI |
| retained_earnings | NUMERIC(18,2) | Cumulative retained earnings on the balance sheet, in thousands of USD. | 185600000.00 | FFIEC Call Report Schedule RC |
| loaded_at | TIMESTAMP | Timestamp of when the record was ingested into the database. Defaults to NOW(). | 2024-02-01 14:22:00 | System-generated |

Constraints: UNIQUE(bank_id, report_quarter). Index on (bank_id, report_quarter).

---

## 3. capital_ratios

Computed capital adequacy ratios and compliance statuses derived from
quarterly_financials and regulatory_thresholds. One row per bank per quarter.

| Field Name | Data Type | Description | Example Value | Source |
|---|---|---|---|---|
| ratio_id | SERIAL (PK) | Auto-incrementing unique identifier for each computed ratio set. | 15 | System-generated |
| bank_id | INTEGER (FK) | Foreign key referencing `banks.bank_id`. | 1 | System join key |
| report_quarter | VARCHAR(7) | Reporting period in YYYY-QN format. Part of unique constraint with bank_id. | 2023-Q4 | Carried from quarterly_financials |
| cet1_ratio | NUMERIC(10,6) | Common Equity Tier 1 ratio: cet1_capital / risk_weighted_assets. | 0.134000 | Computed (sql/02_ratio_queries.sql) |
| tier1_ratio | NUMERIC(10,6) | Tier 1 capital ratio: tier1_capital / risk_weighted_assets. | 0.144600 | Computed (sql/02_ratio_queries.sql) |
| total_capital_ratio | NUMERIC(10,6) | Total capital ratio: total_capital / risk_weighted_assets. | 0.162900 | Computed (sql/02_ratio_queries.sql) |
| leverage_ratio | NUMERIC(10,6) | Leverage ratio: tier1_capital / total_leverage_exposure. | 0.059900 | Computed (sql/02_ratio_queries.sql) |
| cet1_status | VARCHAR(20) | Compliance status for CET1 ratio against regulatory thresholds. | Well Capitalized | Computed from regulatory_thresholds |
| tier1_status | VARCHAR(20) | Compliance status for Tier 1 ratio against regulatory thresholds. | Well Capitalized | Computed from regulatory_thresholds |
| total_capital_status | VARCHAR(20) | Compliance status for Total Capital ratio against regulatory thresholds. | Well Capitalized | Computed from regulatory_thresholds |
| leverage_status | VARCHAR(20) | Compliance status for Leverage ratio against regulatory thresholds. | Adequately Capitalized | Computed from regulatory_thresholds |
| overall_status | VARCHAR(20) | Worst-case status across all four ratio checks for the bank-quarter. | Adequately Capitalized | Computed (minimum of individual statuses) |
| computed_at | TIMESTAMP | Timestamp of when the ratios were calculated. Defaults to NOW(). | 2024-02-01 15:00:00 | System-generated |

Constraints: UNIQUE(bank_id, report_quarter). Indexes on (bank_id, report_quarter) and (overall_status).

---

## 4. regulatory_thresholds

Audit trail of Basel III and PCA regulatory thresholds used for compliance
evaluation. Rows are seeded at schema creation and may be updated when
regulations change.

| Field Name | Data Type | Description | Example Value | Source |
|---|---|---|---|---|
| threshold_id | SERIAL (PK) | Auto-incrementing unique identifier for each threshold record. | 1 | System-generated |
| ratio_name | VARCHAR(50) | Name of the capital ratio this threshold applies to. Matches column names in capital_ratios. | cet1_ratio | Basel III / FDIC regulation text |
| threshold_type | VARCHAR(30) | Category of the threshold (e.g., minimum, conservation_buffer, effective_minimum, well_capitalized, gsib_surcharge). | effective_minimum | Basel III / FDIC regulation text |
| threshold_value | NUMERIC(10,6) | Numeric threshold expressed as a decimal fraction (not percentage). | 0.070000 | Basel III / FDIC regulation text |
| applies_to | VARCHAR(30) | Scope of applicability. 'ALL' for universal thresholds or a specific bank name for G-SIB surcharges. Defaults to 'ALL'. | ALL | FSB G-SIB Assessment Methodology |
| effective_date | DATE | Date from which this threshold is effective. Defaults to 2019-01-01 (full Basel III phase-in). | 2019-01-01 | Regulatory publication date |
| source | VARCHAR(200) | Citation of the regulatory document or framework that establishes this threshold. | Basel III Framework, BCBS 2010 | Regulatory documentation |

---

## 5. variance_log

Period-over-period variance analysis for each capital ratio, capturing
quarter-over-quarter (QoQ) and year-over-year (YoY) movements with
decomposition and commentary.

| Field Name | Data Type | Description | Example Value | Source |
|---|---|---|---|---|
| variance_id | SERIAL (PK) | Auto-incrementing unique identifier for each variance record. | 101 | System-generated |
| bank_id | INTEGER (FK) | Foreign key referencing `banks.bank_id`. | 1 | System join key |
| ratio_name | VARCHAR(50) | Name of the capital ratio being compared. | cet1_ratio | Carried from capital_ratios |
| period_current | VARCHAR(7) | The more recent reporting quarter being analyzed. | 2023-Q4 | Carried from capital_ratios |
| period_prior | VARCHAR(7) | The earlier reporting quarter used as the comparison baseline. | 2023-Q3 | Derived (prior quarter or prior year) |
| comparison_type | VARCHAR(5) | Type of comparison: 'QoQ' for quarter-over-quarter or 'YoY' for year-over-year. | QoQ | System logic |
| value_current | NUMERIC(10,6) | Ratio value in the current period, as a decimal fraction. | 0.134000 | capital_ratios for period_current |
| value_prior | NUMERIC(10,6) | Ratio value in the prior period, as a decimal fraction. | 0.131500 | capital_ratios for period_prior |
| absolute_change_bps | NUMERIC(10,2) | Absolute change between periods expressed in basis points (1 bp = 0.0001). | 25.00 | Computed: (value_current - value_prior) * 10000 |
| pct_change | NUMERIC(10,4) | Percentage change relative to the prior period value. | 1.9012 | Computed: (value_current - value_prior) / value_prior * 100 |
| direction | VARCHAR(10) | Directional indicator of the change. | Increase | Computed from sign of absolute_change_bps |
| is_significant | BOOLEAN | Flag indicating whether the change exceeds the materiality threshold (e.g., 50 bps). | FALSE | Computed from absolute_change_bps vs threshold |
| numerator_effect_bps | NUMERIC(10,2) | Portion of the ratio change attributable to movement in the numerator (capital), in basis points. | 18.00 | Computed (variance decomposition) |
| denominator_effect_bps | NUMERIC(10,2) | Portion of the ratio change attributable to movement in the denominator (RWA or leverage exposure), in basis points. | 7.00 | Computed (variance decomposition) |
| commentary | TEXT | Auto-generated narrative describing the variance, its drivers, and significance. | CET1 ratio increased 25 bps QoQ driven primarily by capital growth. | Generated by src/variance_engine.py |
| computed_at | TIMESTAMP | Timestamp of when the variance was calculated. Defaults to NOW(). | 2024-02-01 15:05:00 | System-generated |

Index on (bank_id, ratio_name, period_current).

---

## 6. validation_checks

Data quality and governance log recording the results of automated validation
rules executed during each pipeline run.

| Field Name | Data Type | Description | Example Value | Source |
|---|---|---|---|---|
| check_id | SERIAL (PK) | Auto-incrementing unique identifier for each validation check result. | 200 | System-generated |
| check_name | VARCHAR(100) | Descriptive name of the validation rule that was executed. | tier1_equals_cet1_plus_at1 | Defined in src/validation.py |
| check_type | VARCHAR(30) | Category of the validation check (e.g., completeness, consistency, range, reconciliation). | consistency | Defined in src/validation.py |
| bank_id | INTEGER | Bank the check was performed against. Nullable for system-wide checks. | 1 | Context of the check execution |
| report_quarter | VARCHAR(7) | Reporting quarter the check was performed against. Nullable for cross-quarter checks. | 2023-Q4 | Context of the check execution |
| passed | BOOLEAN | Whether the validation check passed (TRUE) or failed (FALSE). | TRUE | Computed by validation logic |
| details | TEXT | Human-readable details or error message if the check failed. Nullable when passed. | Tier 1 capital equals CET1 + AT1 for all records. | Generated by src/validation.py |
| checked_at | TIMESTAMP | Timestamp of when the validation check was executed. Defaults to NOW(). | 2024-02-01 15:10:00 | System-generated |
