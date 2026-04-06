# Data Lineage

This document traces how data flows through the Regulatory Capital and Compliance Variance Reporting System, from synthetic generation through final outputs. Each stage is described with its inputs, outputs, transformations, row counts, and data quality gates.

---

## Flow Diagram

```
+-------------------------------------------+
|  SOURCE: Synthetic Call Report Generator   |
|  src/generate_data.py                      |
|  Output: data/raw/call_report_data.csv     |
|  120 rows (10 banks x 12 quarters)         |
+---------------------+---------------------+
                      |
                      v
+-------------------------------------------+
|  INGESTION: CSV to PostgreSQL              |
|  src/ingest.py                             |
|  Table: quarterly_financials               |
|  120 rows                                  |
+---------------------+---------------------+
                      |
                      v
+-------------------------------------------+
|  COMPUTATION: Capital Ratio Engine         |
|  src/compute_ratios.py                     |
|  Table: capital_ratios                     |
|  120 rows                                  |
+---------------------+---------------------+
                      |
                      v
+-------------------------------------------+
|  VARIANCE: Decomposition & Commentary      |
|  src/variance_engine.py                    |
|  Table: variance_log                       |
|  760 rows (440 QoQ + 320 YoY)             |
+---------------------+---------------------+
                      |
                      v
+-------------------------------------------+
|  VALIDATION: Data Quality Checks           |
|  src/validation.py                         |
|  Table: validation_checks                  |
|  12 checks                                 |
+---------------------+---------------------+
                      |
          +-----------+-----------+
          |           |           |
          v           v           v
+-------------+ +-----------+ +-----------+
| Excel Report| | Dashboard | |   Docs    |
| src/excel_  | | src/dash  | | docs/     |
| report.py   | | board.py  | | (4 files) |
| 13 sheets   | | 2 pages   | |           |
+-------------+ +-----------+ +-----------+
```

---

## Stage 1: Synthetic Data Generation

| Attribute     | Detail                                                              |
|---------------|---------------------------------------------------------------------|
| Script        | `src/generate_data.py`                                              |
| Input         | Hardcoded bank parameters (10 banks), quarter definitions (Q1 2021 through Q4 2023) |
| Output        | `data/raw/call_report_data.csv`                                     |
| Row count     | 120 (10 banks x 12 quarters)                                       |
| Determinism   | Seeded with `random.seed(42)` for reproducibility                   |

### What it does

Generates realistic FDIC Call Report data for 10 U.S. banking institutions spanning four size categories (G-SIB, Large Regional, Regional, Community). Each bank has calibrated base parameters including total assets, RWA density ranges, CET1 targets, and asset growth rates. The generator produces quarter-over-quarter progression with built-in scenario narratives:

- **M&T Bank Q2 2023**: Simulates an acquisition with an 8% single-quarter asset spike and elevated RWA density (0.82), coupled with reduced net income from integration costs.
- **Zions Bancorporation Q3 2022**: Engineers a near-breach scenario where CET1 drops within 50bps of the 7.0% effective minimum, followed by a multi-quarter recovery arc.
- **Glacier Bancorp**: Maintains consistently high CET1 targets (minimum 13.0%) to represent a well-capitalized community bank baseline.

### Columns produced

`bank_name`, `report_quarter`, `report_date`, `total_assets`, `risk_weighted_assets`, `cet1_capital`, `additional_tier1_capital`, `tier1_capital`, `tier2_capital`, `total_capital`, `total_leverage_exposure`, `net_income`, `loan_loss_provisions`, `retained_earnings`

### Data quality gate

The generator runs inline cross-foot assertions before writing the CSV:

- `tier1_capital == cet1_capital + additional_tier1_capital` for all 120 rows
- `total_capital == tier1_capital + tier2_capital` for all 120 rows

If either assertion fails, the script terminates without producing output.

---

## Stage 2: Data Ingestion

