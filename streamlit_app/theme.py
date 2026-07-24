"""
theme.py - UI design system for the Streamlit app.

Pure presentation layer. Nothing in this file touches data loading, model
inference, feature engineering, or business logic - it only has the CSS
and reusable rendering helpers that app.py calls around the existing
backend code.

Design tokens I settled on:
  background #F8FAFC | card white | primary #2563EB | secondary #1E293B
  accent #0EA5E9 | success #22C55E | warning #F59E0B | error #EF4444
  border #E2E8F0 | muted text #64748B
"""

import streamlit as st

# ---------- design tokens ----------
BG = "#F8FAFC"
CARD = "#FFFFFF"
PRIMARY = "#2563EB"
SECONDARY = "#1E293B"
ACCENT = "#0EA5E9"
SUCCESS = "#22C55E"
WARNING = "#F59E0B"
ERROR = "#EF4444"
BORDER = "#E2E8F0"
MUTED = "#64748B"

PLOTLY_COLORWAY = [PRIMARY, ACCENT, "#7C3AED", SUCCESS, WARNING, "#EC4899", "#14B8A6", SECONDARY]


def inject_css():
    st.markdown(f"""
    <style>
        html, body, [class*="css"] {{
            font-family: -apple-system, "Segoe UI", Inter, Roboto, sans-serif;
        }}
        .stApp {{
            background: {BG};
        }}
        .block-container {{
            max-width: 1280px;
            padding-top: 1.5rem;
            padding-bottom: 3rem;
        }}

        /* ---------- Hero ---------- */
        .hero {{
            background: linear-gradient(120deg, {SECONDARY} 0%, #0F172A 55%, {PRIMARY} 130%);
            border-radius: 20px;
            padding: 44px 48px;
            margin-bottom: 28px;
            color: white;
            box-shadow: 0 12px 32px -12px rgba(30, 41, 59, 0.45);
        }}
        .hero-eyebrow {{
            display: inline-block;
            background: rgba(255,255,255,0.12);
            border: 1px solid rgba(255,255,255,0.18);
            color: #E2E8F0;
            font-size: 13px;
            font-weight: 600;
            letter-spacing: 0.02em;
            padding: 5px 14px;
            border-radius: 999px;
            margin-bottom: 16px;
        }}
        .hero-title {{
            font-size: 48px;
            font-weight: 800;
            line-height: 1.08;
            margin: 0 0 12px 0;
            letter-spacing: -0.02em;
        }}
        .hero-subtitle {{
            font-size: 17px;
            color: #CBD5E1;
            max-width: 720px;
            line-height: 1.55;
            margin: 0;
        }}

        /* ---------- Section headers ---------- */
        .section-title {{
            font-size: 32px;
            font-weight: 750;
            color: {SECONDARY};
            letter-spacing: -0.01em;
            margin: 4px 0 2px 0;
        }}
        .section-subtitle {{
            font-size: 16px;
            color: {MUTED};
            margin: 0 0 22px 0;
        }}

        /* ---------- KPI cards ---------- */
        .kpi-card {{
            background: {CARD};
            border: 1px solid {BORDER};
            border-radius: 16px;
            padding: 20px 22px;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
            transition: transform 0.15s ease, box-shadow 0.15s ease;
            height: 100%;
        }}
        .kpi-card:hover {{
            transform: translateY(-3px);
            box-shadow: 0 10px 24px -8px rgba(37, 99, 235, 0.18);
            border-color: #C7D2FE;
        }}
        .kpi-icon {{
            font-size: 22px;
            margin-bottom: 10px;
            display: inline-block;
        }}
        .kpi-value {{
            font-size: 28px;
            font-weight: 800;
            color: {SECONDARY};
            line-height: 1.1;
        }}
        .kpi-label {{
            font-size: 13px;
            color: {MUTED};
            font-weight: 600;
            margin-top: 4px;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }}

        /* ---------- Generic card / chart card ---------- */
        .card-title {{
            font-size: 18px;
            font-weight: 700;
            color: {SECONDARY};
            margin: 0 0 2px 0;
        }}
        .card-subtitle {{
            font-size: 13px;
            color: {MUTED};
            margin: 0 0 14px 0;
        }}
        div[data-testid="stVerticalBlockBorderWrapper"] {{
            border-radius: 16px !important;
            border: 1px solid {BORDER} !important;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04) !important;
            background: {CARD} !important;
        }}

        /* ---------- Badges ---------- */
        .badge {{
            display: inline-block;
            padding: 4px 12px;
            border-radius: 999px;
            font-size: 12.5px;
            font-weight: 700;
            letter-spacing: 0.01em;
        }}
        .badge-primary {{ background: #EFF6FF; color: {PRIMARY}; border: 1px solid #BFDBFE; }}
        .badge-success {{ background: #F0FDF4; color: #15803D; border: 1px solid #BBF7D0; }}
        .badge-warning {{ background: #FFFBEB; color: #B45309; border: 1px solid #FDE68A; }}
        .badge-error   {{ background: #FEF2F2; color: #B91C1C; border: 1px solid #FECACA; }}
        .badge-muted   {{ background: #F1F5F9; color: {MUTED}; border: 1px solid {BORDER}; }}

        /* ---------- Buttons ---------- */
        div.stButton > button {{
            background: linear-gradient(135deg, {PRIMARY}, {ACCENT});
            color: white;
            border: none;
            border-radius: 12px;
            padding: 0.6rem 1.6rem;
            font-weight: 700;
            box-shadow: 0 6px 16px -6px rgba(37, 99, 235, 0.5);
            transition: transform 0.12s ease, box-shadow 0.12s ease;
        }}
        div.stButton > button:hover {{
            transform: translateY(-1px) scale(1.015);
            box-shadow: 0 10px 22px -6px rgba(37, 99, 235, 0.6);
            color: white;
        }}
        div.stButton > button:active {{ transform: translateY(0) scale(0.99); }}

        /* ---------- Tabs ---------- */
        .stTabs [data-baseweb="tab-list"] {{
            gap: 6px;
            background: #F1F5F9;
            padding: 6px;
            border-radius: 14px;
        }}
        .stTabs [data-baseweb="tab"] {{
            height: 44px;
            border-radius: 10px;
            padding: 0 18px;
            font-weight: 600;
            color: {MUTED};
            background: transparent;
        }}
        .stTabs [aria-selected="true"] {{
            background: {CARD} !important;
            color: {PRIMARY} !important;
            box-shadow: 0 2px 6px rgba(15,23,42,0.08);
        }}

        /* ---------- Inputs ---------- */
        div[data-baseweb="select"] > div, .stMultiSelect > div > div {{
            border-radius: 10px !important;
            border-color: {BORDER} !important;
        }}
        label {{ font-weight: 600 !important; color: {SECONDARY} !important; font-size: 14px !important; }}

        /* ---------- Metrics (st.metric) ---------- */
        div[data-testid="stMetric"] {{
            background: {CARD};
            border: 1px solid {BORDER};
            border-radius: 14px;
            padding: 14px 16px;
        }}

        /* ---------- Dataframe / table ---------- */
        div[data-testid="stDataFrame"] {{
            border-radius: 14px;
            overflow: hidden;
            border: 1px solid {BORDER};
        }}

        /* ---------- Expander ---------- */
        div[data-testid="stExpander"] {{
            border: 1px solid {BORDER};
            border-radius: 14px;
            background: {CARD};
        }}

        /* ---------- Footer ---------- */
        .app-footer {{
            margin-top: 36px;
            padding-top: 18px;
            border-top: 1px solid {BORDER};
            color: {MUTED};
            font-size: 13px;
            text-align: center;
        }}

        .app-footer a {{
            color: {PRIMARY};
            text-decoration: none;
        }}

        .app-footer a:hover {{
            text-decoration: underline;
        }}

        #MainMenu, footer {{visibility: hidden;}}

        /* ---------- Responsiveness ---------- */
        @media (max-width: 900px) {{
            .hero {{ padding: 28px 24px; border-radius: 16px; }}
            .hero-title {{ font-size: 32px; }}
            .hero-subtitle {{ font-size: 15px; }}
            .section-title {{ font-size: 24px; }}
            .kpi-value {{ font-size: 22px; }}
            .block-container {{ padding-left: 1rem; padding-right: 1rem; }}
        }}
        @media (max-width: 600px) {{
            .hero-title {{ font-size: 26px; }}
            .kpi-card {{ padding: 14px 14px; }}
        }}
    </style>
    """, unsafe_allow_html=True)


