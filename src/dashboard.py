"""
Regulatory Capital & Compliance Monitoring Dashboard
Plotly Dash application with two pages:
  Page 1 — Portfolio Compliance Overview
  Page 2 — Bank Deep Dive
"""

import sys
import os

import pandas as pd
import plotly.graph_objects as go
from dash import Dash, html, dcc, dash_table, callback, Input, Output
import dash_bootstrap_components as dbc
from sqlalchemy import create_engine

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from config.config import (
    DATABASE_URL, REGULATORY_THRESHOLDS, GSIB_SURCHARGES, BANKS,
)

# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------
engine = create_engine(DATABASE_URL)

banks_df = pd.read_sql("SELECT * FROM banks ORDER BY bank_id", engine)
cr_df = pd.read_sql("""
    SELECT cr.*, b.bank_name, b.size_category, b.ticker, b.is_gsib
    FROM capital_ratios cr
    JOIN banks b ON b.bank_id = cr.bank_id
    ORDER BY b.bank_name, cr.report_quarter
""", engine)
qf_df = pd.read_sql("""
    SELECT qf.*, b.bank_name
    FROM quarterly_financials qf
    JOIN banks b ON b.bank_id = qf.bank_id
    ORDER BY b.bank_name, qf.report_quarter
""", engine)
vl_df = pd.read_sql("""
    SELECT vl.*, b.bank_name
    FROM variance_log vl
    JOIN banks b ON b.bank_id = vl.bank_id
    ORDER BY b.bank_name, vl.period_current
""", engine)

LATEST_Q = cr_df['report_quarter'].max()
latest_cr = cr_df[cr_df['report_quarter'] == LATEST_Q].copy()

RATIO_LABELS = {
    'cet1_ratio': 'CET1 Ratio',
    'tier1_ratio': 'Tier 1 Ratio',
    'total_capital_ratio': 'Total Capital Ratio',
    'leverage_ratio': 'Leverage Ratio',
}

STATUS_COLORS = {
    'WELL_CAPITALIZED': '#28a745',
    'ADEQUATE': '#ffc107',
    'NEAR_BREACH': '#fd7e14',
    'BREACH': '#dc3545',
}

RATIO_COLORS = {
    'cet1_ratio': '#2E75B6',
    'tier1_ratio': '#ED7D31',
    'total_capital_ratio': '#A5A5A5',
    'leverage_ratio': '#FFC000',
}

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------
app = Dash(
    __name__,
    external_stylesheets=[dbc.themes.FLATLY],
    suppress_callback_exceptions=True,
    title="Capital Adequacy Monitor",
)

# ---------------------------------------------------------------------------
# Page 1 — Portfolio Overview
# ---------------------------------------------------------------------------

def make_summary_cards():
    counts = latest_cr['overall_status'].value_counts()
    cards = [
        ("Banks Monitored", 10, "#1F4E79"),
        ("Well Capitalized", int(counts.get('WELL_CAPITALIZED', 0)), "#28a745"),
        ("Adequate", int(counts.get('ADEQUATE', 0)), "#ffc107"),
        ("Near Breach", int(counts.get('NEAR_BREACH', 0)), "#fd7e14"),
        ("In Breach", int(counts.get('BREACH', 0)), "#dc3545"),
    ]
    return dbc.Row([
        dbc.Col(dbc.Card(dbc.CardBody([
            html.H6(label, className="text-white mb-1",
                     style={"fontSize": "0.85rem"}),
            html.H2(str(val), className="text-white mb-0"),
        ]), style={"backgroundColor": color}, className="shadow-sm"), width=True)
        for label, val, color in cards
    ], className="g-3 mb-4")


