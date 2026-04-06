"""
Variance Decomposition & Commentary Engine
Computes QoQ and YoY variance for all capital ratios, decomposes into
numerator (capital) and denominator (RWA/leverage exposure) effects,
and generates natural-language commentary for audit-ready reporting.
"""

import sys
import os
import pandas as pd
from sqlalchemy import create_engine, text

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from config.config import DATABASE_URL, SIGNIFICANT_VARIANCE_BPS, NEAR_BREACH_BPS

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

RATIO_META = {
    'cet1_ratio': {
        'label': 'CET1 Ratio',
        'numerator_col': 'cet1_capital',
        'denominator_col': 'risk_weighted_assets',
        'capital_label': 'CET1 capital',
        'denom_label': 'risk-weighted assets',
    },
    'tier1_ratio': {
        'label': 'Tier 1 Ratio',
        'numerator_col': 'tier1_capital',
        'denominator_col': 'risk_weighted_assets',
        'capital_label': 'Tier 1 capital',
        'denom_label': 'risk-weighted assets',
    },
    'total_capital_ratio': {
        'label': 'Total Capital Ratio',
        'numerator_col': 'total_capital',
        'denominator_col': 'risk_weighted_assets',
        'capital_label': 'total capital',
        'denom_label': 'risk-weighted assets',
    },
    'leverage_ratio': {
        'label': 'Leverage Ratio',
        'numerator_col': 'tier1_capital',
        'denominator_col': 'total_leverage_exposure',
        'capital_label': 'Tier 1 capital',
        'denom_label': 'total leverage exposure',
    },
}

QUARTER_ORDER = [
    '2021-Q1', '2021-Q2', '2021-Q3', '2021-Q4',
    '2022-Q1', '2022-Q2', '2022-Q3', '2022-Q4',
    '2023-Q1', '2023-Q2', '2023-Q3', '2023-Q4',
]


def fmt_dollars(value_thousands):
    """Format dollar amount in thousands to human-readable string."""
    v = abs(float(value_thousands))
    if v >= 1_000_000_000:
        return f"${v / 1_000_000_000:.1f}T"
    elif v >= 1_000_000:
        return f"${v / 1_000_000:.1f}B"
    elif v >= 1_000:
        return f"${v / 1_000:.1f}M"
    else:
        return f"${v:,.0f}K"


def _decompose(c1, c2, r1, r2):
    """
    Decompose ratio change into numerator and denominator effects (in bps).

    Prior ratio = C1/R1,  Current ratio = C2/R2
    Numerator effect  = (C2 - C1) / R1              (capital change contribution)
    Denominator effect = C2 * (1/R2 - 1/R1)         (denominator change contribution)
    Interaction        = total - numerator - denominator  (allocated to larger driver)
    """
    total_change = (c2 / r2) - (c1 / r1)
    num_effect = (c2 - c1) / r1
    den_effect = c2 * (1.0 / r2 - 1.0 / r1)
    interaction = total_change - num_effect - den_effect

    # Allocate interaction to the larger absolute effect
    if abs(num_effect) >= abs(den_effect):
        num_effect += interaction
    else:
        den_effect += interaction

    return round(num_effect * 10000, 2), round(den_effect * 10000, 2)


