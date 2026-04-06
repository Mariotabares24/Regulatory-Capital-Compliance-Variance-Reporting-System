# Basel III Framework Reference

## Overview

Basel III is a set of international banking regulations developed by the Basel Committee on Banking Supervision (BCBS), a body housed within the Bank for International Settlements (BIS). It was introduced in direct response to the 2007-2008 global financial crisis, which exposed critical weaknesses in how banks measured, managed, and held capital against risk. Major institutions that appeared well-capitalized under previous rules (Basel II) proved dangerously undercapitalized when losses materialized, leading to taxpayer-funded bailouts and severe economic disruption.

The core objective of Basel III is straightforward: ensure that banks hold enough high-quality capital to absorb losses during periods of financial stress without requiring government intervention. It achieves this by raising the quantity and quality of required capital, introducing new liquidity standards, and adding a non-risk-based leverage backstop.

Basel III was phased in beginning in 2013, with full implementation (including the final "Basel III endgame" revisions to risk-weighted asset calculations) scheduled to take effect across major jurisdictions by the mid-2020s.

## Key Capital Ratios

Basel III defines four primary capital adequacy ratios. Each expresses a category of capital as a percentage of risk-weighted assets (or total exposure, in the case of leverage).

| Ratio | Numerator | Denominator | Minimum Requirement |
|---|---|---|---|
| Common Equity Tier 1 (CET1) | CET1 Capital | Risk-Weighted Assets | 4.5% |
| Tier 1 Capital | CET1 + Additional Tier 1 | Risk-Weighted Assets | 6.0% |
| Total Capital | Tier 1 + Tier 2 Capital | Risk-Weighted Assets | 8.0% |
| Leverage Ratio | Tier 1 Capital | Total Leverage Exposure | 3.0% |

The first three ratios are risk-sensitive -- they scale with the riskiness of a bank's asset portfolio. The leverage ratio serves as a non-risk-sensitive floor, preventing banks from becoming excessively leveraged even if their risk models suggest low risk levels.

## What Counts as CET1 Capital

CET1 capital is the highest-quality form of regulatory capital and the focus of the framework. It represents funding that is fully available to absorb losses on a going-concern basis. CET1 includes:

- **Common shares** issued by the bank (ordinary voting equity)
- **Retained earnings** accumulated over time from net income not distributed as dividends
- **Accumulated other comprehensive income (AOCI)** such as unrealized gains/losses on certain securities (subject to jurisdictional filters)
- **Common stock surplus** (share premium / additional paid-in capital above par value)

Goodwill, deferred tax assets (above threshold deductions), and investments in other financial institutions are deducted from CET1, as they would not be available to absorb losses in a stress scenario.

Additional Tier 1 (AT1) capital includes instruments such as contingent convertible bonds (CoCos) that convert to equity or are written down when capital falls below a trigger level. Tier 2 capital includes subordinated debt with remaining maturity of at least five years and general loan-loss provisions.

## Risk-Weighted Assets (RWA)

Risk-weighted assets are the denominator for the three risk-based capital ratios. Rather than treating every dollar of assets equally, Basel III assigns risk weights that reflect the probability and severity of loss for each asset class. This means a bank needs more capital to back a risky loan portfolio than it does to back holdings of government securities.

Representative risk weights under the standardized approach:

- **0%** -- Cash, claims on sovereign governments rated AA- or above
- **20%** -- Claims on banks and public sector entities in well-rated jurisdictions
- **35%** -- Residential mortgages meeting prudent underwriting criteria
- **75%** -- Retail and small business exposures (credit cards, personal loans)
- **100%** -- Corporate loans, commercial real estate, lower-rated sovereign debt
- **150%** -- Substandard or past-due exposures, speculative equity holdings

A bank with USD 100 billion in total assets might have only USD 60 billion in risk-weighted assets if its portfolio skews toward lower-risk categories. The RWA figure, not total assets, determines how much capital the bank must hold under the risk-based ratios.

Banks may also use internal models (the Internal Ratings-Based approach) to calculate RWA, subject to supervisory approval and, under the Basel III finalization, an output floor set at 72.5% of the standardized approach result.

## Capital Buffers

Beyond the minimum ratios, Basel III introduces additional capital buffers that must be met with CET1 capital:

**Capital Conservation Buffer (CCB):** A fixed buffer of 2.5% of RWA, applicable to all banks. Combined with the 4.5% CET1 minimum, this effectively sets the operating CET1 floor at 7.0% for most banks.

**Countercyclical Capital Buffer (CCyB):** A variable buffer of 0% to 2.5% of RWA, set by national regulators based on credit conditions. It is activated during periods of excessive credit growth and released during downturns to support lending capacity.

**G-SIB Surcharge:** An additional CET1 requirement of 1.0% to 3.5% of RWA, applied to banks designated as Global Systemically Important Banks. The surcharge is calibrated based on the institution's size, interconnectedness, cross-jurisdictional activity, substitutability, and complexity. As of recent assessments, most designated G-SIBs face surcharges between 1.0% and 2.5%.

For a G-SIB with a 2.0% surcharge, the fully loaded CET1 requirement would be:

> 4.5% (minimum) + 2.5% (CCB) + 2.0% (G-SIB surcharge) = **9.0% CET1**

## Consequences of Breaching Minimums

When a bank's capital ratios fall below the combined minimum-plus-buffer thresholds, it faces automatic constraints on the distribution of earnings. These restrictions are designed to force capital rebuilding without requiring immediate supervisory intervention.

Specifically, a bank that operates within the buffer zone (above the hard minimum but below the minimum plus buffer) faces graduated restrictions on:

- **Dividend payments** to common shareholders
- **Share buybacks** and other discretionary capital distributions
- **Discretionary bonus payments** to staff

The restrictions follow a tiered structure. A bank in the bottom quartile of the buffer zone may retain up to 100% of earnings (no distributions permitted), while a bank in the top quartile may distribute up to 60% of earnings. If a bank breaches the hard minimum itself (e.g., CET1 falls below 4.5%), supervisors have authority to take more direct corrective action, which may include requiring a capital restoration plan, restricting business activities, or, in extreme cases, initiating resolution proceedings.

These automatic constraints create a strong incentive for banks to maintain capital well above regulatory minimums -- a design feature intended to ensure that buffers are genuinely usable during stress rather than serving as de facto hard floors.
