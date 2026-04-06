"""
Data Ingestion Module
Reads the raw Call Report CSV and loads it into PostgreSQL quarterly_financials table.
"""

import sys
import os
import pandas as pd
from sqlalchemy import create_engine, text

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from config.config import DATABASE_URL, RAW_CSV


def get_bank_id_map(engine):
    """Return a dict mapping bank_name -> bank_id from the banks table."""
    with engine.connect() as conn:
        result = conn.execute(text("SELECT bank_id, bank_name FROM banks"))
        return {row[1]: row[0] for row in result}


def ingest(csv_path=None, db_url=None):
    csv_path = csv_path or RAW_CSV
    db_url = db_url or DATABASE_URL
    engine = create_engine(db_url)

    # Read CSV
    df = pd.read_csv(csv_path)
    print(f"Read {len(df)} rows from {csv_path}")

    # Map bank names to IDs
    bank_map = get_bank_id_map(engine)
    df['bank_id'] = df['bank_name'].map(bank_map)

    missing = df[df['bank_id'].isna()]['bank_name'].unique()
    if len(missing) > 0:
        raise ValueError(f"Banks not found in database: {missing}")

    df['bank_id'] = df['bank_id'].astype(int)

    # Clear existing data for idempotent re-runs
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM quarterly_financials"))

    # Prepare columns for insert
    insert_cols = [
        'bank_id', 'report_quarter', 'report_date', 'total_assets',
        'risk_weighted_assets', 'cet1_capital', 'additional_tier1_capital',
        'tier1_capital', 'tier2_capital', 'total_capital',
        'total_leverage_exposure', 'net_income', 'loan_loss_provisions',
        'retained_earnings',
    ]

    df[insert_cols].to_sql(
        'quarterly_financials',
        engine,
        if_exists='append',
        index=False,
        method='multi',
    )

    print(f"Loaded {len(df)} rows into quarterly_financials")

    # Verification summary
    with engine.connect() as conn:
        result = conn.execute(text("""
            SELECT b.bank_name,
                   COUNT(*) AS quarters,
                   MIN(qf.total_assets) AS min_assets,
                   MAX(qf.total_assets) AS max_assets
            FROM quarterly_financials qf
            JOIN banks b ON b.bank_id = qf.bank_id
            GROUP BY b.bank_name
            ORDER BY MAX(qf.total_assets) DESC
        """))
        rows = result.fetchall()

    print(f"\n{'Bank Name':<25} {'Quarters':>8} {'Min Assets ($K)':>18} {'Max Assets ($K)':>18}")
    print("-" * 72)
    for r in rows:
        print(f"{r[0]:<25} {r[1]:>8} {r[2]:>18,.0f} {r[3]:>18,.0f}")

    total_rows = sum(r[1] for r in rows)
    total_banks = len(rows)
    print(f"\nTotal: {total_banks} banks x {total_rows // total_banks} quarters = {total_rows} rows")


if __name__ == '__main__':
    ingest()
