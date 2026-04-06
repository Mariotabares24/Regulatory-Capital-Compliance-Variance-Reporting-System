"""
Regulatory Capital Reporting System — Configuration
Basel III regulatory thresholds, database connection, and file paths.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Basel III Minimum Capital Requirements
# ---------------------------------------------------------------------------
REGULATORY_THRESHOLDS = {
    'cet1_ratio': {
        'minimum': 0.045,
        'conservation_buffer': 0.025,
        'effective_minimum': 0.070,
        'well_capitalized': 0.065,
    },
    'tier1_ratio': {
        'minimum': 0.060,
        'conservation_buffer': 0.025,
        'effective_minimum': 0.085,
        'well_capitalized': 0.080,
    },
    'total_capital_ratio': {
        'minimum': 0.080,
        'conservation_buffer': 0.025,
        'effective_minimum': 0.105,
        'well_capitalized': 0.100,
    },
    'leverage_ratio': {
        'minimum': 0.040,
        'well_capitalized': 0.050,
    },
}

# G-SIB Surcharges (additional buffer for systemically important banks)
GSIB_SURCHARGES = {
    'JPMorgan Chase': 0.045,
    'Bank of America': 0.030,
    'Wells Fargo': 0.020,
    'Citigroup': 0.030,
}

# Breach proximity threshold (flag banks within this many bps of minimum)
NEAR_BREACH_BPS = 50  # 50 basis points = 0.50%

# Variance significance threshold
SIGNIFICANT_VARIANCE_BPS = 10  # Changes >= 10bps are flagged

# ---------------------------------------------------------------------------
# Bank Metadata
# ---------------------------------------------------------------------------
BANKS = {
    'JPMorgan Chase': {'size_category': 'G-SIB', 'ticker': 'JPM'},
    'Bank of America': {'size_category': 'G-SIB', 'ticker': 'BAC'},
    'Wells Fargo': {'size_category': 'G-SIB', 'ticker': 'WFC'},
    'Citigroup': {'size_category': 'G-SIB', 'ticker': 'C'},
    'U.S. Bancorp': {'size_category': 'Large Regional', 'ticker': 'USB'},
    'PNC Financial': {'size_category': 'Large Regional', 'ticker': 'PNC'},
    'Truist Financial': {'size_category': 'Large Regional', 'ticker': 'TFC'},
    'M&T Bank': {'size_category': 'Regional', 'ticker': 'MTB'},
    'Zions Bancorporation': {'size_category': 'Regional', 'ticker': 'ZION'},
    'Glacier Bancorp': {'size_category': 'Community', 'ticker': 'GBCI'},
}

# ---------------------------------------------------------------------------
# Database Connection
# ---------------------------------------------------------------------------
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '5432')
DB_NAME = os.getenv('DB_NAME', 'capital_reporting_db')
DB_USER = os.getenv('DB_USER', 'postgres')
DB_PASSWORD = os.getenv('DB_PASSWORD', 'postgres')

DATABASE_URL = f'postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}'

# ---------------------------------------------------------------------------
# File Paths
# ---------------------------------------------------------------------------
import pathlib

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_RAW = PROJECT_ROOT / 'data' / 'raw'
DATA_PROCESSED = PROJECT_ROOT / 'data' / 'processed'
DATA_EXPORTS = PROJECT_ROOT / 'data' / 'exports'
REPORTS_DIR = PROJECT_ROOT / 'reports'
RAW_CSV = DATA_RAW / 'call_report_data.csv'
EXCEL_REPORT = REPORTS_DIR / 'capital_adequacy_report.xlsx'
