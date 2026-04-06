# Methodology

This document describes the analytical methodology used by the Regulatory Capital and Compliance Variance Reporting System. It covers ratio computation, variance decomposition, compliance status classification, G-SIB surcharge application, commentary generation, and data validation.

---

## 1. Capital Ratio Formulas

The system computes four Basel III capital adequacy ratios for each bank-quarter observation.

### CET1 Ratio

```
CET1 Ratio = CET1 Capital / Risk-Weighted Assets
```

Common Equity Tier 1 capital divided by total risk-weighted assets. This is the most scrutinized measure of a bank's core equity strength.

### Tier 1 Capital Ratio

```
Tier 1 Ratio = Tier 1 Capital / Risk-Weighted Assets
```

Tier 1 capital (CET1 plus Additional Tier 1 instruments) divided by risk-weighted assets.

### Total Capital Ratio

```
Total Capital Ratio = Total Capital / Risk-Weighted Assets
```

Total regulatory capital (Tier 1 plus Tier 2 capital) divided by risk-weighted assets.

### Leverage Ratio

```
Leverage Ratio = Tier 1 Capital / Total Leverage Exposure
```

Tier 1 capital divided by total leverage exposure, providing a non-risk-weighted backstop measure.

---

## 2. Variance Decomposition

For each ratio, the system computes both quarter-over-quarter (QoQ) and year-over-year (YoY) variances, then decomposes each change into its contributing factors.

### Definitions

Let:
- `C1` = prior period numerator (capital component)
- `C2` = current period numerator (capital component)
- `R1` = prior period denominator (RWA or leverage exposure)
- `R2` = current period denominator (RWA or leverage exposure)

The total ratio change is:

```
Total Change = C2/R2 - C1/R1
```

### Numerator Effect (Capital Contribution)

```
Numerator Effect = (C2 - C1) / R1
```

This isolates the impact of the change in the capital component, holding the denominator constant at its prior-period value.

### Denominator Effect (RWA / Exposure Contribution)

```
Denominator Effect = C2 * (1/R2 - 1/R1)
```

This isolates the impact of the change in the denominator, evaluated at the current-period capital level.

### Interaction Term

```
Interaction = Total Change - Numerator Effect - Denominator Effect
```

Because the numerator and denominator move simultaneously, a cross-product interaction term arises. The system allocates the interaction to whichever driver has the larger absolute effect:

- If `|Numerator Effect| >= |Denominator Effect|`, the interaction is added to the numerator effect.
- Otherwise, the interaction is added to the denominator effect.

All effects are expressed in basis points (multiplied by 10,000 and rounded to two decimal places).

### Significance Threshold

A variance is flagged as significant when the absolute change equals or exceeds **10 basis points**. Commentary is generated only for significant variances.

---

## 3. Status Classification Logic

Each ratio value is classified into one of four compliance statuses. The classification uses a tiered threshold structure.

### Regulatory Thresholds

| Ratio | Minimum | Conservation Buffer | Effective Minimum | Well-Capitalized |
|---|---|---|---|---|
| CET1 Ratio | 4.5% | 2.5% | 7.0% | 6.5% |
| Tier 1 Ratio | 6.0% | 2.5% | 8.5% | 8.0% |
| Total Capital Ratio | 8.0% | 2.5% | 10.5% | 10.0% |
| Leverage Ratio | 4.0% | -- | -- | 5.0% |

The leverage ratio does not carry a conservation buffer or a separate effective minimum; its minimum threshold serves as the floor.

### Near-Breach Proximity

```
NEAR_BREACH threshold = Effective Minimum + 50 bps
```

A bank is classified as NEAR_BREACH when its ratio falls within 50 basis points above the effective minimum (or, for G-SIBs, the adjusted effective minimum) but remains at or above the absolute minimum.

### Classification Rules

The classification is evaluated top-down. The first condition that matches determines the status:

```
if ratio_value >= well_capitalized:
    status = WELL_CAPITALIZED
elif ratio_value >= effective_minimum + 0.0050:
    status = ADEQUATE
elif ratio_value >= minimum:
    status = NEAR_BREACH
else:
    status = BREACH
```

| Status | Condition |
|---|---|
| `WELL_CAPITALIZED` | Ratio >= well-capitalized threshold (including G-SIB surcharge if applicable) |
| `ADEQUATE` | Ratio >= effective minimum + 50 bps, but below well-capitalized |
| `NEAR_BREACH` | Ratio >= absolute minimum, but within 50 bps of the effective minimum |
| `BREACH` | Ratio below the absolute minimum |

### Overall Status

Each bank-quarter record receives an overall status equal to the worst (most severe) status across all four ratios. Severity ordering: `WELL_CAPITALIZED < ADEQUATE < NEAR_BREACH < BREACH`.

---

## 4. G-SIB Surcharge Application

Global Systemically Important Banks (G-SIBs) are subject to additional capital surcharges that raise both the well-capitalized and effective minimum thresholds.

### Surcharge Schedule

| Bank | Ticker | G-SIB Surcharge |
|---|---|---|
| JPMorgan Chase | JPM | 4.5% |
| Bank of America | BAC | 3.0% |
| Wells Fargo | WFC | 2.0% |
| Citigroup | C | 3.0% |

### Application Rules

1. The surcharge is added to both the `well_capitalized` and `effective_minimum` thresholds.
2. The surcharge applies only to **risk-based ratios** (CET1, Tier 1, and Total Capital). It does **not** apply to the leverage ratio.
3. The absolute `minimum` threshold is not modified by the surcharge.
4. Non-G-SIB banks carry a surcharge of 0.0% and use the base thresholds without adjustment.