| Attribute     | Detail                                                              |
|---------------|---------------------------------------------------------------------|
| Script        | `src/ingest.py`                                                     |
| Input         | `data/raw/call_report_data.csv`, PostgreSQL `banks` reference table |
| Output        | PostgreSQL `quarterly_financials` table                             |
| Row count     | 120                                                                 |
| Idempotent    | Yes (deletes existing rows before insert)                           |

### What it does

Reads the raw CSV into a pandas DataFrame, maps each `bank_name` to its `bank_id` from the `banks` reference table, and bulk-inserts all records into the `quarterly_financials` table. The ingestion is idempotent: it issues `DELETE FROM quarterly_financials` before loading to support safe re-runs.

### Tables involved

| Table                  | Role                                | Key columns                                       |
|------------------------|-------------------------------------|----------------------------------------------------|
| `banks`                | Reference (pre-seeded)              | `bank_id`, `bank_name`, `size_category`, `is_gsib` |
| `quarterly_financials` | Target                              | `bank_id`, `report_quarter`, all financial fields   |

### Data quality gate

- Validates that every `bank_name` in the CSV maps to an existing `bank_id` in the `banks` table. Raises `ValueError` and aborts if any bank is missing.
- Prints a verification summary showing quarter counts and asset ranges per bank.

---

## Stage 3: Capital Ratio Computation

| Attribute     | Detail                                                              |
|---------------|---------------------------------------------------------------------|
| Script        | `src/compute_ratios.py`                                             |
| Input         | PostgreSQL `quarterly_financials` joined with `banks`               |
| Output        | PostgreSQL `capital_ratios` table                                   |
| Row count     | 120 (one ratio record per bank-quarter)                             |
| Idempotent    | Yes (deletes existing rows before insert)                           |

### What it does

Computes four Basel III capital adequacy ratios for every bank-quarter pair:

| Ratio                | Formula                                 |
|----------------------|-----------------------------------------|
| CET1 Ratio           | `cet1_capital / risk_weighted_assets`   |
| Tier 1 Ratio         | `tier1_capital / risk_weighted_assets`  |
| Total Capital Ratio  | `total_capital / risk_weighted_assets`  |
| Leverage Ratio       | `tier1_capital / total_leverage_exposure`|

Each ratio is then classified against regulatory thresholds defined in `config/config.py`. G-SIB surcharges (JPMorgan 4.5%, Bank of America 3.0%, Wells Fargo 2.0%, Citigroup 3.0%) are added to risk-based ratio thresholds. Classification follows a four-tier scheme:

| Status            | Condition                                                    |
|-------------------|--------------------------------------------------------------|
| `WELL_CAPITALIZED`| Ratio >= well-capitalized threshold (+ G-SIB surcharge)      |
| `ADEQUATE`        | Ratio >= effective minimum + 50bps near-breach buffer        |
| `NEAR_BREACH`     | Ratio >= absolute minimum but below the near-breach buffer   |
| `BREACH`          | Ratio < absolute minimum                                     |

The `overall_status` for each bank-quarter is set to the worst (highest severity) status across all four ratios.

### Columns produced

`bank_id`, `report_quarter`, `cet1_ratio`, `tier1_ratio`, `total_capital_ratio`, `leverage_ratio`, `cet1_status`, `tier1_status`, `total_capital_status`, `leverage_status`, `overall_status`

### Data quality gate

- Prints a full ratio and status matrix for all 120 bank-quarter records, flagging any `NEAR_BREACH` or `BREACH` entries.
- Runs scenario-specific assertions:
  - Zions Bancorporation Q3 2022 must show `NEAR_BREACH` status.
  - Glacier Bancorp must be `WELL_CAPITALIZED` across all 12 quarters.

---

## Stage 4: Variance Decomposition and Commentary

| Attribute     | Detail                                                              |
|---------------|---------------------------------------------------------------------|
| Script        | `src/variance_engine.py`                                            |
| Input         | PostgreSQL `quarterly_financials`, `capital_ratios`, `banks`        |
| Output        | PostgreSQL `variance_log` table                                     |
| Row count     | 760 total (440 QoQ + 320 YoY)                                      |
| Idempotent    | Yes (deletes existing rows before insert)                           |

