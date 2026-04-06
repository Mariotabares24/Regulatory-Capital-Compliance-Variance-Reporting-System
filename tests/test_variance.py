"""
Tests for variance analysis engine.
Validates record counts, decomposition math, commentary, and key scenarios.
"""

import sys
import os
import pytest
import pandas as pd
from sqlalchemy import create_engine

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from config.config import DATABASE_URL

engine = create_engine(DATABASE_URL)


@pytest.fixture(scope="module")
def variance_log():
    return pd.read_sql("""
        SELECT vl.*, b.bank_name
        FROM variance_log vl
        JOIN banks b ON b.bank_id = vl.bank_id
    """, engine)


def test_variance_log_not_empty(variance_log):
    """variance_log should have records."""
    assert len(variance_log) > 0


def test_qoq_variances_all_ratios(variance_log):
    """QoQ variances should exist for all 4 ratio types."""
    qoq = variance_log[variance_log['comparison_type'] == 'QoQ']
    ratio_names = set(qoq['ratio_name'].unique())
    expected = {'cet1_ratio', 'tier1_ratio', 'total_capital_ratio', 'leverage_ratio'}
    assert expected.issubset(ratio_names)


def test_commentary_nonempty_for_significant(variance_log):
    """All significant variances should have non-empty commentary."""
    significant = variance_log[variance_log['is_significant'] == True]
    assert len(significant) > 0
    for _, row in significant.iterrows():
        assert row['commentary'] is not None and len(str(row['commentary'])) > 0


def test_decomposition_sums_to_total(variance_log):
    """Numerator + denominator effects should approximately equal total change (within 5bps)."""
    sig = variance_log[variance_log['is_significant'] == True].copy()
    sig['sum_effects'] = sig['numerator_effect_bps'] + sig['denominator_effect_bps']
    sig['diff'] = abs(sig['sum_effects'] - sig['absolute_change_bps'])
    # Tolerance of 5bps for rounding
    assert (sig['diff'] <= 5.0).all(), f"Max decomposition gap: {sig['diff'].max():.2f}bps"


def test_direction_matches_sign(variance_log):
    """Direction should match the sign of absolute_change_bps (with 1bps tolerance)."""
    for _, row in variance_log.iterrows():
        bps = float(row['absolute_change_bps'])
        direction = row['direction']
        if bps > 1.0:
            assert direction == 'UP', f"Expected UP for {bps}bps, got {direction}"
        elif bps < -1.0:
            assert direction == 'DOWN', f"Expected DOWN for {bps}bps, got {direction}"


def test_mtb_significant_variance_q2_2023(variance_log):
    """M&T Bank should have a significant CET1 or Tier 1 variance in Q2 2023."""
    mtb = variance_log[
        (variance_log['bank_name'] == 'M&T Bank') &
        (variance_log['period_current'] == '2023-Q2') &
        (variance_log['comparison_type'] == 'QoQ') &
        (variance_log['ratio_name'].isin(['cet1_ratio', 'tier1_ratio'])) &
        (variance_log['is_significant'] == True)
    ]
    assert len(mtb) > 0, "M&T Bank should have significant CET1 or Tier 1 variance in Q2 2023"