def make_ratio_table():
    tbl = latest_cr[['bank_name', 'size_category', 'cet1_ratio', 'tier1_ratio',
                      'total_capital_ratio', 'leverage_ratio', 'overall_status']].copy()
    for col in ['cet1_ratio', 'tier1_ratio', 'total_capital_ratio', 'leverage_ratio']:
        tbl[col] = (tbl[col] * 100).round(2)
    tbl = tbl.rename(columns={
        'bank_name': 'Bank', 'size_category': 'Category',
        'cet1_ratio': 'CET1 %', 'tier1_ratio': 'Tier 1 %',
        'total_capital_ratio': 'Total Cap %', 'leverage_ratio': 'Leverage %',
        'overall_status': 'Status',
    })

    style_data_conditional = []
    for status, color in STATUS_COLORS.items():
        style_data_conditional.append({
            'if': {'filter_query': f'{{Status}} = "{status}"', 'column_id': 'Status'},
            'backgroundColor': color,
            'color': 'white' if status != 'ADEQUATE' else '#333',
            'fontWeight': 'bold',
        })

    return dash_table.DataTable(
        data=tbl.to_dict('records'),
        columns=[{'name': c, 'id': c} for c in tbl.columns],
        sort_action='native',
        style_header={
            'backgroundColor': '#1F4E79', 'color': 'white',
            'fontWeight': 'bold', 'textAlign': 'center',
        },
        style_cell={'textAlign': 'center', 'padding': '8px', 'fontSize': '0.9rem'},
        style_data_conditional=style_data_conditional,
        page_size=12,
    )


def make_grouped_bar():
    fig = go.Figure()
    for ratio_key, label in RATIO_LABELS.items():
        fig.add_trace(go.Bar(
            name=label,
            x=latest_cr['bank_name'],
            y=latest_cr[ratio_key] * 100,
            marker_color=RATIO_COLORS[ratio_key],
        ))

    # Threshold lines
    thresholds_to_draw = [
        ('CET1 Eff. Min (7.0%)', REGULATORY_THRESHOLDS['cet1_ratio']['effective_minimum'] * 100, 'red'),
        ('Tier 1 Eff. Min (8.5%)', REGULATORY_THRESHOLDS['tier1_ratio']['effective_minimum'] * 100, 'darkorange'),
        ('Total Cap Eff. Min (10.5%)', REGULATORY_THRESHOLDS['total_capital_ratio']['effective_minimum'] * 100, 'gray'),
    ]
    for label, val, color in thresholds_to_draw:
        fig.add_hline(y=val, line_dash="dash", line_color=color,
                      annotation_text=label, annotation_position="top left",
                      annotation_font_size=10)

    fig.update_layout(
        barmode='group',
        title=f"Capital Ratios by Bank — {LATEST_Q}",
        yaxis_title="Ratio (%)", xaxis_title="",
        template='plotly_white', height=450,
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='center', x=0.5),
        margin=dict(l=50, r=30, t=80, b=80),
    )
    return fig


page1 = dbc.Container([
    make_summary_cards(),

    dbc.Card(dbc.CardBody([
        html.H5(f"Capital Ratio Matrix — {LATEST_Q}", className="mb-3"),
        make_ratio_table(),
    ]), className="shadow-sm mb-4"),

    dbc.Card(dbc.CardBody([
        dcc.Graph(figure=make_grouped_bar(), id='grouped-bar'),
    ]), className="shadow-sm mb-4"),

    dbc.Card(dbc.CardBody([
        html.H5("Historical Trend — All Banks", className="mb-3"),
        dcc.Dropdown(
            id='trend-ratio-select',
            options=[{'label': v, 'value': k} for k, v in RATIO_LABELS.items()],
            value='cet1_ratio',
            clearable=False, className="mb-3", style={"maxWidth": "300px"},
        ),
        dcc.Loading(dcc.Graph(id='trend-all-banks')),
    ]), className="shadow-sm mb-4"),
], fluid=True)


# ---------------------------------------------------------------------------
# Page 2 — Bank Deep Dive
# ---------------------------------------------------------------------------

bank_options = [{'label': r['bank_name'], 'value': r['bank_name']}
                for _, r in banks_df.iterrows()]

page2 = dbc.Container([
    dbc.Row([
        dbc.Col([
            html.Label("Select Bank", className="fw-bold"),
            dcc.Dropdown(
                id='bank-select', options=bank_options,
                value=banks_df.iloc[0]['bank_name'], clearable=False,
            ),
        ], width=4),
    ], className="mb-4"),

    html.Div(id='bank-info-card'),
    html.Div(id='bank-kri-cards'),
    dbc.Card(dbc.CardBody([
        html.H5("12-Quarter Ratio Trend", className="mb-2"),
        dcc.Loading(dcc.Graph(id='bank-trend-chart')),
    ]), className="shadow-sm mb-4"),
    dbc.Card(dbc.CardBody([
        html.H5("QoQ CET1 Variance Waterfall — Latest Quarter", className="mb-2"),
        dcc.Loading(dcc.Graph(id='bank-waterfall')),
    ]), className="shadow-sm mb-4"),
    dbc.Card(dbc.CardBody([
        html.H5("Variance Commentary", className="mb-2"),
        html.Div(id='bank-commentary'),
    ]), className="shadow-sm mb-4"),
    dbc.Card(dbc.CardBody([
        html.H5("Historical QoQ Variances", className="mb-2"),
        html.Div(id='bank-variance-table'),
    ]), className="shadow-sm mb-4"),
], fluid=True)


