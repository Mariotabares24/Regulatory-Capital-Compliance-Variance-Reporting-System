"""
Synthetic Call Report Data Generator
Generates realistic FDIC Call Report data for 10 banks across 12 quarters (Q1 2021 – Q4 2023).
Uses Option C fallback as specified in the project requirements.
"""

import random
import csv
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from config.config import BANKS, DATA_RAW, RAW_CSV

random.seed(42)

# ---------------------------------------------------------------------------
# Bank base parameters (total_assets in $thousands)
# ---------------------------------------------------------------------------
BANK_PARAMS = {
    'JPMorgan Chase': {
        'base_assets': 3_400_000_000,    # ~$3.4T
        'rwa_density': (0.62, 0.68),
        'cet1_target': (0.120, 0.135),
        'asset_growth': (0.005, 0.025),
    },
    'Bank of America': {
        'base_assets': 2_500_000_000,    # ~$2.5T
        'rwa_density': (0.60, 0.67),
        'cet1_target': (0.110, 0.125),
        'asset_growth': (0.003, 0.022),
    },
    'Wells Fargo': {
        'base_assets': 1_900_000_000,    # ~$1.9T
        'rwa_density': (0.63, 0.70),
        'cet1_target': (0.105, 0.120),
        'asset_growth': (-0.005, 0.015),
    },
    'Citigroup': {
        'base_assets': 2_300_000_000,    # ~$2.3T
        'rwa_density': (0.62, 0.69),
        'cet1_target': (0.115, 0.130),
        'asset_growth': (0.002, 0.020),
    },
    'U.S. Bancorp': {
        'base_assets': 580_000_000,      # ~$580B
        'rwa_density': (0.65, 0.73),
        'cet1_target': (0.095, 0.110),
        'asset_growth': (0.005, 0.030),
    },
    'PNC Financial': {
        'base_assets': 540_000_000,      # ~$540B
        'rwa_density': (0.64, 0.72),
        'cet1_target': (0.095, 0.112),
        'asset_growth': (0.005, 0.028),
    },
    'Truist Financial': {
        'base_assets': 530_000_000,      # ~$530B
        'rwa_density': (0.66, 0.74),
        'cet1_target': (0.093, 0.108),
        'asset_growth': (0.003, 0.025),
    },
    'M&T Bank': {
        'base_assets': 200_000_000,      # ~$200B
        'rwa_density': (0.68, 0.76),
        'cet1_target': (0.100, 0.115),
        'asset_growth': (0.005, 0.030),
    },
    'Zions Bancorporation': {
        'base_assets': 80_000_000,       # ~$80B
        'rwa_density': (0.68, 0.78),
        'cet1_target': (0.095, 0.110),
        'asset_growth': (0.003, 0.025),
    },
    'Glacier Bancorp': {
        'base_assets': 18_000_000,       # ~$18B
        'rwa_density': (0.60, 0.68),
        'cet1_target': (0.125, 0.145),
        'asset_growth': (0.008, 0.035),
    },
}

QUARTERS = [
    ('2021-Q1', '2021-03-31'),
    ('2021-Q2', '2021-06-30'),
    ('2021-Q3', '2021-09-30'),
    ('2021-Q4', '2021-12-31'),
    ('2022-Q1', '2022-03-31'),
    ('2022-Q2', '2022-06-30'),
    ('2022-Q3', '2022-09-30'),
    ('2022-Q4', '2022-12-31'),
    ('2023-Q1', '2023-03-31'),
    ('2023-Q2', '2023-06-30'),
    ('2023-Q3', '2023-09-30'),
    ('2023-Q4', '2023-12-31'),
]


