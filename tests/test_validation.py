"""
Tests for data validation checks.
Verifies all 12 checks exist and passed.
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
def validation_checks():
    return pd.read_sql("SELECT * FROM validation_checks", engine)


def test_validation_check_count(validation_checks):
    """validation_checks should have exactly 12 rows."""
    assert len(validation_checks) == 12


def test_all_checks_passed(validation_checks):
    """All validation checks should have passed = TRUE."""
    assert (validation_checks['passed'] == True).all()


def test_crossfoot_checks_passed(validation_checks):
    """All cross-foot checks should have passed."""
    crossfoot = validation_checks[validation_checks['check_type'] == 'cross_foot']
    assert len(crossfoot) == 3
    assert (crossfoot['passed'] == True).all()
