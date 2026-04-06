-- ==========================================================================
-- Variance Analysis Queries
-- Quarter-over-Quarter and Year-over-Year capital ratio variance
-- ==========================================================================

-- -------------------------------------------------------
-- 1. QoQ variance for all ratios (basic)
-- -------------------------------------------------------
-- Computes the change in each ratio from one quarter to the next,
-- expressed in basis points (1 bps = 0.01%).

WITH ordered AS (
    SELECT
        cr.bank_id,
        b.bank_name,
        cr.report_quarter,
        cr.cet1_ratio,
        cr.tier1_ratio,
        cr.total_capital_ratio,
        cr.leverage_ratio,
        cr.overall_status,
        LAG(cr.report_quarter)       OVER w AS prior_quarter,
        LAG(cr.cet1_ratio)           OVER w AS prior_cet1,
        LAG(cr.tier1_ratio)          OVER w AS prior_tier1,
        LAG(cr.total_capital_ratio)  OVER w AS prior_total_cap,
        LAG(cr.leverage_ratio)       OVER w AS prior_leverage
    FROM capital_ratios cr
    JOIN banks b ON b.bank_id = cr.bank_id
    WINDOW w AS (PARTITION BY cr.bank_id ORDER BY cr.report_quarter)
)
SELECT
    bank_name,
    prior_quarter                                          AS "From",
    report_quarter                                         AS "To",
    ROUND((cet1_ratio - prior_cet1) * 10000, 1)           AS "CET1 chg (bps)",
    ROUND((tier1_ratio - prior_tier1) * 10000, 1)         AS "Tier1 chg (bps)",
    ROUND((total_capital_ratio - prior_total_cap) * 10000, 1) AS "TotCap chg (bps)",
    ROUND((leverage_ratio - prior_leverage) * 10000, 1)   AS "Leverage chg (bps)",
    overall_status
FROM ordered
WHERE prior_quarter IS NOT NULL
ORDER BY bank_name, report_quarter;


-- -------------------------------------------------------
-- 2. CET1 variance decomposition (numerator / denominator)
-- -------------------------------------------------------
-- Numerator effect  = (C2 - C1) / R1   (capital change holding RWA constant)
-- Denominator effect = C2*(1/R2 - 1/R1) (RWA change holding capital constant)

WITH paired AS (
    SELECT
        b.bank_name,
        cur.report_quarter  AS current_q,
        prev.report_quarter AS prior_q,
        cur.cet1_capital    AS c2,
        prev.cet1_capital   AS c1,
        cur.risk_weighted_assets  AS r2,
        prev.risk_weighted_assets AS r1
    FROM quarterly_financials cur
    JOIN quarterly_financials prev
        ON cur.bank_id = prev.bank_id
        AND cur.report_quarter = (
            -- next quarter mapping
            CASE prev.report_quarter
                WHEN '2021-Q1' THEN '2021-Q2'
                WHEN '2021-Q2' THEN '2021-Q3'
                WHEN '2021-Q3' THEN '2021-Q4'
                WHEN '2021-Q4' THEN '2022-Q1'
                WHEN '2022-Q1' THEN '2022-Q2'
                WHEN '2022-Q2' THEN '2022-Q3'
                WHEN '2022-Q3' THEN '2022-Q4'
                WHEN '2022-Q4' THEN '2023-Q1'
                WHEN '2023-Q1' THEN '2023-Q2'
                WHEN '2023-Q2' THEN '2023-Q3'
                WHEN '2023-Q3' THEN '2023-Q4'
            END
        )
    JOIN banks b ON b.bank_id = cur.bank_id
)
SELECT
    bank_name,
    prior_q,
    current_q,
    ROUND((c2::numeric/r2 - c1::numeric/r1) * 10000, 1)       AS "Total Change (bps)",
    ROUND(((c2 - c1)::numeric / r1) * 10000, 1)               AS "Numerator Effect (bps)",
    ROUND((c2::numeric * (1.0/r2 - 1.0/r1)) * 10000, 1)      AS "Denominator Effect (bps)",
    ROUND((c2 - c1)::numeric / c1 * 100, 2)                   AS "Capital Chg %",
    ROUND((r2 - r1)::numeric / r1 * 100, 2)                   AS "RWA Chg %"
FROM paired
ORDER BY bank_name, current_q;


-- -------------------------------------------------------
-- 3. Significant variances only (>= 10 bps)
-- -------------------------------------------------------
SELECT
    vl.ratio_name,
    b.bank_name,
    vl.period_prior,
    vl.period_current,
    vl.comparison_type,
    vl.absolute_change_bps,
    vl.direction,
    vl.numerator_effect_bps,
    vl.denominator_effect_bps,
    vl.commentary
FROM variance_log vl
JOIN banks b ON b.bank_id = vl.bank_id
WHERE vl.is_significant = TRUE
ORDER BY ABS(vl.absolute_change_bps) DESC;


-- -------------------------------------------------------
-- 4. YoY variance summary (latest available)
-- -------------------------------------------------------
SELECT
    b.bank_name,
    vl.ratio_name,
    vl.period_prior   AS "Year-Ago Q",
    vl.period_current  AS "Current Q",
    vl.absolute_change_bps AS "Change (bps)",
    vl.direction,
    vl.commentary
FROM variance_log vl
JOIN banks b ON b.bank_id = vl.bank_id
WHERE vl.comparison_type = 'YoY'
  AND vl.period_current IN ('2023-Q1','2023-Q2','2023-Q3','2023-Q4')
  AND vl.is_significant = TRUE
ORDER BY ABS(vl.absolute_change_bps) DESC;
