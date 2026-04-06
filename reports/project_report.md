# Regulatory Capital Adequacy Report — Project Summary

**Prepared by:** Mario Tabares
**Date:** April 2026
**Reporting Period:** Q1 2021 through Q4 2023

---

## 1. Executive Summary

This report presents the findings of an automated regulatory capital adequacy monitoring system covering 10 FDIC-insured banks across 12 quarters (Q1 2021 through Q4 2023). The pipeline computes four Basel III capital ratios — CET1, Tier 1, Total Capital, and Leverage — from source financial data, performs multi-driver variance decomposition on all period-over-period changes, and generates natural-language commentary for audit-ready reporting.

As of Q4 2023, all 10 banks in the portfolio are classified as Well Capitalized, with a portfolio-average CET1 ratio of 11.23%. One bank (Zions Bancorporation) triggered a Near Breach alert in Q3 2022, when its CET1 ratio dropped to 7.50% and its leverage ratio fell to 4.46%. The bank has since recovered to 9.50% CET1 by Q4 2023. A total of 760 variance records were computed (440 QoQ, 320 YoY), with 705 flagged as significant. All 12 data validation checks passed.

---

## 2. Portfolio Overview

The portfolio spans four size categories:

| Category | Banks | CET1 Range (Q4 2023) |
|---|---|---|
| G-SIB | JPMorgan Chase, Bank of America, Wells Fargo, Citigroup | 11.29% - 12.94% |
| Large Regional | U.S. Bancorp, PNC Financial, Truist Financial | 9.76% - 10.65% |
| Regional | M&T Bank, Zions Bancorporation | 9.50% - 10.91% |
| Community | Glacier Bancorp | 13.00% |

**Data Source:** Synthetic Call Report data modeled on publicly available FDIC financial profiles. 120 bank-quarter records generated with realistic quarter-over-quarter variation and mathematically consistent cross-foot relationships.

---

## 3. Capital Adequacy Assessment

**Q4 2023 Portfolio Snapshot:**

| Bank | CET1 % | Tier 1 % | Total Cap % | Leverage % | Status |
|---|---|---|---|---|---|
| JPMorgan Chase | 12.94 | 14.61 | 17.00 | 8.23 | Well Capitalized |
| Bank of America | 11.29 | 12.36 | 14.37 | 6.60 | Well Capitalized |
| Citigroup | 11.96 | 13.05 | 15.14 | 7.22 | Well Capitalized |
| Wells Fargo | 11.86 | 13.45 | 14.99 | 7.54 | Well Capitalized |
| U.S. Bancorp | 10.65 | 11.59 | 12.75 | 7.11 | Well Capitalized |
| PNC Financial | 10.41 | 11.44 | 13.33 | 6.47 | Well Capitalized |
| Truist Financial | 9.76 | 10.85 | 12.93 | 6.43 | Well Capitalized |
| M&T Bank | 10.91 | 11.72 | 13.17 | 7.34 | Well Capitalized |
| Zions Bancorporation | 9.50 | 10.11 | 11.93 | 5.91 | Well Capitalized |
| Glacier Bancorp | 13.00 | 13.95 | 15.40 | 7.38 | Well Capitalized |

All 10 banks exceed the Basel III effective minimums (including conservation buffer) for all four ratios. G-SIB banks additionally clear their institution-specific surcharges.

---

## 4. Variance Analysis Highlights

The variance engine identified 705 significant QoQ and YoY ratio movements (absolute change >= 10 basis points). The most notable movements include:

**1. M&T Bank — Tier 1 Ratio Decline of 144bps in Q2 2023**
The Tier 1 ratio dropped from 12.38% to 10.93%, driven primarily by a 17.2% increase in risk-weighted assets ($172.6B to $202.3B). Decomposition shows +44bps from capital growth offset by -188bps from RWA expansion, consistent with a significant balance sheet acquisition. Net income was also depressed during the quarter, likely reflecting integration costs.

**2. Zions Bancorporation — CET1 Decline to 7.50% in Q3 2022**
CET1 fell from 8.20% to 7.50%, placing the bank within 50bps of the 7.0% effective minimum. The leverage ratio simultaneously dropped to 4.46%, within 46bps of the 4.0% minimum. Both the CET1 and leverage ratio breached the Near Breach threshold, triggering monitoring alerts.