### Row count derivation

For each of 10 banks and 4 ratios:

- **QoQ (quarter-over-quarter)**: Quarters 2 through 12 each have a prior quarter, yielding 11 comparisons per bank per ratio. Total: 10 x 4 x 11 = 440.
- **YoY (year-over-year)**: Quarters 5 through 12 each have a same-quarter-prior-year, yielding 8 comparisons per bank per ratio. Total: 10 x 4 x 8 = 320.

### What it does

For each bank-quarter-ratio combination, the engine:

1. **Computes absolute change** in basis points and percentage change from the prior period.
2. **Classifies direction** as `UP`, `DOWN`, or `FLAT` (with a 0.01bps threshold).
3. **Flags significance** at the configurable threshold (default: 10bps).
4. **Decomposes the variance** into numerator effect (capital change) and denominator effect (RWA or leverage exposure change), using the formula:
   - Numerator effect = `(C2 - C1) / R1`
   - Denominator effect = `C2 * (1/R2 - 1/R1)`
   - Interaction term is allocated to the larger absolute driver.
5. **Generates natural-language commentary** for significant variances, incorporating the primary driver, dollar-formatted capital and denominator changes, and contextual reasoning (earnings performance, asset growth, capital distributions). Near-breach and breach records receive additional monitoring language.

### Columns produced

`bank_id`, `ratio_name`, `period_current`, `period_prior`, `comparison_type`, `value_current`, `value_prior`, `absolute_change_bps`, `pct_change`, `direction`, `is_significant`, `numerator_effect_bps`, `denominator_effect_bps`, `commentary`

### Data quality gate

- Prints the top 5 largest increases and top 5 largest declines with commentary excerpts.
- Surfaces all records where commentary flags proximity to regulatory minimums.
- Runs an M&T Bank Q2 2023 decomposition check to confirm the acquisition-driven variance is correctly attributed to the denominator (RWA growth).

---

## Stage 5: Data Validation

| Attribute     | Detail                                                              |
|---------------|---------------------------------------------------------------------|
| Script        | `src/validation.py`                                                 |
| Input         | PostgreSQL `quarterly_financials`, `capital_ratios`, `variance_log`, `banks` |
| Output        | PostgreSQL `validation_checks` table                                |
| Row count     | 12 check results                                                    |
| Idempotent    | Yes (deletes existing rows before insert)                           |

### What it does

Executes 12 validation checks organized into four categories. Each check produces a pass/fail result with a details string and is persisted for audit traceability.

#### Cross-foot checks (3)

| Check                                    | Assertion                                                          |
|------------------------------------------|--------------------------------------------------------------------|
| `tier1_equals_cet1_plus_at1`             | `tier1_capital == cet1_capital + additional_tier1_capital` (tolerance: $1,000) |
| `total_capital_equals_tier1_plus_tier2`  | `total_capital == tier1_capital + tier2_capital` (tolerance: $1,000)|
| `ratio_recalculation`                    | All 4 ratios recomputed from raw financials match stored values (tolerance: 0.01%) |

#### Bounds checks (4)

| Check                    | Assertion                                              |
|--------------------------|--------------------------------------------------------|
| `ratios_between_0_and_1` | All 480 ratio values (120 rows x 4 ratios) are in [0, 1] |
| `positive_assets`        | All `total_assets` values are positive                 |
| `positive_rwa`           | All `risk_weighted_assets` values are positive         |
| `rwa_less_than_assets`   | RWA does not exceed 1.5x total assets                  |

#### Completeness checks (3)

| Check                  | Assertion                                                |
|------------------------|----------------------------------------------------------|
| `no_missing_quarters`  | Each bank has exactly 12 quarterly records                |
| `no_null_ratios`       | No null values across 480 ratio cells                    |
| `no_null_financials`   | No null values across 1,320 financial cells (120 rows x 11 columns) |

#### Consistency checks (2)

