"""
Tests for capital ratio computation.
Validates row counts, ratio bounds, status logic, and key scenarios.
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
def capital_ratios():
    return pd.read_sql("""
        SELECT cr.*, b.bank_name, b.is_gsib
        FROM capital_ratios cr
        JOIN banks b ON b.bank_id = cr.bank_id
    """, engine)


def test_row_count(capital_ratios):
    """capital_ratios should have exactly 120 rows (10 banks x 12 quarters)."""
    assert len(capital_ratios) == 120


def test_cet1_ratio_bounds(capital_ratios):
    """All CET1 ratios should be between 0 and 0.25."""
    assert (capital_ratios['cet1_ratio'] >= 0).all()
    assert (capital_ratios['cet1_ratio'] <= 0.25).all()


def test_leverage_ratio_bounds(capital_ratios):
    """All leverage ratios should be between 0 and 0.20."""
    assert (capital_ratios['leverage_ratio'] >= 0).all()
    assert (capital_ratios['leverage_ratio'] <= 0.20).all()


def test_gsib_higher_effective_minimums(capital_ratios):
    """G-SIB banks with high ratios should still be WELL_CAPITALIZED
    (confirms surcharge logic doesn't incorrectly downgrade them)."""
    gsib = capital_ratios[capital_ratios['is_gsib'] == True]
    # All G-SIBs in our data should be WELL_CAPITALIZED
    assert (gsib['overall_status'] == 'WELL_CAPITALIZED').all()


def test_zions_has_near_breach(capital_ratios):
    """Zions Bancorporation should have at least one NEAR_BREACH quarter."""
    zions = capital_ratios[capital_ratios['bank_name'] == 'Zions Bancorporation']
    assert (zions['overall_status'] == 'NEAR_BREACH').any()


def test_glacier_always_well_capitalized(capital_ratios):
    """Glacier Bancorp should be WELL_CAPITALIZED in all 12 quarters."""
    glacier = capital_ratios[capital_ratios['bank_name'] == 'Glacier Bancorp']
    assert len(glacier) == 12
    assert (glacier['overall_status'] == 'WELL_CAPITALIZED').all()


def test_tier1_gte_cet1(capital_ratios):
    """Tier 1 ratio should be >= CET1 ratio for every row (Tier 1 includes CET1)."""
    assert (capital_ratios['tier1_ratio'] >= capital_ratios['cet1_ratio'] - 0.0001).all()


def test_total_capital_gte_tier1(capital_ratios):
    """Total Capital ratio should be >= Tier 1 ratio for every row."""
    assert (capital_ratios['total_capital_ratio'] >= capital_ratios['tier1_ratio'] - 0.0001).all()