**3. Citigroup — Total Capital Ratio Increase of 359bps in Q4 2022**
Total Capital ratio surged from 14.18% to 17.76%, the single largest QoQ movement in the portfolio. Driven by a 29.4% increase in total capital, reflecting strong capital accumulation.

**4. PNC Financial — Total Capital Ratio Decline of 319bps in Q2 2022**
Total Capital ratio fell from 14.55% to 11.36%, driven primarily by a 23.0% reduction in total capital, consistent with capital distribution activities.

---

## 5. Near-Breach Analysis: Zions Bancorporation

Zions Bancorporation is the only bank in the portfolio to trigger a Near Breach alert during the observation period.

**Timeline:**
| Quarter | CET1 % | Leverage % | Status |
|---|---|---|---|
| 2022-Q1 | 9.98 | 6.38 | Well Capitalized |
| 2022-Q2 | 8.20 | 5.68 | Well Capitalized |
| 2022-Q3 | 7.50 | 4.46 | **Near Breach** |
| 2022-Q4 | 8.30 | 5.83 | Well Capitalized |
| 2023-Q1 | 8.80 | 6.33 | Well Capitalized |
| 2023-Q4 | 9.50 | 5.91 | Well Capitalized |

The CET1 ratio fell 319bps over two quarters (Q1 to Q3 2022), bringing it within 50bps of the 7.0% effective minimum. The leverage ratio simultaneously fell to 4.46%, just 46bps above the 4.0% absolute minimum. The bank recovered over the subsequent five quarters, reaching 9.50% CET1 by Q4 2023 — a 200bps improvement from the trough.

---

## 6. Trend Observations

**Portfolio-Wide Trends (Q1 2021 through Q4 2023):**

- **G-SIBs maintained strong buffers** throughout, with CET1 ratios consistently above 11%. JPMorgan Chase led the portfolio with a Q4 2023 CET1 of 12.94%, well above its 11.5% effective minimum (including 4.5% G-SIB surcharge).

- **Large Regionals showed stable capital positions** in the 9.5%-10.7% CET1 range. Truist Financial had the lowest CET1 among this group (9.76% in Q4 2023) but remained comfortably above the 7.0% effective minimum.

- **Glacier Bancorp (Community) maintained the highest ratios** with CET1 never falling below 13.00%, reflecting the conservative capital management typical of well-run community banks.

- **RWA growth was the dominant driver** of ratio declines across the portfolio. In the M&T Bank Q2 2023 event, the denominator effect (-188bps) far exceeded the numerator effect (+44bps), illustrating how asset growth can pressure ratios even when capital is growing.

---

## 7. Recommendations

1. **Increase monitoring frequency for Zions Bancorporation.** Although the bank has recovered from its Q3 2022 near-breach, its CET1 ratio (9.50%) remains the lowest in the portfolio and bears closer surveillance. Quarterly early-warning triggers should be set at 8.50% CET1.

2. **Review M&T Bank's RWA growth trajectory.** The 17.2% single-quarter RWA increase in Q2 2023 warrants examination of the underlying asset quality and risk-weight composition. Ensure post-acquisition integration does not introduce concentration risk.

3. **Evaluate Truist Financial's capital trajectory.** With the lowest CET1 among Large Regional banks (9.76%), Truist should be monitored for further deterioration, particularly if lending growth accelerates.

4. **Establish automated threshold alerting.** Deploy the dashboard's monitoring capabilities to generate email or Slack notifications when any bank's ratio falls within 100bps of its applicable effective minimum.

---

## 8. Data Quality & Governance

All 12 data validation checks passed:

| Check Type | Checks | Result |
|---|---|---|
| Cross-foot (consistency) | 3 | All Passed |
| Bounds | 4 | All Passed |
| Completeness | 3 | All Passed |
| Consistency | 2 | All Passed |

The pipeline validates that Tier 1 = CET1 + AT1, Total Capital = Tier 1 + Tier 2, all ratios are mathematically recomputable from source financials, and status classifications match threshold logic. No null values, missing quarters, or out-of-bounds ratios were detected.
