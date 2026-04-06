-- ==========================================================================
-- Capital Ratio Computation Queries
-- Basel III Capital Adequacy Ratios
--
-- These SQL equivalents mirror the Python computation in compute_ratios.py,
-- demonstrating the same logic in pure SQL for audit and portfolio review.
-- ==========================================================================

-- -------------------------------------------------------
-- 1. Compute all four Basel III capital ratios
-- -------------------------------------------------------
-- CET1 Ratio        = Common Equity Tier 1 Capital / Risk-Weighted Assets
-- Tier 1 Ratio      = Tier 1 Capital / Risk-Weighted Assets
-- Total Capital Ratio = Total Capital / Risk-Weighted Assets
-- Leverage Ratio     = Tier 1 Capital / Total Leverage Exposure

SELECT
    b.bank_name,
    b.size_category,
    qf.report_quarter,
    -- Capital adequacy ratios (expressed as decimals; multiply by 100 for %)
    ROUND(qf.cet1_capital       / qf.risk_weighted_assets,    6) AS cet1_ratio,
    ROUND(qf.tier1_capital      / qf.risk_weighted_assets,    6) AS tier1_ratio,
    ROUND(qf.total_capital      / qf.risk_weighted_assets,    6) AS total_capital_ratio,
    ROUND(qf.tier1_capital      / qf.total_leverage_exposure, 6) AS leverage_ratio
FROM quarterly_financials qf
JOIN banks b ON b.bank_id = qf.bank_id
ORDER BY b.bank_name, qf.report_quarter;


-- -------------------------------------------------------
-- 2. Classify each ratio against regulatory thresholds
-- -------------------------------------------------------
-- Status hierarchy:
--   WELL_CAPITALIZED  — ratio >= well-capitalized threshold (+ G-SIB surcharge)
--   ADEQUATE          — ratio >= effective minimum + 50 bps buffer
--   NEAR_BREACH       — ratio >= absolute minimum but within 50 bps of effective minimum
--   BREACH            — ratio < absolute minimum
--
-- G-SIB surcharges are added to the well_capitalized and effective_minimum
-- thresholds for risk-based ratios (CET1, Tier 1, Total Capital) only.