# ---------------------------------------------------------------------------
# Layout with tabs
# ---------------------------------------------------------------------------

app.layout = dbc.Container([
    dbc.Navbar(
        dbc.Container([
            dbc.NavbarBrand([
                html.Span("Regulatory Capital & Compliance Monitor",
                           className="fw-bold"),
            ]),
            dbc.NavbarToggler(id="navbar-toggler"),
            html.Span(f"Basel III Capital Adequacy Dashboard — 10-Bank Portfolio  |  Last updated: {LATEST_Q}",
                       className="text-light", style={"fontSize": "0.85rem"}),
        ], fluid=True),
        color="dark", dark=True, className="mb-4",
    ),

    dbc.Tabs([
        dbc.Tab(page1, label="Portfolio Overview", tab_id="tab-portfolio"),
        dbc.Tab(page2, label="Bank Deep Dive", tab_id="tab-bank"),
    ], id="tabs", active_tab="tab-portfolio"),
], fluid=True)


# ---------------------------------------------------------------------------
# Callbacks — Page 1
# ---------------------------------------------------------------------------

@callback(
    Output('trend-all-banks', 'figure'),
    Input('trend-ratio-select', 'value'),
)
def update_all_banks_trend(ratio_key):
    fig = go.Figure()
    label = RATIO_LABELS[ratio_key]

    for bank_name in cr_df['bank_name'].unique():
        bdf = cr_df[cr_df['bank_name'] == bank_name].sort_values('report_quarter')
        fig.add_trace(go.Scatter(
            x=bdf['report_quarter'], y=bdf[ratio_key] * 100,
            mode='lines+markers', name=bank_name,
            line=dict(width=2), marker=dict(size=5),
        ))

    # Threshold line
    if ratio_key in REGULATORY_THRESHOLDS:
        eff_min = REGULATORY_THRESHOLDS[ratio_key].get('effective_minimum',
                    REGULATORY_THRESHOLDS[ratio_key]['minimum'])
        fig.add_hline(y=eff_min * 100, line_dash="dash", line_color="red",
                      annotation_text=f"Effective Minimum ({eff_min*100:.1f}%)",
                      annotation_position="top left")

    fig.update_layout(
        title=f"{label} — All Banks (Q1 2021 – Q4 2023)",
        yaxis_title=f"{label} (%)", xaxis_title="Quarter",
        template='plotly_white', height=500,
        legend=dict(orientation='h', yanchor='bottom', y=-0.35, xanchor='center', x=0.5),
        margin=dict(l=50, r=30, t=60, b=100),
        hovermode='x unified',
    )
    return fig


# ---------------------------------------------------------------------------
# Callbacks — Page 2
# ---------------------------------------------------------------------------