def _generate_commentary(ratio_name, meta, abs_bps, direction,
                          prior_ratio, current_ratio,
                          cap_prior, cap_current,
                          denom_prior, denom_current,
                          num_effect_bps, den_effect_bps,
                          ni_prior, ni_current,
                          status_current, comparison_label):
    """Generate natural-language variance commentary."""

    prior_pct = prior_ratio * 100
    current_pct = current_ratio * 100
    label = meta['label']
    cap_label = meta['capital_label']
    denom_label = meta['denom_label']

    cap_change_pct = (cap_current - cap_prior) / cap_prior * 100 if cap_prior else 0
    denom_change_pct = (denom_current - denom_prior) / denom_prior * 100 if denom_prior else 0

    cap_prior_fmt = fmt_dollars(cap_prior)
    cap_current_fmt = fmt_dollars(cap_current)
    denom_prior_fmt = fmt_dollars(denom_prior)
    denom_current_fmt = fmt_dollars(denom_current)

    # Determine primary driver
    num_dominant = abs(num_effect_bps) >= abs(den_effect_bps)

    # Reason logic
    reason = ""
    if ni_current is not None and ni_prior is not None:
        if ni_current > ni_prior * 1.05:
            reason = "strong earnings performance"
        elif ni_current < ni_prior * 0.90:
            reason = "lower net income and increased provisioning"

    if abs(denom_change_pct) > 5:
        reason = "significant asset growth, potentially from acquisitions or expanded lending"
    elif abs(denom_change_pct) > 3:
        reason = "portfolio growth, likely from increased lending activity"

    if direction == 'DOWN' and cap_change_pct < -0.5 and abs(denom_change_pct) < 2:
        reason = "capital distribution activities (dividends, buybacks)"

    if not reason:
        if direction == 'UP':
            reason = "organic capital accumulation through retained earnings"
        else:
            reason = "a combination of capital and balance sheet movements"

    # Build commentary
    if direction == 'UP':
        if num_dominant:
            commentary = (
                f"{label} increased {abs(abs_bps):.0f}bps {comparison_label} from "
                f"{prior_pct:.2f}% to {current_pct:.2f}%, driven primarily by a "
                f"{abs(cap_change_pct):.1f}% increase in {cap_label} "
                f"({cap_prior_fmt} to {cap_current_fmt}), reflecting {reason}."
            )
        else:
            commentary = (
                f"{label} increased {abs(abs_bps):.0f}bps {comparison_label} from "
                f"{prior_pct:.2f}% to {current_pct:.2f}%, driven primarily by a "
                f"{abs(denom_change_pct):.1f}% decrease in {denom_label} "
                f"({denom_prior_fmt} to {denom_current_fmt}), reflecting {reason}."
            )
    elif direction == 'DOWN':
        if not num_dominant:
            # Denominator (RWA) growth is the primary driver
            offset = ""
            if cap_change_pct > 0.5:
                offset = (f", partially offset by a {cap_change_pct:.1f}% increase "
                          f"in {cap_label}")
            commentary = (
                f"{label} declined {abs(abs_bps):.0f}bps {comparison_label} from "
                f"{prior_pct:.2f}% to {current_pct:.2f}%, driven primarily by a "
                f"{abs(denom_change_pct):.1f}% increase in {denom_label} "
                f"({denom_prior_fmt} to {denom_current_fmt}){offset}, "
                f"due to {reason}."
            )
        else:
            commentary = (
                f"{label} declined {abs(abs_bps):.0f}bps {comparison_label} from "
                f"{prior_pct:.2f}% to {current_pct:.2f}%, driven primarily by a "
                f"{abs(cap_change_pct):.1f}% decrease in {cap_label} "
                f"({cap_prior_fmt} to {cap_current_fmt}), due to {reason}."
            )
    else:
        commentary = (
            f"{label} remained flat {comparison_label} at {current_pct:.2f}%."
        )

    # Append near-breach warning
    if status_current in ('NEAR_BREACH', 'BREACH'):
        commentary += (" The bank is approaching regulatory minimums and should "
                       "be monitored closely.")

    return commentary


# ---------------------------------------------------------------------------
# Main engine
# ---------------------------------------------------------------------------