| Check                         | Assertion                                                            |
|-------------------------------|----------------------------------------------------------------------|
| `status_matches_threshold`    | All 480 status assignments match independent threshold recalculation (with G-SIB surcharges) |
| `variance_direction_matches`  | All 760 variance directions (`UP`/`DOWN`/`FLAT`) match the sign of `absolute_change_bps` (1bps tolerance) |

### Columns produced

`check_name`, `check_type`, `bank_id`, `report_quarter`, `passed`, `details`

### Data quality gate

This stage **is** the data quality gate for the entire pipeline. All 12 checks must pass before outputs are considered reliable. The validation report is printed to the console with a pass/fail summary.

---

## Stage 6: Outputs

Data from the PostgreSQL tables feeds three independent output channels. All outputs read from the same validated tables, ensuring consistency across delivery formats.

### 6a. Excel Report

| Attribute     | Detail                                                              |
|---------------|---------------------------------------------------------------------|
| Script        | `src/excel_report.py`                                               |
| Input         | PostgreSQL `banks`, `quarterly_financials`, `capital_ratios`, `variance_log`, `validation_checks` |
| Output        | `reports/capital_adequacy_report.xlsx`                              |
| Sheets        | 13 (1 executive summary + 10 bank-specific + 1 variance + 1 validation) |

The workbook includes conditional formatting with color-coded status indicators (green for well-capitalized, amber for adequate, orange for near-breach, red for breach), embedded trend line charts, variance commentary, and a validation results sheet.

### 6b. Interactive Dashboard

| Attribute     | Detail                                                              |
|---------------|---------------------------------------------------------------------|
| Script        | `src/dashboard.py`                                                  |
| Input         | PostgreSQL `banks`, `quarterly_financials`, `capital_ratios`, `variance_log` |
| Output        | Plotly Dash application at `localhost:8051`                         |
| Pages         | 2 (Portfolio Compliance Overview, Bank Deep Dive)                   |

Page 1 provides a portfolio-wide compliance overview with status distributions and cross-bank comparisons. Page 2 enables bank-specific drill-down with ratio trend visualization and variance detail tables.

### 6c. Documentation

| Attribute     | Detail                                         |
|---------------|-------------------------------------------------|
| Location      | `docs/` directory                               |
| Files         | 4 documentation files                           |

Supporting documentation covering system architecture, data lineage, validation methodology, and usage instructions.

---

## Database Table Summary

| Table                  | Written by            | Row count | Read by                                                     |
|------------------------|-----------------------|-----------|--------------------------------------------------------------|
| `banks`                | Database seed/setup   | 10        | `ingest.py`, `compute_ratios.py`, `variance_engine.py`, `validation.py`, `excel_report.py`, `dashboard.py` |
| `quarterly_financials` | `ingest.py`           | 120       | `compute_ratios.py`, `variance_engine.py`, `validation.py`, `excel_report.py`, `dashboard.py` |
| `capital_ratios`       | `compute_ratios.py`   | 120       | `variance_engine.py`, `validation.py`, `excel_report.py`, `dashboard.py` |
| `variance_log`         | `variance_engine.py`  | 760       | `validation.py`, `excel_report.py`, `dashboard.py`           |
| `validation_checks`    | `validation.py`       | 12        | `excel_report.py`                                            |

---

## Pipeline Execution Order

The pipeline must be executed in strict sequential order due to table-level dependencies:

```
1. generate_data.py    -- no DB dependency; writes CSV
2. ingest.py           -- requires: banks table, CSV from step 1
3. compute_ratios.py   -- requires: quarterly_financials from step 2
4. variance_engine.py  -- requires: quarterly_financials + capital_ratios from steps 2-3
5. validation.py       -- requires: all tables from steps 2-4
6. excel_report.py     -- requires: all tables from steps 2-5
   dashboard.py        -- requires: all tables from steps 2-4 (runs independently)
```

Each stage from step 2 onward is idempotent. Running `DELETE FROM <table>` before insert ensures that re-execution produces identical results without duplication.