@callback(
    Output('bank-info-card', 'children'),
    Output('bank-kri-cards', 'children'),
    Output('bank-trend-chart', 'figure'),
    Output('bank-waterfall', 'figure'),
    Output('bank-commentary', 'children'),
    Output('bank-variance-table', 'children'),
    Input('bank-select', 'value'),
)
def update_bank_deep_dive(bank_name):
    meta = BANKS[bank_name]
    bk = banks_df[banks_df['bank_name'] == bank_name].iloc[0]
    b_cr = cr_df[cr_df['bank_name'] == bank_name].sort_values('report_quarter')
    b_vl = vl_df[(vl_df['bank_name'] == bank_name) & (vl_df['comparison_type'] == 'QoQ')]
    latest = b_cr[b_cr['report_quarter'] == LATEST_Q].iloc[0]

    # --- Info card ---
    status = latest['overall_status']
    badge_color = STATUS_COLORS.get(status, '#666')
    info_card = dbc.Card(dbc.CardBody(dbc.Row([
        dbc.Col([
            html.H4(bank_name, className="mb-1"),
            html.Span(f"{meta['size_category']}  |  {meta['ticker']}",
                       style={"color": "#666"}),
        ]),
        dbc.Col(
            dbc.Badge(status.replace('_', ' '), color="", className="fs-6 px-3 py-2",
                      style={"backgroundColor": badge_color, "color": "white"}),
            width="auto", className="d-flex align-items-center",
        ),
    ])), className="shadow-sm mb-4")

    # --- KRI Cards ---
    kri_cards = []
    for ratio_key, label in RATIO_LABELS.items():
        current_val = float(latest[ratio_key]) * 100
        # QoQ change
        qoq = b_vl[(b_vl['ratio_name'] == ratio_key) &
                    (b_vl['period_current'] == LATEST_Q)]
        if not qoq.empty:
            chg_bps = float(qoq.iloc[0]['absolute_change_bps'])
            arrow = "▲" if chg_bps > 0 else ("▼" if chg_bps < 0 else "—")
            chg_color = "#28a745" if chg_bps > 0 else ("#dc3545" if chg_bps < 0 else "#666")
            chg_text = f"{arrow} {abs(chg_bps):.0f} bps QoQ"
        else:
            chg_text = ""
            chg_color = "#666"

        # Status for this ratio
        status_col = ratio_key.replace('_ratio', '_status')
        if ratio_key == 'total_capital_ratio':
            status_col = 'total_capital_status'
        r_status = latest[status_col]
        r_badge_color = STATUS_COLORS.get(r_status, '#666')

        kri_cards.append(dbc.Col(
            dbc.Card(
                dbc.CardBody([
                    html.H6(label, className="text-muted mb-1", style={"fontSize": "0.8rem"}),
                    html.H3(f"{current_val:.2f}%", className="mb-1"),
                    html.Span(chg_text, style={"color": chg_color, "fontSize": "0.85rem"}),
                    html.Br(),
                    dbc.Badge(r_status.replace('_', ' '), className="mt-1",
                              style={"backgroundColor": r_badge_color, "color": "white"}),
                ], className="text-center"),
                className="shadow-sm",
            ),
            width=3,
        ))

    kri_row = dbc.Row(kri_cards, className="g-3 mb-4")

    # --- Trend chart ---
    trend_fig = go.Figure()
    surcharge = GSIB_SURCHARGES.get(bank_name, 0.0)

    for ratio_key, label in RATIO_LABELS.items():
        trend_fig.add_trace(go.Scatter(
            x=b_cr['report_quarter'], y=b_cr[ratio_key] * 100,
            mode='lines+markers', name=label,
            line=dict(width=2.5, color=RATIO_COLORS[ratio_key]),
            marker=dict(size=6),
        ))

    # Threshold lines
    for ratio_key, label in RATIO_LABELS.items():
        thresholds = REGULATORY_THRESHOLDS[ratio_key]
        eff_min = thresholds.get('effective_minimum', thresholds['minimum'])
        if ratio_key != 'leverage_ratio':
            eff_min += surcharge
        trend_fig.add_hline(
            y=eff_min * 100, line_dash="dot",
            line_color=RATIO_COLORS[ratio_key],
            annotation_text=f"{RATIO_LABELS[ratio_key]} Min ({eff_min*100:.1f}%)",
            annotation_position="top left",
            annotation_font_size=9, annotation_font_color=RATIO_COLORS[ratio_key],
            opacity=0.5,
        )

    trend_fig.update_layout(
        title=f"{bank_name} — Capital Adequacy Ratios (Q1 2021 – Q4 2023)",
        yaxis_title="Ratio (%)", xaxis_title="Quarter",
        template='plotly_white', height=450,
        legend=dict(orientation='h', yanchor='bottom', y=-0.25, xanchor='center', x=0.5),
        margin=dict(l=50, r=30, t=60, b=80),
    )

    # --- Waterfall chart ---
    cet1_qoq = b_vl[(b_vl['ratio_name'] == 'cet1_ratio') &
                     (b_vl['period_current'] == LATEST_Q)]

    if not cet1_qoq.empty:
        row = cet1_qoq.iloc[0]
        prior_val = float(row['value_prior']) * 100
        num_eff = float(row['numerator_effect_bps']) / 100  # convert bps to pct points
        den_eff = float(row['denominator_effect_bps']) / 100
        current_val = float(row['value_current']) * 100

        waterfall_fig = go.Figure(go.Waterfall(
            name="CET1 Decomposition",
            orientation="v",
            measure=["absolute", "relative", "relative", "total"],
            x=[f"Prior Quarter<br>({row['period_prior']})",
               "Capital Effect", "RWA Effect",
               f"Current Quarter<br>({row['period_current']})"],
            y=[prior_val, num_eff, den_eff, current_val],
            text=[f"{prior_val:.2f}%", f"{num_eff:+.2f}%",
                  f"{den_eff:+.2f}%", f"{current_val:.2f}%"],
            textposition="outside",
            connector={"line": {"color": "#ccc"}},
            increasing={"marker": {"color": "#28a745"}},
            decreasing={"marker": {"color": "#dc3545"}},
            totals={"marker": {"color": "#1F4E79"}},
        ))
        waterfall_fig.update_layout(
            title=f"CET1 Ratio QoQ Variance Decomposition — {LATEST_Q}",
            yaxis_title="CET1 Ratio (%)", template='plotly_white', height=400,
            margin=dict(l=50, r=30, t=60, b=50),
            showlegend=False,
        )
    else:
        waterfall_fig = go.Figure()
        waterfall_fig.update_layout(
            title="No QoQ data available for waterfall",
            template='plotly_white', height=300,
        )

    # --- Commentary panel ---
    sig_vl = b_vl[(b_vl['period_current'] == LATEST_Q) & (b_vl['is_significant'] == True)]
    if not sig_vl.empty:
        commentary_items = []
        for _, vrow in sig_vl.iterrows():
            if vrow['commentary']:
                commentary_items.append(
                    dbc.Alert(
                        [html.Strong(f"{RATIO_LABELS.get(vrow['ratio_name'], vrow['ratio_name'])}: "),
                         str(vrow['commentary'])],
                        color="info" if vrow['direction'] == 'UP' else "warning",
                        className="mb-2",
                    )
                )
        commentary_div = html.Div(commentary_items) if commentary_items else html.P("No significant variances.", className="text-muted")
    else:
        commentary_div = html.P("No significant variances this quarter.", className="text-muted")

    # --- Variance table ---
    var_tbl = b_vl[b_vl['is_significant'] == True][
        ['period_current', 'ratio_name', 'absolute_change_bps', 'direction', 'commentary']
    ].copy()
    var_tbl['absolute_change_bps'] = var_tbl['absolute_change_bps'].round(0).astype(int)
    var_tbl['commentary'] = var_tbl['commentary'].apply(
        lambda x: str(x)[:150] + "..." if x and len(str(x)) > 150 else str(x))
    var_tbl = var_tbl.rename(columns={
        'period_current': 'Quarter', 'ratio_name': 'Ratio',
        'absolute_change_bps': 'Change (bps)', 'direction': 'Direction',
        'commentary': 'Commentary',
    })

    style_data_conditional = [
        {'if': {'filter_query': '{Direction} = "DOWN"', 'column_id': 'Change (bps)'},
         'color': '#dc3545', 'fontWeight': 'bold'},
        {'if': {'filter_query': '{Direction} = "UP"', 'column_id': 'Change (bps)'},
         'color': '#28a745', 'fontWeight': 'bold'},
    ]

    var_table = dash_table.DataTable(
        data=var_tbl.to_dict('records'),
        columns=[{'name': c, 'id': c} for c in var_tbl.columns],
        sort_action='native', filter_action='native',
        page_size=15,
        style_header={
            'backgroundColor': '#1F4E79', 'color': 'white',
            'fontWeight': 'bold', 'textAlign': 'center',
        },
        style_cell={'textAlign': 'center', 'padding': '6px', 'fontSize': '0.85rem',
                    'maxWidth': '350px', 'whiteSpace': 'normal'},
        style_cell_conditional=[
            {'if': {'column_id': 'Commentary'}, 'textAlign': 'left', 'minWidth': '300px'},
        ],
        style_data_conditional=style_data_conditional,
    )

    return info_card, kri_row, trend_fig, waterfall_fig, commentary_div, var_table


# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------
if __name__ == '__main__':
    print("Starting Regulatory Capital & Compliance Monitor...")
    print("Dashboard available at: http://localhost:8051")
    app.run(debug=False, port=8051)