def compute_variances(db_url=None):
    engine = create_engine(db_url or DATABASE_URL)

    # Load financials + ratios + statuses
    query = """
        SELECT b.bank_id, b.bank_name,
               qf.report_quarter,
               qf.cet1_capital, qf.tier1_capital, qf.total_capital,
               qf.risk_weighted_assets, qf.total_leverage_exposure,
               qf.net_income,
               cr.cet1_ratio, cr.tier1_ratio, cr.total_capital_ratio, cr.leverage_ratio,
               cr.cet1_status, cr.tier1_status, cr.total_capital_status, cr.leverage_status,
               cr.overall_status
        FROM quarterly_financials qf
        JOIN banks b ON b.bank_id = qf.bank_id
        JOIN capital_ratios cr ON cr.bank_id = qf.bank_id AND cr.report_quarter = qf.report_quarter
        ORDER BY b.bank_name, qf.report_quarter
    """
    df = pd.read_sql(query, engine)

    status_map = {
        'cet1_ratio': 'cet1_status',
        'tier1_ratio': 'tier1_status',
        'total_capital_ratio': 'total_capital_status',
        'leverage_ratio': 'leverage_status',
    }

    records = []

    for bank_name, bdf in df.groupby('bank_name'):
        bdf = bdf.sort_values('report_quarter').reset_index(drop=True)

        for ratio_name, meta in RATIO_META.items():
            num_col = meta['numerator_col']
            den_col = meta['denominator_col']

            for i in range(len(bdf)):
                current = bdf.iloc[i]
                q_cur = current['report_quarter']
                qi_cur = QUARTER_ORDER.index(q_cur) if q_cur in QUARTER_ORDER else -1

                pairs = []  # (prior_row, comparison_type, label)

                # QoQ: previous quarter
                if i > 0:
                    pairs.append((bdf.iloc[i - 1], 'QoQ', 'QoQ'))

                # YoY: same quarter prior year (4 quarters back)
                if i >= 4:
                    pairs.append((bdf.iloc[i - 4], 'YoY', 'YoY'))

                for prior, comp_type, comp_label in pairs:
                    val_cur = float(current[ratio_name])
                    val_pri = float(prior[ratio_name])
                    change = val_cur - val_pri
                    abs_bps = round(change * 10000, 2)
                    pct_change = round(change / val_pri * 100, 4) if val_pri else 0.0

                    if change > 0.00001:
                        direction = 'UP'
                    elif change < -0.00001:
                        direction = 'DOWN'
                    else:
                        direction = 'FLAT'

                    is_sig = abs(abs_bps) >= SIGNIFICANT_VARIANCE_BPS

                    # Decompose
                    c1 = float(prior[num_col])
                    c2 = float(current[num_col])
                    r1 = float(prior[den_col])
                    r2 = float(current[den_col])
                    num_eff, den_eff = _decompose(c1, c2, r1, r2)

                    # Commentary (only for significant variances)
                    commentary = ""
                    if is_sig:
                        ni_prior = float(prior['net_income']) if prior['net_income'] else None
                        ni_current = float(current['net_income']) if current['net_income'] else None
                        status_cur = current[status_map[ratio_name]]

                        commentary = _generate_commentary(
                            ratio_name, meta, abs_bps, direction,
                            val_pri, val_cur,
                            c1, c2, r1, r2,
                            num_eff, den_eff,
                            ni_prior, ni_current,
                            status_cur, comp_label,
                        )

                    records.append({
                        'bank_id': int(current['bank_id']),
                        'ratio_name': ratio_name,
                        'period_current': q_cur,
                        'period_prior': prior['report_quarter'],
                        'comparison_type': comp_type,
                        'value_current': val_cur,
                        'value_prior': val_pri,
                        'absolute_change_bps': abs_bps,
                        'pct_change': pct_change,
                        'direction': direction,
                        'is_significant': is_sig,
                        'numerator_effect_bps': num_eff,
                        'denominator_effect_bps': den_eff,
                        'commentary': commentary,
                    })

    result_df = pd.DataFrame(records)

    # Persist
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM variance_log"))

    result_df.to_sql('variance_log', engine, if_exists='append', index=False, method='multi')

    # -----------------------------------------------------------------------
    # Verification
    # -----------------------------------------------------------------------
    total = len(result_df)
    qoq = len(result_df[result_df['comparison_type'] == 'QoQ'])
    yoy = len(result_df[result_df['comparison_type'] == 'YoY'])
    sig = result_df['is_significant'].sum()

    print(f"Variance records: {total} total ({qoq} QoQ, {yoy} YoY)")
    print(f"Significant variances (>= {SIGNIFICANT_VARIANCE_BPS}bps): {sig}")

    # Top 5 largest absolute variances
    top5 = result_df.nlargest(5, 'absolute_change_bps', keep='first')
    print(f"\n=== TOP 5 LARGEST VARIANCES ===")
    for _, r in top5.iterrows():
        bank = df[df['bank_id'] == r['bank_id']]['bank_name'].iloc[0]
        print(f"\n  {bank} | {r['ratio_name']} | {r['period_prior']} -> {r['period_current']} "
              f"| {r['absolute_change_bps']:+.0f}bps ({r['comparison_type']})")
        if r['commentary']:
            print(f"  Commentary: {r['commentary'][:200]}")

    # Bottom 5 (largest declines)
    bot5 = result_df.nsmallest(5, 'absolute_change_bps', keep='first')
    print(f"\n=== TOP 5 LARGEST DECLINES ===")
    for _, r in bot5.iterrows():
        bank = df[df['bank_id'] == r['bank_id']]['bank_name'].iloc[0]
        print(f"\n  {bank} | {r['ratio_name']} | {r['period_prior']} -> {r['period_current']} "
              f"| {r['absolute_change_bps']:+.0f}bps ({r['comparison_type']})")
        if r['commentary']:
            print(f"  Commentary: {r['commentary'][:200]}")

    # NEAR_BREACH commentary
    nb_records = result_df[result_df['commentary'].str.contains('regulatory minimums', na=False)]
    if not nb_records.empty:
        print(f"\n=== NEAR-BREACH COMMENTARY ({len(nb_records)} records) ===")
        for _, r in nb_records.iterrows():
            bank = df[df['bank_id'] == r['bank_id']]['bank_name'].iloc[0]
            print(f"\n  {bank} | {r['ratio_name']} | {r['period_current']} ({r['comparison_type']})")
            print(f"  {r['commentary'][:300]}")

    # M&T Bank Q2 2023 check
    mtb_id = df[df['bank_name'] == 'M&T Bank']['bank_id'].iloc[0]
    mtb_q2 = result_df[
        (result_df['bank_id'] == mtb_id) &
        (result_df['period_current'] == '2023-Q2') &
        (result_df['comparison_type'] == 'QoQ') &
        (result_df['ratio_name'].isin(['cet1_ratio', 'tier1_ratio']))
    ]
    if not mtb_q2.empty:
        print(f"\n=== M&T BANK Q2 2023 CHECK ===")
        for _, r in mtb_q2.iterrows():
            print(f"  {r['ratio_name']}: {r['absolute_change_bps']:+.0f}bps "
                  f"(num={r['numerator_effect_bps']:+.0f}, den={r['denominator_effect_bps']:+.0f})")
            if r['commentary']:
                print(f"  {r['commentary'][:300]}")


if __name__ == '__main__':
    compute_variances()
