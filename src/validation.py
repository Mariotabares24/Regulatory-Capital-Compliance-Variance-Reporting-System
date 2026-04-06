"""
Data Validation & Governance Module
Runs 12 validation checks against the database and logs results to validation_checks.
"""

import sys
import os
from datetime import datetime

import pandas as pd
from sqlalchemy import create_engine, text

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from config.config import (
    DATABASE_URL, REGULATORY_THRESHOLDS, GSIB_SURCHARGES, NEAR_BREACH_BPS,
)


def run_validations(db_url=None):
    engine = create_engine(db_url or DATABASE_URL)

    # Clear previous validation results
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM validation_checks"))

    # Load data
    qf = pd.read_sql("SELECT * FROM quarterly_financials", engine)
    cr = pd.read_sql("SELECT * FROM capital_ratios", engine)
    vl = pd.read_sql("SELECT * FROM variance_log", engine)
    banks = pd.read_sql("SELECT * FROM banks", engine)

    results = []

    def log_check(name, check_type, passed, details, bank_id=None, quarter=None):
        results.append({
            'check_name': name,
            'check_type': check_type,
            'bank_id': bank_id,
            'report_quarter': quarter,
            'passed': passed,
            'details': details,
        })

    # -----------------------------------------------------------------------
    # Cross-foot checks
    # -----------------------------------------------------------------------

    # 1. tier1 = cet1 + additional_tier1
    tolerance = 1000
    qf['t1_diff'] = abs(qf['tier1_capital'] - (qf['cet1_capital'] + qf['additional_tier1_capital']))
    failures = qf[qf['t1_diff'] > tolerance]
    log_check(
        'tier1_equals_cet1_plus_at1', 'cross_foot',
        len(failures) == 0,
        f"Checked {len(qf)} rows. {len(failures)} failures (tolerance: ${tolerance:,})."
    )

    # 2. total_capital = tier1 + tier2
    qf['tc_diff'] = abs(qf['total_capital'] - (qf['tier1_capital'] + qf['tier2_capital']))
    failures = qf[qf['tc_diff'] > tolerance]
    log_check(
        'total_capital_equals_tier1_plus_tier2', 'cross_foot',
        len(failures) == 0,
        f"Checked {len(qf)} rows. {len(failures)} failures (tolerance: ${tolerance:,})."
    )

    # 3. Ratio recalculation
    merged = pd.merge(
        cr, qf[['bank_id', 'report_quarter', 'cet1_capital', 'tier1_capital',
                 'total_capital', 'risk_weighted_assets', 'total_leverage_exposure']],
        on=['bank_id', 'report_quarter']
    )
    ratio_tol = 0.0001
    recalc_failures = 0
    for _, row in merged.iterrows():
        rwa = float(row['risk_weighted_assets'])
        tle = float(row['total_leverage_exposure'])
        expected_cet1 = float(row['cet1_capital']) / rwa
        expected_t1 = float(row['tier1_capital']) / rwa
        expected_tc = float(row['total_capital']) / rwa
        expected_lev = float(row['tier1_capital']) / tle

        if (abs(float(row['cet1_ratio']) - expected_cet1) > ratio_tol or
            abs(float(row['tier1_ratio']) - expected_t1) > ratio_tol or
            abs(float(row['total_capital_ratio']) - expected_tc) > ratio_tol or
            abs(float(row['leverage_ratio']) - expected_lev) > ratio_tol):
            recalc_failures += 1

    log_check(
        'ratio_recalculation', 'cross_foot',
        recalc_failures == 0,
        f"Recalculated all 4 ratios for {len(merged)} rows. {recalc_failures} mismatches (tolerance: {ratio_tol})."
    )

    # -----------------------------------------------------------------------
    # Bounds checks
    # -----------------------------------------------------------------------

    # 4. Ratios between 0 and 1
    ratio_cols = ['cet1_ratio', 'tier1_ratio', 'total_capital_ratio', 'leverage_ratio']
    out_of_bounds = 0
    for col in ratio_cols:
        out_of_bounds += ((cr[col] < 0) | (cr[col] > 1)).sum()
    log_check(
        'ratios_between_0_and_1', 'bounds',
        out_of_bounds == 0,
        f"Checked {len(cr) * 4} ratio values. {out_of_bounds} out of [0, 1] range."
    )

    # 5. Positive assets
    neg_assets = (qf['total_assets'] <= 0).sum()
    log_check(
        'positive_assets', 'bounds',
        neg_assets == 0,
        f"Checked {len(qf)} rows. {neg_assets} with non-positive total_assets."
    )

    # 6. Positive RWA
    neg_rwa = (qf['risk_weighted_assets'] <= 0).sum()
    log_check(
        'positive_rwa', 'bounds',
        neg_rwa == 0,
        f"Checked {len(qf)} rows. {neg_rwa} with non-positive risk_weighted_assets."
    )

    # 7. RWA <= total_assets * 1.5
    rwa_excessive = (qf['risk_weighted_assets'] > qf['total_assets'] * 1.5).sum()
    log_check(
        'rwa_less_than_assets', 'bounds',
        rwa_excessive == 0,
        f"Checked {len(qf)} rows. {rwa_excessive} where RWA > 1.5x total assets."
    )

    # -----------------------------------------------------------------------
    # Completeness checks
    # -----------------------------------------------------------------------

    # 8. No missing quarters (each bank has exactly 12)
    qtr_counts = qf.groupby('bank_id').size()
    missing_qtrs = (qtr_counts != 12).sum()
    log_check(
        'no_missing_quarters', 'completeness',
        missing_qtrs == 0,
        f"Checked {len(qtr_counts)} banks. {missing_qtrs} banks with != 12 quarters. "
        f"Counts: {dict(qtr_counts)}."
    )

    # 9. No null ratios
    null_ratios = cr[ratio_cols].isnull().sum().sum()
    log_check(
        'no_null_ratios', 'completeness',
        null_ratios == 0,
        f"Checked {len(cr)} rows x {len(ratio_cols)} ratio columns. {null_ratios} nulls found."
    )

    # 10. No null financials
    fin_cols = ['total_assets', 'risk_weighted_assets', 'cet1_capital',
                'additional_tier1_capital', 'tier1_capital', 'tier2_capital',
                'total_capital', 'total_leverage_exposure', 'net_income',
                'loan_loss_provisions', 'retained_earnings']
    null_fins = qf[fin_cols].isnull().sum().sum()
    log_check(
        'no_null_financials', 'completeness',
        null_fins == 0,
        f"Checked {len(qf)} rows x {len(fin_cols)} columns. {null_fins} nulls found."
    )

    # -----------------------------------------------------------------------
    # Consistency checks
    # -----------------------------------------------------------------------

    # 11. Status matches threshold logic
    status_mismatches = 0
    merged_status = pd.merge(
        cr, banks[['bank_id', 'bank_name']], on='bank_id'
    )
    for _, row in merged_status.iterrows():
        bank = row['bank_name']
        surcharge = GSIB_SURCHARGES.get(bank, 0.0)

        for ratio_name, status_col in [
            ('cet1_ratio', 'cet1_status'),
            ('tier1_ratio', 'tier1_status'),
            ('total_capital_ratio', 'total_capital_status'),
            ('leverage_ratio', 'leverage_status'),
        ]:
            thresholds = REGULATORY_THRESHOLDS[ratio_name]
            ratio_val = float(row[ratio_name])
            well_cap = thresholds['well_capitalized']
            eff_min = thresholds.get('effective_minimum', thresholds['minimum'])
            absolute_min = thresholds['minimum']

            if ratio_name != 'leverage_ratio':
                well_cap += surcharge
                eff_min += surcharge

            near_breach_thresh = eff_min + (NEAR_BREACH_BPS / 10000)

            if ratio_val >= well_cap:
                expected = 'WELL_CAPITALIZED'
            elif ratio_val >= near_breach_thresh:
                expected = 'ADEQUATE'
            elif ratio_val >= absolute_min:
                expected = 'NEAR_BREACH'
            else:
                expected = 'BREACH'

            if row[status_col] != expected:
                status_mismatches += 1

    log_check(
        'status_matches_threshold', 'consistency',
        status_mismatches == 0,
        f"Checked {len(merged_status) * 4} status assignments. {status_mismatches} mismatches."
    )

    # 12. Variance direction matches sign
    dir_mismatches = 0
    bps_tol = 1.0  # 1 bps tolerance matches the engine's 0.0001 ratio threshold
    for _, row in vl.iterrows():
        bps = float(row['absolute_change_bps'])
        direction = row['direction']
        if bps > bps_tol and direction != 'UP':
            dir_mismatches += 1
        elif bps < -bps_tol and direction != 'DOWN':
            dir_mismatches += 1
        elif abs(bps) <= bps_tol and direction not in ('FLAT', 'UP', 'DOWN'):
            dir_mismatches += 1

    log_check(
        'variance_direction_matches', 'consistency',
        dir_mismatches == 0,
        f"Checked {len(vl)} variance records. {dir_mismatches} direction mismatches."
    )

    # -----------------------------------------------------------------------
    # Persist results
    # -----------------------------------------------------------------------
    results_df = pd.DataFrame(results)
    results_df.to_sql('validation_checks', engine, if_exists='append', index=False, method='multi')

    # -----------------------------------------------------------------------
    # Report
    # -----------------------------------------------------------------------
    total = len(results)
    passed = sum(r['passed'] for r in results)
    failed = total - passed

    print("=" * 55)
    print("  DATA VALIDATION REPORT")
    print("=" * 55)
    print(f"  Total checks run: {total}")
    print(f"  Passed: {passed}")
    print(f"  Failed: {failed}")
    print("-" * 55)

    for r in results:
        status = "PASS" if r['passed'] else "FAIL"
        icon = "[PASS]" if r['passed'] else "[FAIL]"
        print(f"  {icon} {r['check_name']}")
        print(f"         {r['details']}")

    print("-" * 55)
    print(f"  Validation completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 55)


if __name__ == '__main__':
    run_validations()
