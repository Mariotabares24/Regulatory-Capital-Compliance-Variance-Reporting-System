# Complete Project Walkthrough
## Regulatory Capital & Compliance Variance Reporting System

**A line-by-line, concept-by-concept guide to every piece of this project.**

This document is written so that someone with zero experience in analytics, banking, or Python can read it front-to-back and understand exactly what this system does, why it exists, how every file works, and what every business concept means. Nothing is assumed. Nothing is skipped.

---

## Table of Contents

1. [The Business Problem: What This Project Solves](#1-the-business-problem)
2. [Banking Concepts You Need to Know First](#2-banking-concepts)
3. [The Technology Stack Explained](#3-technology-stack)
4. [Project Architecture: How Everything Connects](#4-project-architecture)
5. [File-by-File Deep Dive](#5-file-by-file-deep-dive)
   - [5.1 config/config.py — The Rulebook](#51-configconfigpy)
   - [5.2 sql/01_create_schema.sql — The Database Blueprint](#52-sql01_create_schemasql)
   - [5.3 src/generate_data.py — The Data Factory](#53-srcgenerate_datapy)
   - [5.4 src/ingest.py — The Data Loader](#54-srcingestpy)
   - [5.5 src/compute_ratios.py — The Ratio Engine](#55-srccompute_ratiospy)
   - [5.6 src/variance_engine.py — The Change Detector](#56-srcvariance_enginepy)
   - [5.7 src/validation.py — The Quality Inspector](#57-srcvalidationpy)
   - [5.8 src/excel_report.py — The Report Builder](#58-srcexcel_reportpy)
   - [5.9 src/dashboard.py — The Live Monitor](#59-srcdashboardpy)
   - [5.10 tests/ — The Safety Net](#510-tests)
   - [5.11 sql/02_ratio_queries.sql — SQL Portfolio Showcase](#511-sql02_ratio_queriessql)
   - [5.12 sql/03_variance_queries.sql — SQL Variance Showcase](#512-sql03_variance_queriessql)
6. [The Data Flow: Following One Number Through the Entire Pipeline](#6-data-flow)
7. [Key Scenarios and What They Prove](#7-key-scenarios)
8. [How This Maps to Resume Bullet Points](#8-resume-mapping)
9. [Glossary of Every Technical Term Used](#9-glossary)

---

## 1. The Business Problem

### What does a Risk Reporting Analyst at a bank actually do?

Every quarter (every 3 months), banks are required by law to report their financial health to regulators — the FDIC (Federal Deposit Insurance Corporation) and the Federal Reserve. These reports are called **Call Reports**. Think of them as a bank's quarterly report card.

The regulators want to know one fundamental thing: **Does this bank have enough money set aside to survive losses?**

That "money set aside" is called **capital**. The ratios that measure whether a bank has enough capital are called **capital adequacy ratios**. There are rules about how low these ratios are allowed to go. Those rules come from an international framework called **Basel III**.

### What's wrong with how banks currently do this?

In many banks today, the quarterly reporting cycle looks like this:

1. Someone downloads raw data from multiple internal systems
2. They paste it into Excel spreadsheets
3. They manually calculate the ratios using formulas they typed into cells
4. They compare this quarter to last quarter by eyeballing the numbers
5. They write up explanations by hand: "CET1 went down because..."
6. They format the report manually — adjusting fonts, colors, borders
7. They email it to their manager

This process is:
- **Slow** — takes days of manual work each quarter
- **Error-prone** — a single typo in a formula breaks everything
- **Inconsistent** — different analysts explain changes differently
- **Not auditable** — if a regulator asks "how did you compute this?", you have to reconstruct the steps

### What this project builds instead

An **automated pipeline** that does all 7 steps above with zero manual intervention:

1. **Ingest** raw financial data into a database (not Excel)
2. **Compute** all four capital ratios using validated formulas
3. **Detect** which ratios changed significantly from last quarter
4. **Decompose** every change into "what caused it" (was it the capital going up? or the risk going up?)
5. **Generate** English-language explanations automatically
6. **Produce** a formatted Excel report with charts, colors, and proper formatting
7. **Serve** an interactive dashboard where you can explore any bank, any quarter

The entire thing runs with one command. No manual steps. No room for error.

---

## 2. Banking Concepts You Need to Know First

### What is Capital?

Capital is the bank's own money — the money that belongs to the bank's shareholders, not to its depositors or creditors. Think of it like a cushion. If the bank makes bad loans and loses money, the capital absorbs those losses before depositors lose a single dollar.

There are different qualities of capital, organized in tiers:

**CET1 Capital (Common Equity Tier 1)** — the highest quality. This is:
- Common stock (shares the bank sold to investors)
- Retained earnings (profits the bank kept instead of paying out as dividends)
- Accumulated other comprehensive income

This is the "purest" form of capital because it's permanently available to absorb losses. You can't take it back. If the bank loses money, this is the first thing that shrinks.

**Additional Tier 1 Capital (AT1)** — slightly lower quality. Things like preferred stock and certain hybrid instruments. Still good, but has some conditions attached.

**Tier 1 Capital** = CET1 + Additional Tier 1. This is the bank's "core" capital.

**Tier 2 Capital** — even lower quality. Subordinated debt (loans to the bank that get paid back last if the bank fails), certain loan loss reserves. This is backup capital.

**Total Capital** = Tier 1 + Tier 2. Everything the bank can count toward its regulatory capital.

### What are Risk-Weighted Assets (RWA)?

A bank holds many types of assets: cash, government bonds, corporate loans, mortgages, trading positions. Each type of asset carries different risk.

Cash has zero risk — it's cash. A US Treasury bond has nearly zero risk — the US government will almost certainly pay you back. A loan to a small startup? Much riskier — they might default.

**Risk-Weighted Assets** is a way to measure the total riskiness of everything a bank owns. Each asset is multiplied by a "risk weight":

| Asset Type | Risk Weight | Example |
|---|---|---|
| Cash, US Treasuries | 0% | $100M in cash = $0 RWA |
| Agency mortgage-backed securities | 20% | $100M in agency MBS = $20M RWA |
| Residential mortgages | 50% | $100M in mortgages = $50M RWA |
| Corporate loans | 100% | $100M in corporate loans = $100M RWA |
| Speculative investments | 150% | $100M in speculative = $150M RWA |

So a bank with $1 trillion in total assets might have only $650 billion in RWA, because a lot of those assets are low-risk.

### The Four Capital Ratios

Now we can define the four ratios that regulators care about:

**1. CET1 Ratio = CET1 Capital / Risk-Weighted Assets**

This is the most important ratio. It answers: "For every dollar of risk this bank is taking, how many cents of the highest-quality capital does it have as a cushion?"

Example: If a bank has $100 billion in CET1 capital and $800 billion in RWA:
CET1 Ratio = $100B / $800B = 0.125 = 12.5%

**2. Tier 1 Ratio = Tier 1 Capital / Risk-Weighted Assets**

Same idea, but using the broader Tier 1 capital (CET1 + Additional Tier 1).

**3. Total Capital Ratio = Total Capital / Risk-Weighted Assets**

The broadest risk-based ratio. Uses all capital (Tier 1 + Tier 2) against RWA.

**4. Leverage Ratio = Tier 1 Capital / Total Leverage Exposure**

This is different from the other three. Instead of dividing by risk-weighted assets, it divides by **total leverage exposure** (basically total assets plus off-balance-sheet items). This is a backstop — it prevents a bank from gaming the risk weights. Even if a bank claims all its assets are low-risk, the leverage ratio still catches it if total capital is thin relative to total assets.

### Regulatory Thresholds: The Minimums

Basel III sets minimum values for each ratio. If a bank falls below these, it faces consequences:

| Ratio | Absolute Minimum | Conservation Buffer | Effective Minimum | Well-Capitalized |
|---|---|---|---|---|
| CET1 | 4.5% | +2.5% | 7.0% | 6.5% |
| Tier 1 | 6.0% | +2.5% | 8.5% | 8.0% |
| Total Capital | 8.0% | +2.5% | 10.5% | 10.0% |
| Leverage | 4.0% | N/A | 4.0% | 5.0% |

- **Absolute Minimum**: Fall below this and the bank is in serious regulatory trouble.
- **Conservation Buffer (2.5%)**: An extra cushion on top of the minimum. If you're between the minimum and the effective minimum, the bank faces restrictions — it can't pay dividends or buy back shares freely.
- **Effective Minimum**: Minimum + buffer. This is the real target for healthy banks.
- **Well-Capitalized**: The FDIC's standard for a bank that's in good shape. Most banks aim to stay here.

### G-SIB Surcharges

The largest, most interconnected banks — called **Global Systemically Important Banks (G-SIBs)** — face even higher requirements. The logic: if JPMorgan fails, it doesn't just hurt JPMorgan's shareholders. It could trigger a global financial crisis. So these banks need extra capital.

In this project, the G-SIB surcharges are:
- JPMorgan Chase: +4.5% (the highest — it's the largest bank)
- Bank of America: +3.0%
- Citigroup: +3.0%
- Wells Fargo: +2.0%

This means JPMorgan's effective CET1 minimum is 7.0% + 4.5% = 11.5%. A non-G-SIB bank's minimum is just 7.0%.

### What is a "basis point"?

One basis point (bps) = 0.01%. So:
- 50 bps = 0.50%
- 100 bps = 1.00%
- 144 bps = 1.44%

Bankers use basis points instead of percentages because the changes they track are small. Saying "the ratio dropped 144 basis points" is more precise and standard than saying "the ratio dropped 1.44 percentage points."

### What happens when a bank breaches the minimum?

This project classifies every bank-quarter into one of four statuses:

- **WELL_CAPITALIZED**: The bank's ratio is above the "well-capitalized" threshold. Everything is fine. This is where every bank wants to be.
- **ADEQUATE**: The ratio is above the effective minimum (including buffer) but below the well-capitalized threshold. The bank is okay but should be watched.
- **NEAR_BREACH**: The ratio is above the absolute minimum but within 50 basis points of the effective minimum. This is a warning zone. In our project, this triggers special commentary: "The bank is approaching regulatory minimums and should be monitored closely."
- **BREACH**: The ratio is below the absolute minimum. In real life, this triggers immediate regulatory action — the bank may be forced to stop paying dividends, raise capital, or even be seized by the FDIC.

---

## 3. Technology Stack

### PostgreSQL (the database)

PostgreSQL is a **relational database** — it stores data in tables with rows and columns, like a very powerful Excel. Unlike Excel:
- It can handle millions of rows without slowing down
- It enforces rules (e.g., "this column can't be empty", "this value must be unique")
- Multiple programs can read and write to it simultaneously
- It keeps an audit trail of what's stored and when

In this project, PostgreSQL stores 6 tables holding all the raw data, computed ratios, variance records, and validation results.

### Python (the programming language)

Python is the language that ties everything together. Each Python file (`src/*.py`) performs a specific step in the pipeline. Key libraries used:

- **pandas**: Think of it as "Excel inside Python." It lets you load CSV files, filter rows, compute new columns, and manipulate tabular data with code instead of clicking.
- **SQLAlchemy**: The bridge between Python and PostgreSQL. It lets Python code read from and write to the database using Python syntax instead of raw SQL.
- **openpyxl**: A library for creating Excel files programmatically — adding sheets, formatting cells, embedding charts, all from Python code.
- **Plotly / Dash**: Plotly creates interactive charts (hover to see values, zoom in, etc.). Dash wraps those charts into a web application — an interactive dashboard you view in your browser.
- **pytest**: A testing framework. You write functions that check "is this true?" and pytest runs them all and tells you what passed and what failed.

### SQL (Structured Query Language)

SQL is the language used to talk to databases. In this project, SQL files define the table structures (CREATE TABLE) and demonstrate analytical queries (SELECT, JOIN, WINDOW functions). The Python code also uses SQL internally via SQLAlchemy.

---

## 4. Project Architecture

Here is the complete flow of data through the system, from start to finish:

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        CONFIGURATION LAYER                              │
│  config/config.py                                                       │
│  - Basel III thresholds (4.5%, 6.0%, 8.0%, 4.0%)                       │
│  - G-SIB surcharges (JPM 4.5%, BAC 3.0%, WFC 2.0%, C 3.0%)           │
│  - 10 bank definitions with size categories                            │
│  - Database connection settings                                         │
│  - File path constants                                                  │
└──────────────────────────────────┬──────────────────────────────────────┘
                                   │ (used by every module below)
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        DATABASE LAYER                                   │
│  sql/01_create_schema.sql                                               │
│  - Creates 6 tables: banks, quarterly_financials, capital_ratios,      │
│    regulatory_thresholds, variance_log, validation_checks              │
│  - Seeds 10 banks and 18 threshold reference records                   │
│  - Creates indexes for fast queries                                     │
└──────────────────────────────────┬──────────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  STEP 1: DATA GENERATION                                                │
│  src/generate_data.py                                                   │
│                                                                         │
│  Creates synthetic FDIC Call Report data:                               │
│  - 10 banks × 12 quarters = 120 rows                                  │
│  - Realistic financial figures (JPM ~$3.4T, Glacier ~$18B)             │
│  - Engineered scenarios (Zions near-breach, M&T Bank RWA spike)        │
│  - Output: data/raw/call_report_data.csv                               │
└──────────────────────────────────┬──────────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  STEP 2: DATA INGESTION                                                 │
│  src/ingest.py                                                          │
│                                                                         │
│  Reads the CSV and loads it into PostgreSQL:                            │
│  - Maps bank names to database IDs                                     │
│  - Inserts 120 rows into quarterly_financials table                    │
│  - Prints verification summary                                         │
└──────────────────────────────────┬──────────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  STEP 3: RATIO COMPUTATION                                              │
│  src/compute_ratios.py                                                  │
│                                                                         │
│  For each of the 120 bank-quarter records:                             │
│  - Computes 4 ratios (CET1, Tier 1, Total Capital, Leverage)          │
│  - Classifies each into a status (WELL_CAPITALIZED → BREACH)          │
│  - Applies G-SIB surcharges for the 4 largest banks                   │
│  - Determines overall status (worst of the four)                       │
│  - Inserts 120 rows into capital_ratios table                          │
└──────────────────────────────────┬──────────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  STEP 4: VARIANCE ANALYSIS                                              │
│  src/variance_engine.py                                                 │
│                                                                         │
│  For each bank, for each ratio:                                        │
│  - Computes QoQ change (this quarter vs last quarter)                  │
│  - Computes YoY change (this quarter vs same quarter last year)        │
│  - Decomposes each change: was it the capital? or the RWA?             │
│  - Generates English-language commentary for significant changes       │
│  - Inserts 760 rows into variance_log table                            │
└──────────────────────────────────┬──────────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  STEP 5: VALIDATION                                                     │
│  src/validation.py                                                      │
│                                                                         │
│  Runs 12 quality checks:                                               │
│  - Cross-foot: do the components add up correctly?                     │
│  - Bounds: are all values within reasonable ranges?                    │
│  - Completeness: is any data missing?                                  │
│  - Consistency: do the statuses and directions match the math?         │
│  - Inserts 12 rows into validation_checks table                        │
└──────────────────────────────────┬──────────────────────────────────────┘
                                   │
                    ┌──────────────┴──────────────┐
                    ▼                             ▼
┌────────────────────────────┐  ┌────────────────────────────────────────┐
│  STEP 6: EXCEL REPORT      │  │  STEP 7: INTERACTIVE DASHBOARD         │
│  src/excel_report.py       │  │  src/dashboard.py                      │
│                            │  │                                        │
│  Generates a 13-sheet      │  │  Serves a 2-page web dashboard:       │
│  Excel workbook:           │  │                                        │
│  - Cover page              │  │  Page 1: Portfolio Overview            │
│  - Portfolio summary       │  │  - Status summary cards                │
│  - 10 individual banks     │  │  - Ratio comparison bar chart          │
│  - Thresholds reference    │  │  - Historical trend lines              │
│                            │  │                                        │
│  With charts, conditional  │  │  Page 2: Bank Deep Dive               │
│  formatting, and variance  │  │  - Select any bank                     │
│  commentary.               │  │  - KRI cards with QoQ arrows           │
│                            │  │  - Waterfall decomposition chart       │
│  Output:                   │  │  - Auto-generated commentary           │
│  capital_adequacy_report   │  │  - Variance history table              │
│  .xlsx                     │  │                                        │
└────────────────────────────┘  │  Runs at http://localhost:8051         │
                                └────────────────────────────────────────┘
```

---

## 5. File-by-File Deep Dive

### 5.1 config/config.py

**What it is:** The single source of truth for all business rules and configuration. Every other file in the project imports from here.

**Why it matters:** In a real bank, regulatory thresholds are defined once and referenced everywhere. If a threshold changes (say the conservation buffer increases from 2.5% to 3.0%), you change it in ONE place and the entire system updates — ratios, statuses, reports, dashboard, everything.

**What's inside:**

**REGULATORY_THRESHOLDS** — A nested dictionary containing all Basel III minimums. For example:
```python
'cet1_ratio': {
    'minimum': 0.045,           # 4.5% — the absolute floor
    'conservation_buffer': 0.025, # 2.5% — the extra cushion
    'effective_minimum': 0.070,  # 7.0% — minimum + buffer
    'well_capitalized': 0.065,   # 6.5% — FDIC's "good health" mark
}
```

Note that the well-capitalized threshold (6.5%) is actually lower than the effective minimum (7.0%). This seems counterintuitive but it's how the FDIC defines it — "well-capitalized" under Prompt Corrective Action (PCA) is a separate standard from the Basel III buffer requirement.

**GSIB_SURCHARGES** — Extra capital requirements for the four largest banks. These numbers are added on top of the effective minimum and well-capitalized thresholds for risk-based ratios (CET1, Tier 1, Total Capital) but NOT for the leverage ratio.

**BANKS** — A dictionary of all 10 banks with their size category and stock ticker. The size categories matter because they determine how the data is sorted in reports and which banks get G-SIB surcharges.

**NEAR_BREACH_BPS = 50** — If a bank's ratio is within 50 basis points (0.50%) of the effective minimum, it's flagged as NEAR_BREACH. This is an early warning system.

**SIGNIFICANT_VARIANCE_BPS = 10** — If a ratio changes by 10 or more basis points (0.10%) from one quarter to the next, that change is considered "significant" and gets a commentary explanation.

**DATABASE_URL** — The connection string for PostgreSQL, assembled from environment variables. The `.env` file stores the actual password so it never appears in code that gets pushed to GitHub.

**File path constants** — Where raw data lives, where processed data goes, where the Excel report gets saved. Using `pathlib.Path` means the paths work on both Windows and Mac.

---

### 5.2 sql/01_create_schema.sql

**What it is:** The blueprint for the entire database. When this file runs, it creates all 6 tables, their columns, their relationships, and their initial data.

**Why it matters:** In a real reporting system, the database schema IS the data model. It defines what data exists, how it's structured, and what constraints keep it clean.

**The 6 tables:**

**`banks` (10 rows)** — The reference table. Every bank gets:
- A unique `bank_id` (auto-incrementing integer: 1, 2, 3...)
- Its name, size category, ticker symbol
- Whether it's a G-SIB (TRUE/FALSE)
- Its G-SIB surcharge (NULL for non-G-SIBs)

This is a **dimension table** — it describes "who" rather than "what happened."

**`quarterly_financials` (120 rows)** — The raw data. Every row is one bank's numbers for one quarter. Contains the dollar amounts: total assets, RWA, all the capital components, net income, provisions, retained earnings. The `UNIQUE(bank_id, report_quarter)` constraint prevents duplicate entries — you can't accidentally load the same bank-quarter twice.

**`capital_ratios` (120 rows)** — The computed output. One row per bank-quarter, containing the four calculated ratios and their statuses. This table is a **derived table** — its values are computed from `quarterly_financials`, not entered directly.

**`regulatory_thresholds` (18 rows)** — The audit trail. Stores every threshold value with its source citation and effective date. In a real bank, regulators can ask "what thresholds were you using on this date?" This table answers that question.

**`variance_log` (760 rows)** — Every period-over-period change, decomposed into components. This is the analytical heart of the system.

**`validation_checks` (12 rows)** — A log of every quality check that was run, whether it passed, and what it checked. This is a governance artifact — proof that the data was validated.

**Indexes:** The `CREATE INDEX` statements make queries faster. When the dashboard asks "show me all capital ratios for JPMorgan Chase," the index on `(bank_id, report_quarter)` lets PostgreSQL find those rows instantly instead of scanning every row.

---

### 5.3 src/generate_data.py

**What it is:** A synthetic data generator that creates realistic financial data for 10 banks across 12 quarters.

**Why it matters:** The real FDIC data is publicly available but complicated to download and parse. This generator creates data that looks and behaves like real Call Report data, complete with engineered scenarios that test every feature of the system.

**How it works:**

The `BANK_PARAMS` dictionary defines each bank's characteristics:
- `base_assets`: Starting total assets (JPMorgan starts at $3.4 trillion in thousands)
- `rwa_density`: A range (0.62 to 0.68 for JPM) — the fraction of total assets that become RWA
- `cet1_target`: The target CET1 ratio range (0.120 to 0.135 for JPM)
- `asset_growth`: Quarterly growth rate range (0.005 to 0.025 for JPM)

The `generate_bank_data()` function loops through 12 quarters. For each quarter:

1. **Grows total assets** by a random factor within the bank's growth range
2. **Computes RWA** by multiplying total assets by a random density factor
3. **Sets a CET1 ratio target** (random within the bank's range, with overrides for special scenarios)
4. **Backs into the CET1 capital** by multiplying RWA × target ratio
5. **Computes the other capital tiers** as proportions of CET1
6. **Ensures mathematical consistency**: Tier 1 = CET1 + AT1, Total = Tier 1 + Tier 2

**The engineered scenarios:**

- **Zions Bancorporation Q3 2022**: The CET1 target is forced to 0.075 (7.50%), which is within 50bps of the 7.0% effective minimum. This creates the NEAR_BREACH event that tests the alerting logic.
- **M&T Bank Q2 2023**: Asset growth is forced to 8% (simulating an acquisition) and RWA density is pushed to 0.82 (much higher than normal), while the CET1 target is lowered. This creates a ~140bps Tier 1 ratio decline driven by the denominator (RWA).
- **Glacier Bancorp**: The CET1 target is floored at 13%, ensuring it stays well above all thresholds for all 12 quarters.

**The `random.seed(42)` call** ensures that every time you run this script, you get the exact same numbers. This is critical for reproducibility — anyone who clones this project and runs it will see the same results.

---

### 5.4 src/ingest.py

**What it is:** The ETL (Extract, Transform, Load) module that moves data from the CSV file into PostgreSQL.

**Why it matters:** In a real bank, data comes from source systems (core banking, trading, etc.) and needs to be loaded into a central database. This module simulates that ingestion process.

**How it works:**

1. **Reads the CSV** using pandas `read_csv()`, which creates a DataFrame (think: a table in memory)
2. **Maps bank names to IDs** by querying the `banks` table. The CSV has "JPMorgan Chase" as text; the database needs the numeric `bank_id` (1). The `get_bank_id_map()` function creates a lookup dictionary: `{'JPMorgan Chase': 1, 'Bank of America': 2, ...}`
3. **Validates** that every bank name in the CSV exists in the database. If a name doesn't match, it raises an error immediately rather than loading bad data.
4. **Clears existing data** with `DELETE FROM quarterly_financials`. This makes the script **idempotent** — you can run it 10 times and you'll always end up with exactly 120 rows, not 1,200.
5. **Inserts the data** using pandas `to_sql()`, which translates the DataFrame into SQL INSERT statements.
6. **Prints a verification summary** showing each bank, how many quarters were loaded, and the min/max total assets.

---

### 5.5 src/compute_ratios.py

**What it is:** The core computation engine that calculates all four Basel III capital ratios and assigns compliance statuses.

**Why it matters:** This is the primary analytical output — it answers "is each bank adequately capitalized?"

**How it works:**

The `compute_ratios()` function:

1. **Loads all 120 rows** from `quarterly_financials` joined with `banks` (to get the bank name and G-SIB flag)
2. **For each row, computes the four ratios:**
   - CET1 Ratio = cet1_capital / risk_weighted_assets
   - Tier 1 Ratio = tier1_capital / risk_weighted_assets
   - Total Capital Ratio = total_capital / risk_weighted_assets
   - Leverage Ratio = tier1_capital / total_leverage_exposure
3. **For each ratio, calls `classify_status()`**

The `classify_status()` function is where the G-SIB logic lives:

```
For non-leverage ratios:
  well_capitalized threshold += G-SIB surcharge
  effective_minimum += G-SIB surcharge

For JPMorgan Chase CET1:
  well_cap = 6.5% + 4.5% = 11.0%
  eff_min = 7.0% + 4.5% = 11.5%
  near_breach = 11.5% + 0.5% = 12.0%

So JPMorgan needs CET1 > 12.0% to be WELL_CAPITALIZED
   (vs a non-G-SIB only needing > 7.5%)
```

4. **Determines overall_status** as the worst (most severe) status across all 4 ratios. If CET1 is WELL_CAPITALIZED but leverage is NEAR_BREACH, the overall status is NEAR_BREACH.
5. **Inserts 120 rows** into `capital_ratios`
6. **Prints a formatted table** of all results, flagging any NEAR_BREACH or BREACH entries with `<<<`

---

### 5.6 src/variance_engine.py

**What it is:** The most analytically sophisticated module in the project. It detects changes, decomposes them into causes, and writes English explanations.

**Why it matters:** Regulators and risk committees don't just want to know what the ratio IS — they want to know WHY it changed. "CET1 went from 12.38% to 10.93%" is a fact. "CET1 declined 140bps driven primarily by a 17.2% increase in risk-weighted assets due to significant asset growth from acquisitions" is analysis. This module automates the analysis.

**Part 1: Basic Variance Calculation**

For each bank, for each ratio, for each pair of consecutive quarters:
```
absolute_change_bps = (current_ratio - prior_ratio) × 10,000
```
Example: 0.1093 - 0.1238 = -0.0145 × 10,000 = -145 bps

The direction is UP if positive, DOWN if negative, FLAT if effectively zero.

A change is "significant" if the absolute value is >= 10 bps.

**Part 2: Variance Decomposition**

This is the key analytical technique. A ratio is a fraction: Capital / RWA. When a ratio changes, it could be because:
- The **numerator** (capital) changed
- The **denominator** (RWA) changed
- Both changed

The decomposition separates these effects:

```
Let C1 = prior capital, C2 = current capital
Let R1 = prior RWA, R2 = current RWA

Numerator effect = (C2 - C1) / R1
  → "If RWA had stayed the same, how much would the ratio have changed
     just because capital changed?"

Denominator effect = C2 × (1/R2 - 1/R1)
  → "If capital had stayed at its new level, how much would the ratio
     have changed just because RWA changed?"

Interaction effect = total change - numerator - denominator
  → A small residual from both changing simultaneously.
     Allocated to whichever effect is larger.
```

**Real example — M&T Bank Q2 2023 CET1:**
- Prior: CET1 capital / RWA = 11.20%
- Current: CET1 capital / RWA = 9.80%
- Total change: -140 bps
- Numerator effect: +29 bps (capital actually GREW slightly)
- Denominator effect: -169 bps (RWA grew A LOT, crushing the ratio)
- The story: capital went up a little, but RWA went up a lot more, so the ratio declined

**Part 3: Natural-Language Commentary**

The `_generate_commentary()` function uses conditional logic to select a template and fill in the blanks:

If the ratio went DOWN and the denominator effect is larger:
```
"Tier 1 Ratio declined 144bps QoQ from 12.38% to 10.93%, driven primarily
by a 17.2% increase in risk-weighted assets ($172.6B to $202.3B), partially
offset by a 3.6% increase in Tier 1 capital, due to significant asset growth,
potentially from acquisitions or expanded lending."
```

The "reason" logic checks several conditions:
- Did net income increase/decrease? → "strong earnings performance" / "lower net income"
- Did RWA grow > 5%? → "significant asset growth, potentially from acquisitions"
- Did capital shrink while RWA was stable? → "capital distribution activities (dividends, buybacks)"

If the bank is at NEAR_BREACH status, an extra warning is appended.

The `fmt_dollars()` function formats dollar amounts appropriately: values in thousands are converted to "$3.4T", "$172.6B", "$18.6B", etc.

**Part 4: YoY Variances**

In addition to quarter-over-quarter (QoQ), the engine also computes year-over-year (YoY) variances — comparing Q3 2023 to Q3 2022, for example. This gives a longer-term perspective. YoY is only possible starting from Q1 2022 (the first quarter with a year-ago comparison).

**Output: 760 total variance records** (440 QoQ + 320 YoY)

---

### 5.7 src/validation.py

**What it is:** A data quality framework that runs 12 automated checks and logs the results.

**Why it matters:** In banking, every number in a regulatory report must be defensible. If an auditor asks "how do you know this data is correct?", you point to the validation log. Each check verifies a different aspect of data integrity.

**The 12 checks, explained:**

**Cross-foot checks (3)** — "Do the components add up?"
1. **tier1_equals_cet1_plus_at1**: For every row, does Tier 1 Capital = CET1 Capital + Additional Tier 1 Capital? (within $1,000 tolerance for rounding)
2. **total_capital_equals_tier1_plus_tier2**: Does Total Capital = Tier 1 + Tier 2?
3. **ratio_recalculation**: If we recompute each ratio from scratch (divide the capital by the RWA from `quarterly_financials`), do we get the same number stored in `capital_ratios`?

"Cross-footing" is an accounting term meaning "checking that rows and columns add up." In Excel, this is like verifying that the sum of individual items equals the total.

**Bounds checks (4)** — "Are values within reasonable ranges?"
4. **ratios_between_0_and_1**: No ratio should be negative or greater than 100%.
5. **positive_assets**: No bank should have zero or negative total assets.
6. **positive_rwa**: Same for RWA.
7. **rwa_less_than_assets**: RWA should not wildly exceed total assets. The check uses 1.5× as a generous upper bound (most banks have RWA between 60-80% of total assets).

**Completeness checks (3)** — "Is anything missing?"
8. **no_missing_quarters**: Every bank should have exactly 12 quarters of data.
9. **no_null_ratios**: No null (empty) values in any ratio column.
10. **no_null_financials**: No null values in any financial column.

**Consistency checks (2)** — "Does the logic match the data?"
11. **status_matches_threshold**: For every ratio, re-run the classification logic and verify the stored status matches. This catches bugs where the status assignment code might have changed after the data was computed.
12. **variance_direction_matches**: If `absolute_change_bps` is positive, the `direction` should be "UP." If negative, "DOWN." This catches sign errors.

Each check is logged to the `validation_checks` table with: the check name, type, whether it passed, and a details string describing what was checked and the result.

---

### 5.8 src/excel_report.py

**What it is:** An automated report generator that produces a professional, audit-ready Excel workbook.

**Why it matters:** Banks submit reports in Excel format. Regulators expect specific formatting, clear layouts, and consistent presentation. This module produces a report that looks like it was hand-crafted by an analyst, but it's generated automatically in seconds.

**The 13 sheets:**

**Sheet 1: "Cover"**
- Title in 20-point bold font, centered across merged cells
- Reporting period, generation date, preparer name
- "CONFIDENTIAL — For Internal Use Only" in red italic
- Table of contents listing all other sheets

**Sheet 2: "Portfolio Summary"**
- **Table 1**: All 10 banks' latest quarter ratios, sorted by size category. Each status cell has conditional formatting — green for WELL_CAPITALIZED, yellow for ADEQUATE, orange for NEAR_BREACH, red for BREACH.
- **Aggregate Statistics**: Portfolio-average CET1, count of banks in each status
- **Table 3**: All significant QoQ variances for the latest quarter, sorted by magnitude, with commentary

**Sheets 3-12: Individual Bank Sheets (named by ticker: JPM, BAC, etc.)**
Each sheet has:
- Bank name and metadata header
- 12-quarter trend table (all 4 ratios + status per quarter, latest quarter in bold)
- Embedded line chart showing all 4 ratios over time (28 columns wide, 15 rows tall)
- QoQ significant variance history with driver identification and commentary
- YoY comparison for the latest quarter

**Sheet 13: "Thresholds Reference"**
- All Basel III thresholds in a clean table
- Footnotes explaining the conservation buffer, G-SIB surcharges, and what happens at breach
- Source citation: "Basel III Framework, Basel Committee on Banking Supervision"

**Formatting details (applied programmatically):**
- Header rows: dark blue (#1F4E79) background, white bold text, center-aligned
- Alternating row shading: light gray (#F2F2F2) on even rows
- Thin borders on all data cells
- Percentages formatted as "0.00%"
- Basis points formatted with explicit sign (+34, -18)
- Frozen panes (headers stay visible when scrolling)
- Landscape orientation with page number footers

Every style is defined as a constant at the top of the file (`HEADER_FILL`, `STATUS_FILLS`, `THIN_BORDER`, etc.) and applied uniformly across all sheets. Helper functions `_apply_header_row()`, `_apply_data_borders()`, and `_auto_width()` handle the repetitive formatting work.

---

### 5.9 src/dashboard.py

**What it is:** An interactive web application that lets you explore the data visually, built with Plotly Dash.

**Why it matters:** Excel reports are static — once generated, they don't change. A dashboard is dynamic — you can click, filter, hover, and drill down. In a real bank, the risk team would have this open on a monitor, updating quarterly.

**Page 1: Portfolio Compliance Overview**

**Summary Cards (Row 1):**
Five colored cards at the top showing:
- Banks Monitored: 10 (always)
- Well Capitalized: count (green background)
- Adequate: count (yellow)
- Near Breach: count (orange)
- In Breach: count (red)

These give an instant at-a-glance status of the entire portfolio.

**Capital Ratio Matrix (Row 2):**
A sortable DataTable showing every bank's latest ratios. Status cells are color-coded using conditional styling rules. You can click any column header to sort — e.g., click "CET1 %" to see which bank has the lowest CET1.

**Grouped Bar Chart (Row 3):**
A bar chart with 10 groups (one per bank), 4 bars per group (one per ratio). Horizontal dashed lines show the effective minimums. This lets you visually compare all banks side-by-side and see how far above (or close to) the thresholds they are.

**Historical Trend Chart (Row 4):**
A multi-line chart showing one ratio over time for all 10 banks. A dropdown lets you switch between CET1, Tier 1, Total Capital, and Leverage. The red dashed threshold line makes it immediately obvious when Zions' CET1 drops toward the minimum in Q3 2022.

This chart uses a **Dash callback** — a function decorated with `@callback` that automatically re-runs when the dropdown value changes. When you select "Tier 1 Ratio," Dash re-renders the chart with Tier 1 data.

**Page 2: Bank Deep Dive**

**Bank Selector:**
A dropdown containing all 10 bank names. Selecting a bank triggers a single callback that updates ALL six components below simultaneously.

**Bank Info Card:**
Shows the selected bank's name, ticker, size category, and a colored status badge.

**KRI Cards (Key Risk Indicator):**
Four cards — one per ratio — each showing:
- The current ratio value (e.g., "9.50%")
- The QoQ change with an arrow ("▼ 40 bps QoQ" in red, or "▲ 25 bps QoQ" in green)
- A status badge

**12-Quarter Trend Chart:**
All 4 ratios plotted over time for the selected bank. Threshold reference lines are drawn as dotted lines, including G-SIB surcharges if applicable. This means JPMorgan's chart shows higher threshold lines than Zions'.

**Waterfall Chart:**
This is the visual representation of variance decomposition. It shows:
1. The prior quarter CET1 ratio (a blue bar)
2. The capital effect (green if positive, red if negative)
3. The RWA effect (green if positive, red if negative)
4. The current quarter CET1 ratio (a blue bar)

The bars "waterfall" — each one starts where the previous one ended. This makes it immediately obvious which driver caused the change.

**Commentary Panel:**
Displays the auto-generated natural-language commentary for the selected bank's latest quarter, styled as alert boxes (blue for increases, amber for decreases).

**Variance History Table:**
A filterable, sortable DataTable with all significant QoQ variances for the selected bank. Commentary text is truncated to 150 characters for readability.

---

### 5.10 tests/

**What they are:** Automated tests that verify the system is working correctly.

**Why they matter:** Tests are safety nets. If someone changes the ratio computation logic and accidentally introduces a bug, the tests catch it immediately. In a portfolio project, tests demonstrate engineering discipline — you don't just write code, you prove it works.

**test_ratios.py (8 tests):**
- `test_row_count`: Exactly 120 rows in `capital_ratios` (10 × 12)
- `test_cet1_ratio_bounds`: All CET1 ratios between 0 and 25%
- `test_leverage_ratio_bounds`: All leverage ratios between 0 and 20%
- `test_gsib_higher_effective_minimums`: All G-SIBs are WELL_CAPITALIZED (confirms surcharges didn't break anything)
- `test_zions_has_near_breach`: Zions has at least one NEAR_BREACH quarter
- `test_glacier_always_well_capitalized`: Glacier is WELL_CAPITALIZED for all 12 quarters
- `test_tier1_gte_cet1`: Tier 1 ratio >= CET1 ratio (because Tier 1 includes CET1 + AT1)
- `test_total_capital_gte_tier1`: Total Capital ratio >= Tier 1 ratio (because Total = Tier 1 + Tier 2)

**test_variance.py (6 tests):**
- `test_variance_log_not_empty`: Records exist
- `test_qoq_variances_all_ratios`: All 4 ratio types have QoQ records
- `test_commentary_nonempty_for_significant`: Every significant variance has commentary text
- `test_decomposition_sums_to_total`: Numerator effect + Denominator effect = Total change (within 5bps)
- `test_direction_matches_sign`: "UP" means positive bps, "DOWN" means negative
- `test_mtb_significant_variance_q2_2023`: M&T Bank Q2 2023 has the expected decline

**test_validation.py (3 tests):**
- `test_validation_check_count`: Exactly 12 checks ran
- `test_all_checks_passed`: All 12 passed
- `test_crossfoot_checks_passed`: The 3 cross-foot checks specifically passed

---

### 5.11 sql/02_ratio_queries.sql

**What it is:** SQL queries that compute the same ratios as the Python code.

**Why it matters:** This project is a portfolio piece. Including SQL versions demonstrates that you can write the same analytics in both Python AND SQL — a critical skill for data analyst roles where teams use both.

**Query 1:** Computes all 4 ratios with a simple SELECT and division.

**Query 2:** Uses a **CTE (Common Table Expression)** — a SQL feature that lets you build complex queries in stages. It first computes the ratios (`WITH ratios AS ...`), then classifies statuses using CASE WHEN logic (`WITH classified AS ...`), then formats the output. The overall status uses a nested CASE to pick the worst status.

**Query 3:** A portfolio snapshot for the latest quarter, using a subquery to find the max quarter and sorting by size category.

**Query 4:** An alert query filtering for NEAR_BREACH and BREACH records.

### 5.12 sql/03_variance_queries.sql

**What it is:** SQL queries that compute variance analysis.

**Query 1:** Uses the `LAG()` window function — a powerful SQL feature that lets you access the previous row's value within a group. `LAG(cr.cet1_ratio) OVER (PARTITION BY cr.bank_id ORDER BY cr.report_quarter)` means "for each bank, look at the previous quarter's CET1 ratio." The difference × 10,000 gives basis points.

**Query 2:** The CET1 decomposition in SQL, joining each quarter with its prior quarter using a CASE-based quarter mapping.

**Queries 3-4:** Filter for significant variances and YoY comparisons.

---

## 6. The Data Flow: Following One Number

Let's trace M&T Bank's Tier 1 ratio through the entire system to see every transformation.

**Step 1 — generate_data.py creates a row:**
```
bank_name: M&T Bank
report_quarter: 2023-Q2
total_assets: 246,752,473 (thousands)
risk_weighted_assets: 202,337,028
cet1_capital: 19,820,xxx
tier1_capital: 22,113,xxx
```

**Step 2 — ingest.py loads it into PostgreSQL:**
The row lands in `quarterly_financials` with `bank_id = 8` (M&T Bank's ID from the `banks` table).

**Step 3 — compute_ratios.py calculates:**
```
tier1_ratio = 22,113,xxx / 202,337,028 = 0.109305 (10.93%)
```
It calls `classify_status(0.109305, 'tier1_ratio', 'M&T Bank')`:
- M&T Bank is not a G-SIB, so no surcharge
- well_capitalized = 8.0%, effective_minimum = 8.5%
- near_breach_threshold = 8.5% + 0.5% = 9.0%
- 10.93% >= 9.0% → ADEQUATE? No, 10.93% >= 8.0% well_capitalized → WELL_CAPITALIZED

The row is inserted into `capital_ratios`.

**Step 4 — variance_engine.py compares to Q1 2023:**
```
Prior (Q1 2023): tier1_ratio = 0.123800 (12.38%)
Current (Q2 2023): tier1_ratio = 0.109305 (10.93%)
absolute_change_bps = (0.109305 - 0.123800) × 10000 = -144 bps
direction = DOWN
is_significant = TRUE (144 > 10)
```

Decomposition:
```
C1 = 21,374,xxx (Q1 Tier 1 capital)
C2 = 22,113,xxx (Q2 Tier 1 capital)
R1 = 172,638,879 (Q1 RWA)
R2 = 202,337,028 (Q2 RWA)

Numerator effect = (C2 - C1) / R1 = +44 bps
Denominator effect = C2 × (1/R2 - 1/R1) = -188 bps
```

Commentary generated:
"Tier 1 Ratio declined 144bps QoQ from 12.38% to 10.93%, driven primarily by a 17.2% increase in risk-weighted assets ($172.6B to $202.3B), partially offset by a 3.6% increase in Tier 1 capital, due to significant asset growth, potentially from acquisitions or expanded lending."

**Step 5 — validation.py confirms:**
- Cross-foot: Tier 1 = CET1 + AT1 ✓
- Ratio recalculation: 22,113,xxx / 202,337,028 = stored value ✓
- Direction matches: -144 bps = DOWN ✓

**Step 6 — excel_report.py writes to the MTB sheet:**
The 12-quarter trend table shows Q2 2023 with Tier 1 = 10.93%. The line chart plots the dip. The variance table shows "-144 bps, Driver: RWA/Exposure (-188bps)".

**Step 7 — dashboard.py displays it:**
Selecting M&T Bank shows the KRI card: "10.93% ▼ 144 bps QoQ". The waterfall chart shows the prior bar at 12.38%, a small green bar (+44bps capital), a large red bar (-188bps RWA), and the result at 10.93%. The commentary panel displays the full English explanation.

---

## 7. Key Scenarios and What They Prove

### Scenario 1: Zions Bancorporation Near-Breach (Q3 2022)

**What happens:** CET1 drops to 7.50% (within 50bps of the 7.0% effective minimum). Leverage drops to 4.46% (within 46bps of the 4.0% minimum).

**What it tests:**
- The `classify_status()` function correctly identifies NEAR_BREACH
- The `overall_status` picks the worst status across all ratios
- The variance commentary appends the monitoring warning
- The dashboard's summary cards show 1 in the "Near Breach" count
- The Excel report's conditional formatting turns the status cell orange
- The test `test_zions_has_near_breach` passes

**Why it matters for the portfolio:** Demonstrates you can build systems that detect and alert on regulatory risk events.

### Scenario 2: M&T Bank RWA Surge (Q2 2023)

**What happens:** Tier 1 ratio drops 144bps in a single quarter because RWA grew 17.2% (from $172.6B to $202.3B) while capital only grew 3.6%.

**What it tests:**
- The variance decomposition correctly isolates denominator vs numerator effects
- The commentary generator correctly identifies RWA growth as the primary driver
- The waterfall chart visually shows the large red denominator bar dwarfing the small green numerator bar
- The test `test_mtb_significant_variance_q2_2023` passes

**Why it matters for the portfolio:** Demonstrates you understand that a ratio declining doesn't necessarily mean capital is shrinking — it can mean the denominator is growing faster. This is a nuance that separates junior analysts from experienced ones.

### Scenario 3: Glacier Bancorp Stability

**What happens:** CET1 stays above 13% for all 12 quarters. Always WELL_CAPITALIZED.

**What it tests:**
- The system correctly handles the "no issues" case
- The test `test_glacier_always_well_capitalized` passes
- Variance records are generated even for well-capitalized banks (they still move quarter to quarter)

**Why it matters for the portfolio:** Not every bank has problems. A good monitoring system tracks everyone, not just the ones in trouble.

### Scenario 4: G-SIB Surcharge Application

**What happens:** JPMorgan Chase has a CET1 of 12.94%. For a non-G-SIB, this would be massively above the 7.0% effective minimum. But JPMorgan's effective minimum is 11.5% (7.0% + 4.5% surcharge), so the buffer is only ~144bps.

**What it tests:**
- The `classify_status()` function correctly adds surcharges to risk-based ratio thresholds
- Surcharges are NOT applied to the leverage ratio
- The dashboard shows higher threshold lines on G-SIB bank trend charts

---

## 8. How This Maps to Resume Bullet Points

### Bullet 1:
> "Automated quarterly Basel III capital adequacy reporting for 10 FDIC-insured banks across 12 quarters, computing CET1, Tier 1, Total Capital, and Leverage ratios from raw Call Report data and flagging threshold breaches within 50bps of regulatory minimums."

**Evidence in the project:**
- `banks` table has 10 entries → "10 FDIC-insured banks"
- `quarterly_financials` has 120 rows (Q1 2021-Q4 2023) → "12 quarters"
- `compute_ratios.py` computes all 4 ratios → "CET1, Tier 1, Total Capital, and Leverage"
- `NEAR_BREACH_BPS = 50` in config → "within 50bps"
- Zions Q3 2022 NEAR_BREACH → "flagging threshold breaches"
- Pipeline runs with one command → "Automated"

### Bullet 2:
> "Constructed a variance decomposition engine in Python isolating numerator (capital) and denominator (RWA) effects on quarter-over-quarter ratio movements, generating natural-language commentary templates for audit-ready reporting."

**Evidence in the project:**
- `variance_engine.py` `_decompose()` function → "variance decomposition engine"
- `numerator_effect_bps` and `denominator_effect_bps` columns → "isolating numerator and denominator effects"
- `_generate_commentary()` function → "natural-language commentary templates"
- Commentary stored in `variance_log` and displayed in Excel/dashboard → "audit-ready reporting"

### Bullet 3:
> "Delivered an auto-generated Excel compliance workbook featuring conditional formatting, 8-quarter trend tables, and print-ready layouts for each institution."

**Evidence in the project:**
- `excel_report.py` `generate_report()` → "auto-generated Excel"
- `STATUS_FILLS` dict with green/yellow/orange/red → "conditional formatting"
- 12-quarter trend tables (spec mentions 8, all 12 are present) → "trend tables"
- `_set_print_settings()` with landscape orientation and page footers → "print-ready layouts"
- 10 individual bank sheets → "for each institution"

### Bullet 4:
> "Architected a Plotly Dash compliance monitoring dashboard with waterfall variance charts, portfolio-wide KRI matrices, and threshold reference overlays, supporting real-time capital adequacy surveillance across the 10-bank portfolio."

**Evidence in the project:**
- `dashboard.py` using Dash + Plotly → "Plotly Dash dashboard"
- `go.Waterfall()` chart → "waterfall variance charts"
- DataTable with conditional styling → "portfolio-wide KRI matrices"
- `add_hline()` threshold lines on charts → "threshold reference overlays"
- Bank Deep Dive page with live callbacks → "real-time surveillance"

---

## 9. Glossary of Every Technical Term Used

| Term | Definition |
|---|---|
| **AT1** | Additional Tier 1 capital. Hybrid instruments (like preferred stock) that can absorb losses but are not pure common equity. |
| **Basel III** | International regulatory framework for bank capital requirements, developed after the 2008 financial crisis by the Basel Committee on Banking Supervision. |
| **Basis Point (bps)** | One hundredth of one percent (0.01%). 100 bps = 1%. Used because bank ratio changes are typically small. |
| **Call Report** | Quarterly financial report that every FDIC-insured bank must file. Contains detailed balance sheet and income data. |
| **Callback** | In Dash, a Python function that runs automatically when a user interacts with a component (dropdown, button, etc.) and updates other components. |
| **Capital** | Money belonging to the bank's shareholders that can absorb losses. Includes common equity, retained earnings, and certain hybrid instruments. |
| **Capital Adequacy** | Whether a bank has sufficient capital relative to its risks. Measured by the four Basel III ratios. |
| **Capital Conservation Buffer** | An additional 2.5% of CET1 capital above the minimum that banks must maintain. Falling into the buffer triggers restrictions on dividends and buybacks. |
| **CET1** | Common Equity Tier 1. The highest-quality form of bank capital — common shares and retained earnings. |
| **Commentary** | Auto-generated English-language text explaining why a ratio changed, including the primary driver and magnitude. |
| **Conditional Formatting** | In Excel, rules that change cell appearance (color, font) based on the cell's value. Used here to color-code compliance statuses. |
| **Cross-foot** | An accounting validation technique where you verify that components add up to their total (e.g., Tier 1 = CET1 + AT1). |
| **CTE (Common Table Expression)** | A SQL feature that lets you define temporary named result sets within a query, making complex queries more readable. |
| **DataFrame** | A pandas object representing a table (rows and columns) in Python's memory. Similar to an Excel sheet. |
| **Dash** | A Python web framework for building interactive analytical dashboards, built on top of Plotly and Flask. |
| **Decomposition** | Breaking a total change into its component causes. Here: ratio change = capital effect + RWA effect. |
| **Denominator Effect** | The portion of a ratio change attributable to a change in the denominator (RWA or leverage exposure). |
| **Dimension Table** | A database table that describes entities (banks, products, dates) rather than recording events or transactions. |
| **ETL** | Extract, Transform, Load — the process of getting data from a source, cleaning/transforming it, and loading it into a destination. |
| **FDIC** | Federal Deposit Insurance Corporation. The US agency that insures bank deposits and regulates banks. |
| **FFIEC** | Federal Financial Institutions Examination Council. Coordinates bank examination standards across agencies. |
| **Frozen Panes** | An Excel feature that locks certain rows/columns so they stay visible when you scroll. |
| **G-SIB** | Global Systemically Important Bank. One of the ~30 largest, most interconnected banks worldwide. Subject to additional capital surcharges. |
| **Idempotent** | An operation that produces the same result whether you run it once or ten times. The ingest script deletes before inserting, so re-running it doesn't create duplicates. |
| **Index (database)** | A data structure that speeds up queries on specific columns, similar to an index at the back of a book. |
| **KRI** | Key Risk Indicator. A metric that signals potential risk exposure. The four capital ratios are KRIs. |
| **LAG()** | A SQL window function that accesses a previous row's value within a partition, used here to get the prior quarter's ratio. |
| **Leverage Ratio** | Tier 1 Capital / Total Leverage Exposure. A non-risk-weighted measure that acts as a backstop to risk-based ratios. |
| **Near Breach** | A custom status in this system for ratios within 50bps of the effective minimum. An early warning. |
| **Numerator Effect** | The portion of a ratio change attributable to a change in the numerator (capital). |
| **openpyxl** | A Python library for reading and writing Excel (.xlsx) files, including formatting, charts, and formulas. |
| **Plotly** | A Python graphing library that creates interactive, browser-based charts with hover, zoom, and pan. |
| **Prompt Corrective Action (PCA)** | The FDIC's framework for taking increasingly severe actions as a bank's capital falls below defined thresholds. |
| **pytest** | A Python testing framework. You write functions starting with `test_` and pytest runs them all, reporting pass/fail. |
| **QoQ** | Quarter-over-quarter. Comparing this quarter to the immediately previous quarter. |
| **Risk-Weighted Assets (RWA)** | A measure of a bank's total risk exposure. Each asset is multiplied by a risk weight reflecting its likelihood of loss. |
| **Seed (random)** | Setting `random.seed(42)` ensures the random number generator produces the same sequence every time, making results reproducible. |
| **SQLAlchemy** | A Python library that provides tools for working with databases, including an ORM (Object-Relational Mapper) and raw SQL execution. |
| **Surcharge** | An additional capital requirement above the standard minimums, applied to G-SIBs. |
| **Tier 1 Capital** | CET1 + Additional Tier 1. The bank's core loss-absorbing capital. |
| **Tier 2 Capital** | Supplementary capital including subordinated debt and loan loss reserves. Lower quality than Tier 1. |
| **Total Capital** | Tier 1 + Tier 2. The broadest measure of regulatory capital. |
| **Total Leverage Exposure** | Total assets plus certain off-balance-sheet items. The denominator of the leverage ratio. |
| **Waterfall Chart** | A chart type showing how a starting value is affected by intermediate positive and negative values to arrive at an ending value. |
| **Window Function** | A SQL function that performs calculations across rows related to the current row (e.g., LAG, RANK, SUM OVER). |
| **YoY** | Year-over-year. Comparing this quarter to the same quarter one year ago. |