def generate_bank_data(bank_name, params):
    """Generate 12 quarters of financial data for a single bank."""
    rows = []
    total_assets = params['base_assets']
    rwa_lo, rwa_hi = params['rwa_density']
    cet1_lo, cet1_hi = params['cet1_target']
    grow_lo, grow_hi = params['asset_growth']
    retained_earnings = total_assets * random.uniform(0.06, 0.09)

    for qi, (quarter, report_date) in enumerate(QUARTERS):
        # --- Asset growth ---
        growth = random.uniform(grow_lo, grow_hi)

        # Special case: M&T Bank gets a large asset spike in Q2 2023 (acquisition)
        if bank_name == 'M&T Bank' and quarter == '2023-Q2':
            growth = 0.08  # 8% single-quarter jump

        total_assets = round(total_assets * (1 + growth))

        # --- RWA ---
        rwa_density = random.uniform(rwa_lo, rwa_hi)
        # M&T Bank: push RWA density high in Q2 2023 to drive ratio decline
        if bank_name == 'M&T Bank' and quarter == '2023-Q2':
            rwa_density = 0.82
        risk_weighted_assets = round(total_assets * rwa_density)

        # --- CET1 Capital ---
        cet1_ratio_target = random.uniform(cet1_lo, cet1_hi)

        # M&T Bank: force a lower CET1 target in Q2 2023 so the RWA surge
        # actually drives a ~60bps Tier 1 ratio decline
        if bank_name == 'M&T Bank':
            if quarter == '2023-Q1':
                cet1_ratio_target = 0.112
            elif quarter == '2023-Q2':
                cet1_ratio_target = 0.098  # lower target + high RWA density = ratio decline

        # Zions: engineer the near-breach in Q3 2022, then recovery
        if bank_name == 'Zions Bancorporation':
            if quarter == '2022-Q2':
                cet1_ratio_target = 0.082
            elif quarter == '2022-Q3':
                cet1_ratio_target = 0.075  # within 50bps of 7.0% effective min
            elif quarter == '2022-Q4':
                cet1_ratio_target = 0.083
            elif quarter == '2023-Q1':
                cet1_ratio_target = 0.088
            elif quarter in ('2023-Q2', '2023-Q3'):
                cet1_ratio_target = 0.091
            elif quarter == '2023-Q4':
                cet1_ratio_target = 0.095

        # Glacier: always high
        if bank_name == 'Glacier Bancorp':
            cet1_ratio_target = max(cet1_ratio_target, 0.130)

        cet1_capital = round(risk_weighted_assets * cet1_ratio_target)

        # --- Additional Tier 1 ---
        at1_factor = random.uniform(0.05, 0.15)
        additional_tier1_capital = round(cet1_capital * at1_factor)

        # --- Tier 1 ---
        tier1_capital = cet1_capital + additional_tier1_capital

        # --- Tier 2 ---
        t2_factor = random.uniform(0.10, 0.25)
        tier2_capital = round(tier1_capital * t2_factor)

        # --- Total Capital ---
        total_capital = tier1_capital + tier2_capital

        # --- Total Leverage Exposure ---
        leverage_factor = random.uniform(1.10, 1.30)
        total_leverage_exposure = round(total_assets * leverage_factor)

        # --- Net Income (quarterly) ---
        ni_factor = random.uniform(0.002, 0.005)
        net_income = round(total_assets * ni_factor)
        # M&T Bank lower income in Q2 2023 (integration costs)
        if bank_name == 'M&T Bank' and quarter == '2023-Q2':
            net_income = round(net_income * 0.6)

        # --- Loan Loss Provisions ---
        llp_factor = random.uniform(0.05, 0.20)
        loan_loss_provisions = round(net_income * llp_factor)

        # --- Retained Earnings (cumulative) ---
        retained_earnings = retained_earnings + net_income - loan_loss_provisions
        retained_earnings = round(retained_earnings)

        rows.append({
            'bank_name': bank_name,
            'report_quarter': quarter,
            'report_date': report_date,
            'total_assets': total_assets,
            'risk_weighted_assets': risk_weighted_assets,
            'cet1_capital': cet1_capital,
            'additional_tier1_capital': additional_tier1_capital,
            'tier1_capital': tier1_capital,
            'tier2_capital': tier2_capital,
            'total_capital': total_capital,
            'total_leverage_exposure': total_leverage_exposure,
            'net_income': net_income,
            'loan_loss_provisions': loan_loss_provisions,
            'retained_earnings': retained_earnings,
        })

    return rows


def main():
    DATA_RAW.mkdir(parents=True, exist_ok=True)

    all_rows = []
    for bank_name in BANK_PARAMS:
        all_rows.extend(generate_bank_data(bank_name, BANK_PARAMS[bank_name]))

    fieldnames = [
        'bank_name', 'report_quarter', 'report_date', 'total_assets',
        'risk_weighted_assets', 'cet1_capital', 'additional_tier1_capital',
        'tier1_capital', 'tier2_capital', 'total_capital',
        'total_leverage_exposure', 'net_income', 'loan_loss_provisions',
        'retained_earnings',
    ]

    with open(RAW_CSV, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_rows)

    print(f"Generated {len(all_rows)} rows for {len(BANK_PARAMS)} banks across {len(QUARTERS)} quarters")
    print(f"Output: {RAW_CSV}")

    # Quick sanity checks
    for row in all_rows:
        assert row['tier1_capital'] == row['cet1_capital'] + row['additional_tier1_capital'], \
            f"Tier1 cross-foot failed for {row['bank_name']} {row['report_quarter']}"
        assert row['total_capital'] == row['tier1_capital'] + row['tier2_capital'], \
            f"Total capital cross-foot failed for {row['bank_name']} {row['report_quarter']}"
    print("All cross-foot checks passed.")


if __name__ == '__main__':
    main()