def hero(eyebrow: str, title: str, subtitle: str):
    st.markdown(f"""
    <div class="hero">
        <span class="hero-eyebrow">{eyebrow}</span>
        <div class="hero-title">{title}</div>
        <p class="hero-subtitle">{subtitle}</p>
    </div>
    """, unsafe_allow_html=True)


def section_header(title: str, subtitle: str = ""):
    sub_html = f'<p class="section-subtitle">{subtitle}</p>' if subtitle else ""
    st.markdown(f'<div class="section-title">{title}</div>{sub_html}', unsafe_allow_html=True)


def kpi_row(items):
    """items: list of (icon, value, label) tuples, rendered as a row of cards."""
    cols = st.columns(len(items))
    for col, (icon, value, label) in zip(cols, items):
        with col:
            st.markdown(f"""
            <div class="kpi-card">
                <div class="kpi-icon">{icon}</div>
                <div class="kpi-value">{value}</div>
                <div class="kpi-label">{label}</div>
            </div>
            """, unsafe_allow_html=True)


def badge(text: str, kind: str = "primary") -> str:
    return f'<span class="badge badge-{kind}">{text}</span>'


def card_title(title: str, subtitle: str = ""):
    sub_html = f'<div class="card-subtitle">{subtitle}</div>' if subtitle else ""
    st.markdown(f'<div class="card-title">{title}</div>{sub_html}', unsafe_allow_html=True)


