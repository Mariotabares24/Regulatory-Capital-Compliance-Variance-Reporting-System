#!/bin/bash
echo "=== Regulatory Capital Reporting Pipeline ==="
echo ""

echo "Step 1: Creating database schema..."
PGPASSWORD="${DB_PASSWORD:-postgres}" psql -U "${DB_USER:-postgres}" -d capital_reporting_db -f sql/01_create_schema.sql
echo ""

echo "Step 2: Generating synthetic data..."
python src/generate_data.py
echo ""

echo "Step 3: Ingesting data..."
python src/ingest.py
echo ""

echo "Step 4: Computing capital ratios..."
python src/compute_ratios.py
echo ""

echo "Step 5: Running variance analysis..."
python src/variance_engine.py
echo ""

echo "Step 6: Running validation checks..."
python src/validation.py
echo ""

echo "Step 7: Generating Excel report..."
python src/excel_report.py
echo ""

echo "Step 8: Running tests..."
pytest tests/ -v
echo ""

echo "Step 9: Launching dashboard..."
echo "Dashboard will be available at http://localhost:8051"
python src/dashboard.py

echo "=== Pipeline complete ==="
