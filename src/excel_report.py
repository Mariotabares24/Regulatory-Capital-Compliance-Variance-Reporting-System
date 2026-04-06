"""
Automated Excel Report Generator
Produces a multi-sheet regulatory capital adequacy workbook with conditional
formatting, embedded charts, trend tables, and variance commentary.
"""

import sys
import os
from datetime import datetime

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side, numbers,
)
from openpyxl.chart import LineChart, Reference
from openpyxl.chart.series import SeriesLabel
from openpyxl.chart.label import DataLabelList
from openpyxl.utils import get_column_letter
from sqlalchemy import create_engine, text

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from config.config import DATABASE_URL, REGULATORY_THRESHOLDS, GSIB_SURCHARGES, BANKS, EXCEL_REPORT

# ---------------------------------------------------------------------------
# Style constants
# ---------------------------------------------------------------------------
HEADER_FILL = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
ALT_ROW_FILL = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
THIN_BORDER = Border(
    left=Side(style='thin'), right=Side(style='thin'),
    top=Side(style='thin'), bottom=Side(style='thin'),
)

STATUS_FILLS = {
    'WELL_CAPITALIZED': PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid"),
    'ADEQUATE': PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid"),
    'NEAR_BREACH': PatternFill(start_color="FFC000", end_color="FFC000", fill_type="solid"),
    'BREACH': PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid"),
}
STATUS_FONTS = {
    'WELL_CAPITALIZED': Font(color="006100"),
    'ADEQUATE': Font(color="9C6500"),
    'NEAR_BREACH': Font(color="9C5700", bold=True),
    'BREACH': Font(color="9C0006", bold=True),
}

GREEN_FONT = Font(color="006100")
RED_FONT = Font(color="9C0006")

PCT_FMT = '0.00%'
BPS_FMT = '+0;-0;0'
DOLLAR_FMT = '#,##0'