def confidence_meter(pct: float, label: str, sublabel: str = ""):
    """Horizontal fill-bar confidence indicator, colored on a red->amber->green
    scale by the percentage value. Used for the R²-based prediction confidence."""
    if pct < 35:
        color = ERROR
    elif pct < 60:
        color = WARNING
    else:
        color = SUCCESS
    sub_html = f'<div style="color:{MUTED}; font-size:12px; margin-top:2px;">{sublabel}</div>' if sublabel else ""
    st.markdown(f"""
    <div class="card-subtitle">{label}</div>
    <div style="display:flex; align-items:center; gap:10px; margin-top:4px;">
        <div style="flex:1; background:#F1F5F9; border-radius:999px; height:10px; overflow:hidden;">
            <div style="width:{max(min(pct,100),3)}%; background:{color}; height:100%; border-radius:999px;
                        transition: width 0.4s ease;"></div>
        </div>
        <div style="font-weight:800; color:{color}; font-size:15px; min-width:44px; text-align:right;">{pct:.0f}%</div>
    </div>
    {sub_html}
    """, unsafe_allow_html=True)


def timeline_item(number: str, title: str, desc: str, is_last: bool = False):
    """One connected node in a vertical pipeline timeline (About page)."""
    line_html = "" if is_last else f'<div style="width:2px; flex:1; background:{BORDER}; margin: 4px 0;"></div>'
    st.markdown(f"""
    <div style="display:flex; gap:16px;">
        <div style="display:flex; flex-direction:column; align-items:center;">
            <div style="width:32px; height:32px; border-radius:50%; background:linear-gradient(135deg,{PRIMARY},{ACCENT});
                        color:white; display:flex; align-items:center; justify-content:center; font-weight:800; font-size:13px;
                        flex-shrink:0;">{number}</div>
            {line_html}
        </div>
        <div style="padding-bottom:22px;">
            <div style="font-weight:700; color:{SECONDARY}; font-size:15.5px;">{title}</div>
            <div style="color:{MUTED}; font-size:13.5px; margin-top:2px; max-width:640px;">{desc}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)


def apply_plot_theme(fig, height=380):
    """Consistent Plotly styling applied to every chart in the app."""
    fig.update_layout(
        template="plotly_white",
        colorway=PLOTLY_COLORWAY,
        font=dict(family="-apple-system, Segoe UI, Roboto, sans-serif", size=13, color=SECONDARY),
        title_font=dict(size=16, color=SECONDARY),
        margin=dict(l=10, r=10, t=40, b=10),
        height=height,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(bgcolor="white", font_size=12, bordercolor=BORDER),
        legend=dict(bgcolor="rgba(255,255,255,0.6)", bordercolor=BORDER, borderwidth=1),
    )
    fig.update_xaxes(showgrid=False, zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor=BORDER, zeroline=False)
    return fig
