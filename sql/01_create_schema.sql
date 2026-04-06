-- ==========================================================================
-- Regulatory Capital Reporting System — Database Schema
-- Basel III Capital Adequacy Pipeline
-- ==========================================================================

-- Drop existing tables (cascade) for idempotent re-runs
DROP TABLE IF EXISTS validation_checks CASCADE;
DROP TABLE IF EXISTS variance_log       CASCADE;
DROP TABLE IF EXISTS capital_ratios     CASCADE;
DROP TABLE IF EXISTS quarterly_financials CASCADE;
DROP TABLE IF EXISTS regulatory_thresholds CASCADE;
DROP TABLE IF EXISTS banks              CASCADE;

-- -------------------------------------------------------
-- 1. banks — reference / dimension table
-- -------------------------------------------------------
CREATE TABLE banks (
    bank_id        SERIAL PRIMARY KEY,
    bank_name      VARCHAR(100) UNIQUE NOT NULL,
    size_category  VARCHAR(30)  NOT NULL,
    ticker         VARCHAR(10),
    is_gsib        BOOLEAN      NOT NULL DEFAULT FALSE,
    gsib_surcharge NUMERIC(6,4),
    created_at     TIMESTAMP    DEFAULT NOW()
);

-- -------------------------------------------------------
-- 2. quarterly_financials — raw reported figures
-- -------------------------------------------------------
CREATE TABLE quarterly_financials (
    financial_id            SERIAL PRIMARY KEY,
    bank_id                 INTEGER        NOT NULL REFERENCES banks(bank_id),
    report_quarter          VARCHAR(7)     NOT NULL,   -- e.g. '2023-Q4'
    report_date             DATE,                       -- last day of quarter
    total_assets            NUMERIC(18,2),
    risk_weighted_assets    NUMERIC(18,2),
    cet1_capital            NUMERIC(18,2),
    additional_tier1_capital NUMERIC(18,2),
    tier1_capital           NUMERIC(18,2),
    tier2_capital           NUMERIC(18,2),
    total_capital           NUMERIC(18,2),
    total_leverage_exposure NUMERIC(18,2),
    net_income              NUMERIC(18,2),
    loan_loss_provisions    NUMERIC(18,2),
    retained_earnings       NUMERIC(18,2),
    loaded_at               TIMESTAMP DEFAULT NOW(),
    UNIQUE(bank_id, report_quarter)
);

CREATE INDEX idx_qf_bank_quarter ON quarterly_financials(bank_id, report_quarter);

-- -------------------------------------------------------
-- 3. capital_ratios — computed ratios and statuses
-- -------------------------------------------------------
CREATE TABLE capital_ratios (
    ratio_id             SERIAL PRIMARY KEY,
    bank_id              INTEGER     NOT NULL REFERENCES banks(bank_id),
    report_quarter       VARCHAR(7)  NOT NULL,
    cet1_ratio           NUMERIC(10,6),
    tier1_ratio          NUMERIC(10,6),
    total_capital_ratio  NUMERIC(10,6),
    leverage_ratio       NUMERIC(10,6),
    cet1_status          VARCHAR(20),
    tier1_status         VARCHAR(20),
    total_capital_status VARCHAR(20),
    leverage_status      VARCHAR(20),
    overall_status       VARCHAR(20),
    computed_at          TIMESTAMP DEFAULT NOW(),
    UNIQUE(bank_id, report_quarter)
);

CREATE INDEX idx_cr_bank_quarter ON capital_ratios(bank_id, report_quarter);
CREATE INDEX idx_cr_status       ON capital_ratios(overall_status);

-- -------------------------------------------------------
-- 4. regulatory_thresholds — audit trail of thresholds
-- -------------------------------------------------------
CREATE TABLE regulatory_thresholds (
    threshold_id    SERIAL PRIMARY KEY,
    ratio_name      VARCHAR(50)  NOT NULL,
    threshold_type  VARCHAR(30)  NOT NULL,
    threshold_value NUMERIC(10,6) NOT NULL,
    applies_to      VARCHAR(30)  NOT NULL DEFAULT 'ALL',
    effective_date  DATE         NOT NULL DEFAULT '2019-01-01',
    source          VARCHAR(200)
);