### Example: JPMorgan Chase CET1 Classification

With a 4.5% surcharge applied to the base CET1 thresholds:

| Threshold | Base | Adjusted |
|---|---|---|
| Well-Capitalized | 6.5% | 11.0% |
| Effective Minimum | 7.0% | 11.5% |
| NEAR_BREACH floor | 7.5% | 12.0% |
| Absolute Minimum | 4.5% | 4.5% (unchanged) |

---

## 5. Commentary Generation

The system generates natural-language commentary for each significant variance (>= 10 bps). Commentary follows structured templates that identify the direction, magnitude, primary driver, and underlying reason.

### Template Structures

**Increase driven by capital growth (numerator dominant):**

```
{Label} increased {bps}bps {QoQ|YoY} from {prior%} to {current%}, driven
primarily by a {cap_change%} increase in {capital_label} ({prior$} to
{current$}), reflecting {reason}.
```

**Increase driven by denominator decline (denominator dominant):**

```
{Label} increased {bps}bps {QoQ|YoY} from {prior%} to {current%}, driven
primarily by a {denom_change%} decrease in {denom_label} ({prior$} to
{current$}), reflecting {reason}.
```

**Decrease driven by denominator growth (denominator dominant):**

```
{Label} declined {bps}bps {QoQ|YoY} from {prior%} to {current%}, driven
primarily by a {denom_change%} increase in {denom_label} ({prior$} to
{current$})[, partially offset by a {cap_change%} increase in
{capital_label}], due to {reason}.
```

The partial offset clause is included only when the capital component increased by more than 0.5%.

**Decrease driven by capital decline (numerator dominant):**

```
{Label} declined {bps}bps {QoQ|YoY} from {prior%} to {current%}, driven
primarily by a {cap_change%} decrease in {capital_label} ({prior$} to
{current$}), due to {reason}.
```

**Flat:**

```
{Label} remained flat {QoQ|YoY} at {current%}.
```

### Reason Logic

The reason is determined by evaluating the following conditions in order. The last matching condition wins:

| Priority | Condition | Reason Text |
|---|---|---|
| 1 | Net income increased > 5% over prior period | "strong earnings performance" |
| 2 | Net income decreased > 10% from prior period | "lower net income and increased provisioning" |
| 3 | Denominator change > 5% | "significant asset growth, potentially from acquisitions or expanded lending" |
| 4 | Denominator change > 3% | "portfolio growth, likely from increased lending activity" |
| 5 | Direction is DOWN, capital declined > 0.5%, and denominator change < 2% | "capital distribution activities (dividends, buybacks)" |
| 6 | Default (direction UP) | "organic capital accumulation through retained earnings" |
| 7 | Default (direction DOWN) | "a combination of capital and balance sheet movements" |

### Near-Breach Warning

When the current status is `NEAR_BREACH` or `BREACH`, the following sentence is appended to the commentary:

> "The bank is approaching regulatory minimums and should be monitored closely."

---

## 6. Validation Checks

The system executes 12 validation checks across four categories. All results are persisted to the `validation_checks` table for audit trail purposes.

### Cross-Foot Checks

| # | Check Name | Type | Description |
|---|---|---|---|
| 1 | `tier1_equals_cet1_plus_at1` | cross_foot | Verifies that Tier 1 Capital = CET1 Capital + Additional Tier 1 Capital, within a $1,000 (thousands) tolerance. |
| 2 | `total_capital_equals_tier1_plus_tier2` | cross_foot | Verifies that Total Capital = Tier 1 Capital + Tier 2 Capital, within a $1,000 (thousands) tolerance. |
| 3 | `ratio_recalculation` | cross_foot | Independently recalculates all four ratios from source financials and compares to stored values, within a 0.01% (1 bps) tolerance. |

### Bounds Checks

| # | Check Name | Type | Description |
|---|---|---|---|
| 4 | `ratios_between_0_and_1` | bounds | Confirms all four computed ratios fall within the [0, 1] range. |
| 5 | `positive_assets` | bounds | Confirms total assets are strictly positive for every bank-quarter record. |
| 6 | `positive_rwa` | bounds | Confirms risk-weighted assets are strictly positive for every bank-quarter record. |
| 7 | `rwa_less_than_assets` | bounds | Confirms risk-weighted assets do not exceed 1.5 times total assets, a reasonableness ceiling. |

### Completeness Checks

| # | Check Name | Type | Description |
|---|---|---|---|
| 8 | `no_missing_quarters` | completeness | Verifies each bank has exactly 12 quarterly records (2021-Q1 through 2023-Q4). |
| 9 | `no_null_ratios` | completeness | Checks for null values across all four ratio columns in the capital_ratios table. |
| 10 | `no_null_financials` | completeness | Checks for null values across 11 financial columns (total_assets, risk_weighted_assets, cet1_capital, additional_tier1_capital, tier1_capital, tier2_capital, total_capital, total_leverage_exposure, net_income, loan_loss_provisions, retained_earnings). |

### Consistency Checks

| # | Check Name | Type | Description |
|---|---|---|---|
| 11 | `status_matches_threshold` | consistency | Reapplies the full classification logic (including G-SIB surcharges and near-breach thresholds) to every bank-quarter-ratio combination and compares against stored status values. |
| 12 | `variance_direction_matches` | consistency | Verifies that the stored direction label (UP, DOWN, FLAT) is consistent with the sign of the absolute change in basis points, using a 1 bps tolerance. |