def _apply_header_row(ws, row, max_col):
    for col in range(1, max_col + 1):
        cell = ws.cell(row=row, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        cell.border = THIN_BORDER


def _apply_data_borders(ws, start_row, end_row, max_col):
    for r in range(start_row, end_row + 1):
        for c in range(1, max_col + 1):
            cell = ws.cell(row=r, column=c)
            cell.border = THIN_BORDER
            if (r - start_row) % 2 == 1:
                if not cell.fill or cell.fill.start_color.index in (None, '00000000', 0):
                    cell.fill = ALT_ROW_FILL


def _auto_width(ws, max_col, min_width=10, max_width=35):
    for col in range(1, max_col + 1):
        letter = get_column_letter(col)
        max_len = min_width
        for row in ws.iter_rows(min_col=col, max_col=col, values_only=False):
            for cell in row:
                if cell.value:
                    max_len = max(max_len, min(len(str(cell.value)) + 2, max_width))
        ws.column_dimensions[letter].width = max_len


def _set_print_settings(ws, title="Regulatory Capital Adequacy Report"):
    ws.sheet_properties.pageSetUpPr = None
    ws.page_setup.orientation = 'landscape'
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.oddFooter.center.text = (
        f"{title} | Generated {datetime.now().strftime('%Y-%m-%d')} | "
        "Page &P of &N"
    )


# ---------------------------------------------------------------------------
# Sheet builders
# ---------------------------------------------------------------------------

def _build_cover(wb):
    ws = wb.active
    ws.title = "Cover"

    ws.merge_cells('A1:H1')
    cell = ws['A1']
    cell.value = "Regulatory Capital Adequacy Report"
    cell.font = Font(bold=True, size=20, color="1F4E79")
    cell.alignment = Alignment(horizontal='center')

    ws['A3'] = "Reporting Period:"
    ws['B3'] = "Q1 2021 - Q4 2023"
    ws['A4'] = "Date Generated:"
    ws['B4'] = datetime.now().strftime('%B %d, %Y')
    ws['A5'] = "Prepared by:"
    ws['B5'] = "Mario Tabares"
    ws['A3'].font = Font(bold=True)
    ws['A4'].font = Font(bold=True)
    ws['A5'].font = Font(bold=True)

    ws.merge_cells('A7:H7')
    ws['A7'] = "CONFIDENTIAL - For Internal Use Only"
    ws['A7'].font = Font(italic=True, color="FF0000", size=12)

    ws['A9'] = "Contents:"
    ws['A9'].font = Font(bold=True, size=12)
    ws['A10'] = "1. Portfolio Summary"
    ws['A11'] = "2-11. Individual Bank Reports (10 banks)"
    ws['A12'] = "12. Regulatory Thresholds Reference"

    ws.column_dimensions['A'].width = 20
    ws.column_dimensions['B'].width = 30
    _set_print_settings(ws)


def _build_portfolio_summary(wb, engine):
    ws = wb.create_sheet("Portfolio Summary")

    # --- Latest quarter data ---
    latest_q = pd.read_sql(
        "SELECT MAX(report_quarter) AS q FROM capital_ratios", engine
    ).iloc[0]['q']

    df = pd.read_sql(f"""
        SELECT b.bank_name, b.size_category,
               cr.cet1_ratio, cr.tier1_ratio, cr.total_capital_ratio,
               cr.leverage_ratio, cr.overall_status
        FROM capital_ratios cr
        JOIN banks b ON b.bank_id = cr.bank_id
        WHERE cr.report_quarter = '{latest_q}'
        ORDER BY
            CASE b.size_category
                WHEN 'G-SIB' THEN 1
                WHEN 'Large Regional' THEN 2
                WHEN 'Regional' THEN 3
                WHEN 'Community' THEN 4
            END, b.bank_name
    """, engine)

    # Title
    ws.merge_cells('A1:G1')
    ws['A1'] = f"Portfolio Capital Adequacy Summary - {latest_q}"
    ws['A1'].font = Font(bold=True, size=14, color="1F4E79")

    # Table 1: Current quarter ratios
    headers = ['Bank Name', 'Size Category', 'CET1 %', 'Tier 1 %',
               'Total Capital %', 'Leverage %', 'Overall Status']
    for c, h in enumerate(headers, 1):
        ws.cell(row=3, column=c, value=h)
    _apply_header_row(ws, 3, len(headers))

    for i, (_, row) in enumerate(df.iterrows()):
        r = 4 + i
        ws.cell(row=r, column=1, value=row['bank_name'])
        ws.cell(row=r, column=2, value=row['size_category'])
        ws.cell(row=r, column=3, value=float(row['cet1_ratio'])).number_format = PCT_FMT
        ws.cell(row=r, column=4, value=float(row['tier1_ratio'])).number_format = PCT_FMT
        ws.cell(row=r, column=5, value=float(row['total_capital_ratio'])).number_format = PCT_FMT
        ws.cell(row=r, column=6, value=float(row['leverage_ratio'])).number_format = PCT_FMT

        status = row['overall_status']
        status_cell = ws.cell(row=r, column=7, value=status)
        if status in STATUS_FILLS:
            status_cell.fill = STATUS_FILLS[status]
            status_cell.font = STATUS_FONTS[status]

    last_data_row = 3 + len(df)
    _apply_data_borders(ws, 4, last_data_row, len(headers))

    # Table 2: Aggregate statistics
    agg_row = last_data_row + 2
    ws.cell(row=agg_row, column=1, value="Aggregate Statistics").font = Font(bold=True, size=12, color="1F4E79")
    agg_row += 1
    avg_cet1 = df['cet1_ratio'].mean()
    ws.cell(row=agg_row, column=1, value="Portfolio Average CET1 Ratio:")
    ws.cell(row=agg_row, column=2, value=float(avg_cet1)).number_format = PCT_FMT
    agg_row += 1
    for status in ['WELL_CAPITALIZED', 'ADEQUATE', 'NEAR_BREACH', 'BREACH']:
        cnt = (df['overall_status'] == status).sum()
        label = status.replace('_', ' ').title()
        ws.cell(row=agg_row, column=1, value=f"Banks at {label}:")
        ws.cell(row=agg_row, column=2, value=f"{cnt}/10")
        agg_row += 1

    # Table 3: Significant variances this quarter
    var_df = pd.read_sql(f"""
        SELECT b.bank_name, vl.ratio_name,
               vl.value_prior, vl.value_current,
               vl.absolute_change_bps, vl.direction, vl.commentary
        FROM variance_log vl
        JOIN banks b ON b.bank_id = vl.bank_id
        WHERE vl.period_current = '{latest_q}'
          AND vl.comparison_type = 'QoQ'
          AND vl.is_significant = TRUE
        ORDER BY ABS(vl.absolute_change_bps) DESC
    """, engine)

    var_start = agg_row + 1
    ws.cell(row=var_start, column=1, value=f"Significant QoQ Variances - {latest_q}").font = Font(bold=True, size=12, color="1F4E79")
    var_start += 1

    var_headers = ['Bank Name', 'Ratio', 'Prior Quarter %', 'Current Quarter %',
                   'Change (bps)', 'Direction', 'Commentary']
    for c, h in enumerate(var_headers, 1):
        ws.cell(row=var_start, column=c, value=h)
    _apply_header_row(ws, var_start, len(var_headers))

    for i, (_, vrow) in enumerate(var_df.iterrows()):
        r = var_start + 1 + i
        ws.cell(row=r, column=1, value=vrow['bank_name'])
        ws.cell(row=r, column=2, value=vrow['ratio_name'])
        ws.cell(row=r, column=3, value=float(vrow['value_prior'])).number_format = PCT_FMT
        ws.cell(row=r, column=4, value=float(vrow['value_current'])).number_format = PCT_FMT

        bps_cell = ws.cell(row=r, column=5, value=float(vrow['absolute_change_bps']))
        bps_cell.number_format = BPS_FMT
        if vrow['absolute_change_bps'] < 0:
            bps_cell.font = RED_FONT
        elif vrow['absolute_change_bps'] > 0:
            bps_cell.font = GREEN_FONT

        ws.cell(row=r, column=6, value=vrow['direction'])
        ws.cell(row=r, column=7, value=str(vrow['commentary'])[:200] if vrow['commentary'] else "")

    if len(var_df) > 0:
        _apply_data_borders(ws, var_start + 1, var_start + len(var_df), len(var_headers))

    ws.freeze_panes = 'A4'
    ws.column_dimensions['A'].width = 25
    ws.column_dimensions['B'].width = 22
    ws.column_dimensions['G'].width = 60
    for c in 'CDEF':
        ws.column_dimensions[c].width = 16
    _set_print_settings(ws)


def _build_bank_sheet(wb, engine, bank_name, ticker):
    ws = wb.create_sheet(ticker)

    # Header
    ws.merge_cells('A1:F1')
    ws['A1'] = bank_name
    ws['A1'].font = Font(bold=True, size=16, color="1F4E79")

    meta = BANKS[bank_name]
    ws['A2'] = f"{meta['size_category']} | {ticker}"
    ws['A2'].font = Font(size=11, italic=True, color="666666")

    # --- 12-Quarter Trend Table ---
    trend_df = pd.read_sql(f"""
        SELECT cr.report_quarter,
               cr.cet1_ratio, cr.tier1_ratio,
               cr.total_capital_ratio, cr.leverage_ratio,
               cr.overall_status
        FROM capital_ratios cr
        JOIN banks b ON b.bank_id = cr.bank_id
        WHERE b.bank_name = '{bank_name}'
        ORDER BY cr.report_quarter
    """, engine)

    headers = ['Quarter', 'CET1 %', 'Tier 1 %', 'Total Capital %', 'Leverage %', 'Status']
    start_row = 4
    for c, h in enumerate(headers, 1):
        ws.cell(row=start_row, column=c, value=h)
    _apply_header_row(ws, start_row, len(headers))

    for i, (_, row) in enumerate(trend_df.iterrows()):
        r = start_row + 1 + i
        ws.cell(row=r, column=1, value=row['report_quarter'])
        ws.cell(row=r, column=2, value=float(row['cet1_ratio'])).number_format = PCT_FMT
        ws.cell(row=r, column=3, value=float(row['tier1_ratio'])).number_format = PCT_FMT
        ws.cell(row=r, column=4, value=float(row['total_capital_ratio'])).number_format = PCT_FMT
        ws.cell(row=r, column=5, value=float(row['leverage_ratio'])).number_format = PCT_FMT

        status = row['overall_status']
        sc = ws.cell(row=r, column=6, value=status)
        if status in STATUS_FILLS:
            sc.fill = STATUS_FILLS[status]
            sc.font = STATUS_FONTS[status]

        # Bold the latest quarter row
        if i == len(trend_df) - 1:
            for cc in range(1, 7):
                ws.cell(row=r, column=cc).font = Font(bold=True)

    trend_end = start_row + len(trend_df)
    _apply_data_borders(ws, start_row + 1, trend_end, len(headers))

    # --- Line Chart ---
    chart = LineChart()
    chart.title = f"{bank_name} - Capital Adequacy Ratios (Q1 2021 - Q4 2023)"
    chart.style = 10
    chart.y_axis.title = "Ratio"
    chart.x_axis.title = "Quarter"
    chart.y_axis.numFmt = '0.00%'
    chart.width = 28
    chart.height = 15

    cats = Reference(ws, min_col=1, min_row=start_row + 1, max_row=trend_end)
    for col_idx, label in [(2, 'CET1'), (3, 'Tier 1'), (4, 'Total Capital'), (5, 'Leverage')]:
        data = Reference(ws, min_col=col_idx, min_row=start_row, max_row=trend_end)
        chart.add_data(data, titles_from_data=True)

    chart.set_categories(cats)

    # Style the series
    colors = ['2E75B6', 'ED7D31', 'A5A5A5', 'FFC000']
    for i, s in enumerate(chart.series):
        s.graphicalProperties.line.width = 25000
        if i < len(colors):
            s.graphicalProperties.line.solidFill = colors[i]

    chart_row = trend_end + 2
    ws.add_chart(chart, f"A{chart_row}")

    # --- QoQ Variance History ---
    var_df = pd.read_sql(f"""
        SELECT vl.period_prior, vl.period_current, vl.ratio_name,
               vl.value_prior, vl.value_current,
               vl.absolute_change_bps, vl.direction,
               vl.numerator_effect_bps, vl.denominator_effect_bps,
               vl.commentary
        FROM variance_log vl
        JOIN banks b ON b.bank_id = vl.bank_id
        WHERE b.bank_name = '{bank_name}'
          AND vl.comparison_type = 'QoQ'
          AND vl.is_significant = TRUE
        ORDER BY vl.period_current, vl.ratio_name
    """, engine)

    var_start_row = chart_row + 18  # below chart
    ws.cell(row=var_start_row, column=1, value="QoQ Significant Variances").font = Font(bold=True, size=12, color="1F4E79")
    var_start_row += 1

    var_headers = ['Period', 'Ratio', 'Prior %', 'Current %', 'Change (bps)',
                   'Driver', 'Commentary']
    for c, h in enumerate(var_headers, 1):
        ws.cell(row=var_start_row, column=c, value=h)
    _apply_header_row(ws, var_start_row, len(var_headers))

    for i, (_, vrow) in enumerate(var_df.iterrows()):
        r = var_start_row + 1 + i
        ws.cell(row=r, column=1, value=f"{vrow['period_prior']} -> {vrow['period_current']}")
        ws.cell(row=r, column=2, value=vrow['ratio_name'])
        ws.cell(row=r, column=3, value=float(vrow['value_prior'])).number_format = PCT_FMT
        ws.cell(row=r, column=4, value=float(vrow['value_current'])).number_format = PCT_FMT

        bps_cell = ws.cell(row=r, column=5, value=float(vrow['absolute_change_bps']))
        bps_cell.number_format = BPS_FMT
        if vrow['absolute_change_bps'] < 0:
            bps_cell.font = RED_FONT
        else:
            bps_cell.font = GREEN_FONT

        # Driver: whichever effect is larger in absolute terms
        num_e = float(vrow['numerator_effect_bps'])
        den_e = float(vrow['denominator_effect_bps'])
        if abs(num_e) >= abs(den_e):
            driver = f"Capital ({num_e:+.0f}bps)"
        else:
            driver = f"RWA/Exposure ({den_e:+.0f}bps)"
        ws.cell(row=r, column=6, value=driver)
        ws.cell(row=r, column=7, value=str(vrow['commentary'])[:200] if vrow['commentary'] else "")

    if len(var_df) > 0:
        _apply_data_borders(ws, var_start_row + 1, var_start_row + len(var_df), len(var_headers))

    # --- YoY Comparison ---
    yoy_df = pd.read_sql(f"""
        SELECT vl.ratio_name, vl.period_current, vl.period_prior,
               vl.value_current, vl.value_prior, vl.absolute_change_bps
        FROM variance_log vl
        JOIN banks b ON b.bank_id = vl.bank_id
        WHERE b.bank_name = '{bank_name}'
          AND vl.comparison_type = 'YoY'
          AND vl.period_current = (SELECT MAX(report_quarter) FROM capital_ratios)
        ORDER BY vl.ratio_name
    """, engine)

    yoy_start = var_start_row + max(len(var_df), 0) + 3
    ws.cell(row=yoy_start, column=1, value="Year-over-Year Comparison (Latest Quarter)").font = Font(bold=True, size=12, color="1F4E79")
    yoy_start += 1

    yoy_headers = ['Ratio', 'Current Quarter', 'Year-Ago Quarter', 'Change (bps)']
    for c, h in enumerate(yoy_headers, 1):
        ws.cell(row=yoy_start, column=c, value=h)
    _apply_header_row(ws, yoy_start, len(yoy_headers))

    for i, (_, yrow) in enumerate(yoy_df.iterrows()):
        r = yoy_start + 1 + i
        ws.cell(row=r, column=1, value=yrow['ratio_name'])
        ws.cell(row=r, column=2, value=float(yrow['value_current'])).number_format = PCT_FMT
        ws.cell(row=r, column=3, value=float(yrow['value_prior'])).number_format = PCT_FMT

        bps_cell = ws.cell(row=r, column=4, value=float(yrow['absolute_change_bps']))
        bps_cell.number_format = BPS_FMT
        if yrow['absolute_change_bps'] < 0:
            bps_cell.font = RED_FONT
        else:
            bps_cell.font = GREEN_FONT

    if len(yoy_df) > 0:
        _apply_data_borders(ws, yoy_start + 1, yoy_start + len(yoy_df), len(yoy_headers))

    # Column widths
    ws.column_dimensions['A'].width = 22
    ws.column_dimensions['B'].width = 22
    ws.column_dimensions['G'].width = 55
    for c in 'CDEF':
        ws.column_dimensions[c].width = 16

    ws.freeze_panes = 'A5'
    _set_print_settings(ws, f"{bank_name} Capital Report")


def _build_thresholds_sheet(wb):
    ws = wb.create_sheet("Thresholds Reference")

    ws.merge_cells('A1:F1')
    ws['A1'] = "Basel III Regulatory Capital Thresholds"
    ws['A1'].font = Font(bold=True, size=14, color="1F4E79")

    headers = ['Ratio', 'Minimum', 'Conservation Buffer', 'Effective Minimum',
               'Well-Capitalized', 'G-SIB Surcharge Range']
    for c, h in enumerate(headers, 1):
        ws.cell(row=3, column=c, value=h)
    _apply_header_row(ws, 3, len(headers))

    data = [
        ('CET1 Ratio', 0.045, 0.025, 0.070, 0.065, '2.0% - 4.5%'),
        ('Tier 1 Ratio', 0.060, 0.025, 0.085, 0.080, '2.0% - 4.5%'),
        ('Total Capital Ratio', 0.080, 0.025, 0.105, 0.100, '2.0% - 4.5%'),
        ('Leverage Ratio', 0.040, None, None, 0.050, 'N/A'),
    ]

    for i, (name, minimum, buf, eff, wc, gsib) in enumerate(data):
        r = 4 + i
        ws.cell(row=r, column=1, value=name)
        ws.cell(row=r, column=2, value=minimum).number_format = PCT_FMT
        if buf is not None:
            ws.cell(row=r, column=3, value=buf).number_format = PCT_FMT
        else:
            ws.cell(row=r, column=3, value="N/A")
        if eff is not None:
            ws.cell(row=r, column=4, value=eff).number_format = PCT_FMT
        else:
            ws.cell(row=r, column=4, value="N/A")
        ws.cell(row=r, column=5, value=wc).number_format = PCT_FMT
        ws.cell(row=r, column=6, value=gsib)

    _apply_data_borders(ws, 4, 7, len(headers))

    # Footnotes
    fn_row = 10
    ws.cell(row=fn_row, column=1, value="Notes:").font = Font(bold=True)
    fn_row += 1
    notes = [
        "1. The Capital Conservation Buffer (2.5%) is added to the minimum to determine the effective minimum.",
        "2. Banks falling below the effective minimum face restrictions on capital distributions (dividends, buybacks).",
        "3. G-SIB surcharges are additional buffers required for Global Systemically Important Banks.",
        "4. G-SIB surcharges in this portfolio: JPMorgan Chase (4.5%), Bank of America (3.0%), "
        "Citigroup (3.0%), Wells Fargo (2.0%).",
        "5. The Leverage Ratio does not include a conservation buffer or G-SIB surcharge in the standard framework.",
        "",
        "Source: Basel III Framework, Basel Committee on Banking Supervision (BCBS), 2010.",
        "FDIC Prompt Corrective Action thresholds per 12 CFR Part 324.",
    ]
    for note in notes:
        ws.cell(row=fn_row, column=1, value=note).font = Font(size=10, italic=True, color="444444")
        fn_row += 1

    _auto_width(ws, len(headers), min_width=18)
    _set_print_settings(ws, "Thresholds Reference")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def generate_report(db_url=None, output_path=None):
    engine = create_engine(db_url or DATABASE_URL)
    output = output_path or EXCEL_REPORT

    wb = Workbook()

    print("Building Cover sheet...")
    _build_cover(wb)

    print("Building Portfolio Summary...")
    _build_portfolio_summary(wb, engine)

    # Individual bank sheets (sorted: G-SIBs first, then by size category)
    size_order = {'G-SIB': 1, 'Large Regional': 2, 'Regional': 3, 'Community': 4}
    sorted_banks = sorted(BANKS.items(), key=lambda x: (size_order[x[1]['size_category']], x[0]))

    for bank_name, meta in sorted_banks:
        ticker = meta['ticker']
        print(f"Building {bank_name} ({ticker}) sheet...")
        _build_bank_sheet(wb, engine, bank_name, ticker)

    print("Building Thresholds Reference sheet...")
    _build_thresholds_sheet(wb)

    # Save
    os.makedirs(os.path.dirname(output), exist_ok=True)
    wb.save(output)

    file_size = os.path.getsize(output) / 1024
    sheet_count = len(wb.sheetnames)
    print(f"\nReport generated: {output}")
    print(f"  Size: {file_size:.0f} KB")
    print(f"  Sheets: {sheet_count} ({', '.join(wb.sheetnames)})")


if __name__ == '__main__':
    generate_report()
