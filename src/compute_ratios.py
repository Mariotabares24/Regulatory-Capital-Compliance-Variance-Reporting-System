"""
Capital Ratio Computation Engine
Computes Basel III capital adequacy ratios and compliance statuses for all bank-quarter pairs.
"""

import sys
import os
import pandas as pd
from sqlalchemy import create_engine, text

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from config.config import (
    DATABASE_URL, REGULATORY_THRESHOLDS, GSIB_SURCHARGES, NEAR_BREACH_BPS,
)

STATUS_SEVERITY = {
    'WELL_CAPITALIZED': 0,
    'ADEQUATE': 1,
    'NEAR_BREACH': 2,
    'BREACH': 3,
}


def classify_status(ratio_value, ratio_name, bank_name):
    """
    Determine the compliance status for a single ratio value.

    For G-SIBs, the well_capitalized and effective_minimum thresholds are
    raised by the bank's surcharge (applied to all risk-based ratios, not leverage).
    """
    thresholds = REGULATORY_THRESHOLDS[ratio_name]
    surcharge = GSIB_SURCHARGES.get(bank_name, 0.0)

    well_cap = thresholds['well_capitalized']
    eff_min = thresholds.get('effective_minimum', thresholds['minimum'])
    absolute_min = thresholds['minimum']

    # G-SIB surcharge applies to risk-based ratios (not leverage)
    if ratio_name != 'leverage_ratio':
        well_cap += surcharge
        eff_min += surcharge

    near_breach_threshold = eff_min + (NEAR_BREACH_BPS / 10000)

    if ratio_value >= well_cap:
        return 'WELL_CAPITALIZED'
    elif ratio_value >= near_breach_threshold:
        return 'ADEQUATE'
    elif ratio_value >= absolute_min:
        return 'NEAR_BREACH'
    else:
        return 'BREACH'


def compute_ratios(db_url=None):
    engine = create_engine(db_url or DATABASE_URL)

    # Load financials with bank metadata
    query = """
        SELECT qf.financial_id, qf.bank_id, qf.report_quarter,
               b.bank_name, b.is_gsib,
               qf.cet1_capital, qf.additional_tier1_capital,
               qf.tier1_capital, qf.tier2_capital, qf.total_capital,
               qf.risk_weighted_assets, qf.total_leverage_exposure
        FROM quarterly_financials qf
        JOIN banks b ON b.bank_id = qf.bank_id
        ORDER BY b.bank_name, qf.report_quarter
    """
    df = pd.read_sql(query, engine)
    print(f"Computing ratios for {len(df)} bank-quarter records...")

    results = []
    for _, row in df.iterrows():
        rwa = float(row['risk_weighted_assets'])
        tle = float(row['total_leverage_exposure'])
        bank = row['bank_name']

        cet1_ratio = float(row['cet1_capital']) / rwa
        tier1_ratio = float(row['tier1_capital']) / rwa
        total_capital_ratio = float(row['total_capital']) / rwa
        leverage_ratio = float(row['tier1_capital']) / tle

        cet1_status = classify_status(cet1_ratio, 'cet1_ratio', bank)
        tier1_status = classify_status(tier1_ratio, 'tier1_ratio', bank)
        tc_status = classify_status(total_capital_ratio, 'total_capital_ratio', bank)
        lev_status = classify_status(leverage_ratio, 'leverage_ratio', bank)

        statuses = [cet1_status, tier1_status, tc_status, lev_status]
        overall_status = max(statuses, key=lambda s: STATUS_SEVERITY[s])

        results.append({
            'bank_id': int(row['bank_id']),
            'report_quarter': row['report_quarter'],
            'cet1_ratio': round(cet1_ratio, 6),
            'tier1_ratio': round(tier1_ratio, 6),
            'total_capital_ratio': round(total_capital_ratio, 6),
            'leverage_ratio': round(leverage_ratio, 6),
            'cet1_status': cet1_status,
            'tier1_status': tier1_status,
            'total_capital_status': tc_status,
            'leverage_status': lev_status,
            'overall_status': overall_status,
        })

    results_df = pd.DataFrame(results)

    # Clear and insert
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM capital_ratios"))

    results_df.to_sql('capital_ratios', engine, if_exists='append', index=False, method='multi')
    print(f"Inserted {len(results_df)} rows into capital_ratios\n")

    # -----------------------------------------------------------------------
    # Verification output
    # -----------------------------------------------------------------------
    verify_query = """
        SELECT b.bank_name, cr.report_quarter,
               cr.cet1_ratio, cr.tier1_ratio, cr.total_capital_ratio,
               cr.leverage_ratio, cr.overall_status
        FROM capital_ratios cr
        JOIN banks b ON b.bank_id = cr.bank_id
        ORDER BY b.bank_name, cr.report_quarter
    """
    vdf = pd.read_sql(verify_query, engine)

    header = (f"{'Bank':<25} {'Quarter':<9} {'CET1%':>7} {'Tier1%':>7} "
              f"{'TotCap%':>8} {'Lev%':>7} {'Status':<18}")
    print(header)
    print("-" * len(header))

    alerts = []
    for _, r in vdf.iterrows():
        status = r['overall_status']
        flag = ''
        if status in ('NEAR_BREACH', 'BREACH'):
            flag = ' <<<'
            alerts.append(r)

        print(f"{r['bank_name']:<25} {r['report_quarter']:<9} "
              f"{r['cet1_ratio']*100:>6.2f}% {r['tier1_ratio']*100:>6.2f}% "
              f"{r['total_capital_ratio']*100:>7.2f}% {r['leverage_ratio']*100:>6.2f}% "
              f"{status:<18}{flag}")

    # Summary
    status_counts = vdf['overall_status'].value_counts()
    print(f"\n=== STATUS SUMMARY ===")
    for s in ['WELL_CAPITALIZED', 'ADEQUATE', 'NEAR_BREACH', 'BREACH']:
        print(f"  {s}: {status_counts.get(s, 0)} bank-quarter records")

    if alerts:
        print(f"\n=== ALERTS ({len(alerts)} records) ===")
        for _, a in pd.DataFrame(alerts).iterrows():
            print(f"  {a['bank_name']} {a['report_quarter']}: {a['overall_status']} "
                  f"(CET1={a['cet1_ratio']*100:.2f}%)")

    # Key scenario checks
    zions_q3 = vdf[(vdf['bank_name'] == 'Zions Bancorporation') &
                   (vdf['report_quarter'] == '2022-Q3')]
    if not zions_q3.empty:
        zs = zions_q3.iloc[0]['overall_status']
        print(f"\nZions Q3 2022 status: {zs} {'PASS' if zs == 'NEAR_BREACH' else 'FAIL - EXPECTED NEAR_BREACH'}")

    glacier = vdf[vdf['bank_name'] == 'Glacier Bancorp']
    all_wc = (glacier['overall_status'] == 'WELL_CAPITALIZED').all()
    print(f"Glacier all WELL_CAPITALIZED: {'PASS' if all_wc else 'FAIL'}")


if __name__ == '__main__':
    compute_ratios()