WITH ratios AS (
    SELECT
        b.bank_id,
        b.bank_name,
        b.is_gsib,
        COALESCE(b.gsib_surcharge, 0) AS surcharge,
        qf.report_quarter,
        qf.cet1_capital       / qf.risk_weighted_assets    AS cet1_ratio,
        qf.tier1_capital      / qf.risk_weighted_assets    AS tier1_ratio,
        qf.total_capital      / qf.risk_weighted_assets    AS total_capital_ratio,
        qf.tier1_capital      / qf.total_leverage_exposure AS leverage_ratio
    FROM quarterly_financials qf
    JOIN banks b ON b.bank_id = qf.bank_id
),
classified AS (
    SELECT
        r.*,
        -- CET1 status (well_cap = 6.5% + surcharge, eff_min = 7.0% + surcharge)
        CASE
            WHEN r.cet1_ratio >= 0.065 + r.surcharge       THEN 'WELL_CAPITALIZED'
            WHEN r.cet1_ratio >= 0.070 + r.surcharge + 0.005 THEN 'ADEQUATE'
            WHEN r.cet1_ratio >= 0.045                      THEN 'NEAR_BREACH'
            ELSE 'BREACH'
        END AS cet1_status,
        -- Tier 1 status (well_cap = 8.0% + surcharge, eff_min = 8.5% + surcharge)
        CASE
            WHEN r.tier1_ratio >= 0.080 + r.surcharge       THEN 'WELL_CAPITALIZED'
            WHEN r.tier1_ratio >= 0.085 + r.surcharge + 0.005 THEN 'ADEQUATE'
            WHEN r.tier1_ratio >= 0.060                      THEN 'NEAR_BREACH'
            ELSE 'BREACH'
        END AS tier1_status,
        -- Total Capital status (well_cap = 10.0% + surcharge, eff_min = 10.5% + surcharge)
        CASE
            WHEN r.total_capital_ratio >= 0.100 + r.surcharge       THEN 'WELL_CAPITALIZED'
            WHEN r.total_capital_ratio >= 0.105 + r.surcharge + 0.005 THEN 'ADEQUATE'
            WHEN r.total_capital_ratio >= 0.080                      THEN 'NEAR_BREACH'
            ELSE 'BREACH'
        END AS total_capital_status,
        -- Leverage status (no G-SIB surcharge; well_cap = 5.0%, min = 4.0%)
        CASE
            WHEN r.leverage_ratio >= 0.050  THEN 'WELL_CAPITALIZED'
            WHEN r.leverage_ratio >= 0.045  THEN 'ADEQUATE'
            WHEN r.leverage_ratio >= 0.040  THEN 'NEAR_BREACH'
            ELSE 'BREACH'
        END AS leverage_status
    FROM ratios r
)
SELECT
    c.bank_name,
    c.report_quarter,
    ROUND(c.cet1_ratio * 100, 2)          AS "CET1 %",
    c.cet1_status,
    ROUND(c.tier1_ratio * 100, 2)         AS "Tier1 %",
    c.tier1_status,
    ROUND(c.total_capital_ratio * 100, 2) AS "TotalCap %",
    c.total_capital_status,
    ROUND(c.leverage_ratio * 100, 2)      AS "Leverage %",
    c.leverage_status,
    -- Overall status = worst (highest severity) among the four
    CASE
        WHEN 'BREACH'       IN (c.cet1_status, c.tier1_status, c.total_capital_status, c.leverage_status) THEN 'BREACH'
        WHEN 'NEAR_BREACH'  IN (c.cet1_status, c.tier1_status, c.total_capital_status, c.leverage_status) THEN 'NEAR_BREACH'
        WHEN 'ADEQUATE'     IN (c.cet1_status, c.tier1_status, c.total_capital_status, c.leverage_status) THEN 'ADEQUATE'
        ELSE 'WELL_CAPITALIZED'
    END AS overall_status
FROM classified c
ORDER BY c.bank_name, c.report_quarter;


-- -------------------------------------------------------
-- 3. Portfolio snapshot — latest quarter only
-- -------------------------------------------------------
WITH latest AS (
    SELECT MAX(report_quarter) AS q FROM quarterly_financials
)
SELECT
    b.bank_name,
    b.size_category,
    ROUND(cr.cet1_ratio * 100, 2)          AS "CET1 %",
    ROUND(cr.tier1_ratio * 100, 2)         AS "Tier1 %",
    ROUND(cr.total_capital_ratio * 100, 2) AS "TotalCap %",
    ROUND(cr.leverage_ratio * 100, 2)      AS "Leverage %",
    cr.overall_status
FROM capital_ratios cr
JOIN banks b ON b.bank_id = cr.bank_id
CROSS JOIN latest l
WHERE cr.report_quarter = l.q
ORDER BY
    CASE b.size_category
        WHEN 'G-SIB'          THEN 1
        WHEN 'Large Regional' THEN 2
        WHEN 'Regional'       THEN 3
        WHEN 'Community'      THEN 4
    END,
    b.bank_name;


-- -------------------------------------------------------
-- 4. Alert query — banks at NEAR_BREACH or BREACH
-- -------------------------------------------------------
SELECT
    b.bank_name,
    cr.report_quarter,
    cr.overall_status,
    ROUND(cr.cet1_ratio * 100, 2)          AS "CET1 %",
    ROUND(cr.tier1_ratio * 100, 2)         AS "Tier1 %",
    ROUND(cr.total_capital_ratio * 100, 2) AS "TotalCap %",
    ROUND(cr.leverage_ratio * 100, 2)      AS "Leverage %"
FROM capital_ratios cr
JOIN banks b ON b.bank_id = cr.bank_id
WHERE cr.overall_status IN ('NEAR_BREACH', 'BREACH')
ORDER BY cr.report_quarter, b.bank_name;