-- -------------------------------------------------------
-- 5. variance_log — computed period-over-period variances
-- -------------------------------------------------------
CREATE TABLE variance_log (
    variance_id          SERIAL PRIMARY KEY,
    bank_id              INTEGER     NOT NULL REFERENCES banks(bank_id),
    ratio_name           VARCHAR(50) NOT NULL,
    period_current       VARCHAR(7)  NOT NULL,
    period_prior         VARCHAR(7)  NOT NULL,
    comparison_type      VARCHAR(5)  NOT NULL,   -- 'QoQ' or 'YoY'
    value_current        NUMERIC(10,6),
    value_prior          NUMERIC(10,6),
    absolute_change_bps  NUMERIC(10,2),
    pct_change           NUMERIC(10,4),
    direction            VARCHAR(10),
    is_significant       BOOLEAN,
    numerator_effect_bps NUMERIC(10,2),
    denominator_effect_bps NUMERIC(10,2),
    commentary           TEXT,
    computed_at          TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_vl_bank_ratio_period ON variance_log(bank_id, ratio_name, period_current);

-- -------------------------------------------------------
-- 6. validation_checks — data quality / governance log
-- -------------------------------------------------------
CREATE TABLE validation_checks (
    check_id       SERIAL PRIMARY KEY,
    check_name     VARCHAR(100) NOT NULL,
    check_type     VARCHAR(30)  NOT NULL,
    bank_id        INTEGER,
    report_quarter VARCHAR(7),
    passed         BOOLEAN      NOT NULL,
    details        TEXT,
    checked_at     TIMESTAMP DEFAULT NOW()
);

-- ==========================================================================
-- Seed: regulatory_thresholds (audit trail)
-- ==========================================================================
INSERT INTO regulatory_thresholds (ratio_name, threshold_type, threshold_value, applies_to, effective_date, source) VALUES
-- CET1
('cet1_ratio', 'minimum',              0.045000, 'ALL', '2019-01-01', 'Basel III Framework, BCBS 2010'),
('cet1_ratio', 'conservation_buffer',  0.025000, 'ALL', '2019-01-01', 'Basel III Framework, BCBS 2010'),
('cet1_ratio', 'effective_minimum',    0.070000, 'ALL', '2019-01-01', 'Basel III Framework, BCBS 2010'),
('cet1_ratio', 'well_capitalized',     0.065000, 'ALL', '2019-01-01', 'FDIC Prompt Corrective Action'),
-- Tier 1
('tier1_ratio', 'minimum',             0.060000, 'ALL', '2019-01-01', 'Basel III Framework, BCBS 2010'),
('tier1_ratio', 'conservation_buffer', 0.025000, 'ALL', '2019-01-01', 'Basel III Framework, BCBS 2010'),
('tier1_ratio', 'effective_minimum',   0.085000, 'ALL', '2019-01-01', 'Basel III Framework, BCBS 2010'),
('tier1_ratio', 'well_capitalized',    0.080000, 'ALL', '2019-01-01', 'FDIC Prompt Corrective Action'),
-- Total Capital
('total_capital_ratio', 'minimum',             0.080000, 'ALL', '2019-01-01', 'Basel III Framework, BCBS 2010'),
('total_capital_ratio', 'conservation_buffer', 0.025000, 'ALL', '2019-01-01', 'Basel III Framework, BCBS 2010'),
('total_capital_ratio', 'effective_minimum',   0.105000, 'ALL', '2019-01-01', 'Basel III Framework, BCBS 2010'),
('total_capital_ratio', 'well_capitalized',    0.100000, 'ALL', '2019-01-01', 'FDIC Prompt Corrective Action'),
-- Leverage
('leverage_ratio', 'minimum',          0.040000, 'ALL', '2019-01-01', 'Basel III Framework, BCBS 2010'),
('leverage_ratio', 'well_capitalized', 0.050000, 'ALL', '2019-01-01', 'FDIC Prompt Corrective Action'),
-- G-SIB Surcharges
('cet1_ratio', 'gsib_surcharge', 0.045000, 'JPMorgan Chase',  '2019-01-01', 'FSB G-SIB Assessment Methodology'),
('cet1_ratio', 'gsib_surcharge', 0.030000, 'Bank of America', '2019-01-01', 'FSB G-SIB Assessment Methodology'),
('cet1_ratio', 'gsib_surcharge', 0.020000, 'Wells Fargo',     '2019-01-01', 'FSB G-SIB Assessment Methodology'),
('cet1_ratio', 'gsib_surcharge', 0.030000, 'Citigroup',       '2019-01-01', 'FSB G-SIB Assessment Methodology');

-- ==========================================================================
-- Seed: banks
-- ==========================================================================
INSERT INTO banks (bank_name, size_category, ticker, is_gsib, gsib_surcharge) VALUES
('JPMorgan Chase',      'G-SIB',          'JPM',  TRUE,  0.0450),
('Bank of America',     'G-SIB',          'BAC',  TRUE,  0.0300),
('Wells Fargo',         'G-SIB',          'WFC',  TRUE,  0.0200),
('Citigroup',           'G-SIB',          'C',    TRUE,  0.0300),
('U.S. Bancorp',        'Large Regional', 'USB',  FALSE, NULL),
('PNC Financial',       'Large Regional', 'PNC',  FALSE, NULL),
('Truist Financial',    'Large Regional', 'TFC',  FALSE, NULL),
('M&T Bank',            'Regional',       'MTB',  FALSE, NULL),
('Zions Bancorporation','Regional',       'ZION', FALSE, NULL),
('Glacier Bancorp',     'Community',      'GBCI', FALSE, NULL);

SELECT 'Schema created and seeded successfully.' AS status;
