"""
Motor Cuantitativo de Renta Fija — Terminal Fintech & WealthTech Ultra-Fluida.
Catálogo institucional de emisiones gubernamentales y corporativas en todos los plazos (1M a 50Y),
ejecución instantánea mediante Newton-Raphson vectorizado y fragmentos reactivos (@st.fragment),
Command Bar rápida estilo Bloomberg (<GO>), Seniority Stack, Matriz de Stress 2D y Comparador Cara a Cara.
"""

import os
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core.credit import CreditEngine
from core.curves import NelsonSiegelSvensson
from core.sensitivities import BondRiskEngine
from data.bond_feed import SovereignBondFeed
from data.sovereign_data import get_sovereign_yield_curves
from data.universe import get_complete_bond_universe

# ==============================================================================
# 1. CONFIGURACIÓN DE PÁGINA Y ESTADO REACTIVO
# ==============================================================================
_ICON_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "renta_fija_icon.png")
st.set_page_config(
    page_title="Motor Cuantitativo de Renta Fija",
    page_icon=_ICON_PATH if os.path.exists(_ICON_PATH) else "🏛️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

MODULES_LIST = [
    "🎯 Analizador & Simulador",
    "🏆 Radar de Oportunidades",
    "💼 Constructor de Cartera",
    "⚖️ Comparador Visual",
    "🌍 Curvas & Catálogo ISIN",
]

if "selected_bond_id" not in st.session_state:
    st.session_state["selected_bond_id"] = "SOV-ESP-10Y"

if "active_module" not in st.session_state or st.session_state["active_module"] not in MODULES_LIST:
    st.session_state["active_module"] = MODULES_LIST[0]

if "filter_eur_only" not in st.session_state:
    st.session_state["filter_eur_only"] = True

if "filter_retail_only" not in st.session_state:
    st.session_state["filter_retail_only"] = False

if "filter_moodys_global" not in st.session_state:
    st.session_state["filter_moodys_global"] = "Todos los Ratings (Moody's)"

if "sim_capital_eur" not in st.session_state:
    st.session_state["sim_capital_eur"] = 10000

if "sim_rate_shift_bps" not in st.session_state:
    st.session_state["sim_rate_shift_bps"] = 0

if "sim_spread_shift_bps" not in st.session_state:
    st.session_state["sim_spread_shift_bps"] = 0

if "target_port_dur" not in st.session_state:
    st.session_state["target_port_dur"] = 3.5

if "sim_horizon_label" not in st.session_state:
    st.session_state["sim_horizon_label"] = "1 Año"

if "sim_reinvest" not in st.session_state:
    st.session_state["sim_reinvest"] = True

if "comp_bond_a" not in st.session_state:
    st.session_state["comp_bond_a"] = "SOV-ESP-10Y"

if "comp_bond_b" not in st.session_state:
    st.session_state["comp_bond_b"] = "CORP-SAN-5Y"

if "portfolio_bonds" not in st.session_state:
    st.session_state["portfolio_bonds"] = [
        "SOV-ESP-3Y",
        "SOV-ESP-5Y",
        "CORP-SAN-2029",
        "CORP-IBE-2028-3.5Y",
        "SOV-DEU-2Y",
    ]

if "portfolio_capital_eur" not in st.session_state:
    st.session_state["portfolio_capital_eur"] = 100000.0


def navigate_to_bond(bond_id: str) -> None:
    """Abre instantáneamente el bono seleccionado en la vista principal."""
    st.session_state["selected_bond_id"] = bond_id
    st.session_state["active_module"] = MODULES_LIST[0]


def add_to_portfolio(bond_id: str) -> None:
    """Añade un bono a la cartera interactiva y abre el módulo de cartera."""
    if bond_id not in st.session_state["portfolio_bonds"]:
        st.session_state["portfolio_bonds"].append(bond_id)
    st.session_state["active_module"] = MODULES_LIST[2]


# ==============================================================================
# 2. SISTEMA DE DISEÑO MODERNO (BENTO UI, GLASS CARDS, BADGES)
# ==============================================================================
st.html(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@500;600;700;800&family=JetBrains+Mono:wght@400;500;600;700;800&display=swap');

        header[data-testid="stHeader"] { visibility: hidden; height: 0px !important; }
        div[data-testid="stToolbar"] { visibility: hidden; height: 0px !important; }
        #MainMenu { visibility: hidden; }
        footer { visibility: hidden; }

        .block-container {
            padding-top: 0.45rem !important;
            padding-bottom: 2.2rem !important;
            max-width: 1540px !important;
        }

        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            color: #1C1917;
            background-color: #FBF9F5;
        }

        section[data-testid="stSidebar"] {
            background: #F4EFE6 !important;
            border-right: 1px solid #E6DFD3 !important;
        }

        /* Top Macro Ticker Strip (Cream / Ivory) */
        .macro-ticker-strip {
            background: #F3EEE3;
            border: 1px solid #E6DFD3;
            border-radius: 10px;
            padding: 7px 16px;
            margin-bottom: 8px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            overflow-x: auto;
            gap: 16px;
            font-size: 0.74rem;
            color: #57534E;
            box-shadow: 0 1px 3px rgba(60, 50, 40, 0.03);
        }
        .macro-ticker-item {
            display: flex;
            align-items: center;
            gap: 6px;
            white-space: nowrap;
        }
        .macro-ticker-val {
            font-family: 'JetBrains Mono', monospace;
            font-weight: 700;
            color: #1C1917;
        }

        /* Terminal Master Navbar (Clean White on Cream) */
        .modern-navbar {
            background: #FFFFFF;
            border: 1px solid #E6DFD3;
            border-radius: 14px;
            padding: 12px 20px;
            margin-bottom: 10px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 12px;
            box-shadow: 0 1px 4px rgba(60, 50, 40, 0.04);
        }

        /* Command Bar */
        .cmd-container {
            background: #FFFFFF;
            border: 1px solid #D6CABA;
            border-radius: 10px;
            padding: 6px 12px;
            margin-bottom: 8px;
            display: flex;
            align-items: center;
            gap: 10px;
        }

        /* Segmented Control / Module Switcher (Cream Modern) */
        div[role="radiogroup"] {
            background: #EFE9DE !important;
            padding: 4px !important;
            border-radius: 12px !important;
            border: 1px solid #E2D9CA !important;
            display: inline-flex !important;
            gap: 4px !important;
            width: 100% !important;
        }
        div[role="radiogroup"] > label {
            flex: 1 !important;
            justify-content: center !important;
            padding: 8px 12px !important;
            border-radius: 8px !important;
            margin: 0 !important;
            transition: all 0.15s ease !important;
            cursor: pointer !important;
            border: 1px solid transparent !important;
            background: transparent !important;
        }
        div[role="radiogroup"] > label > div:first-child {
            display: none !important;
        }
        div[role="radiogroup"] > label p {
            font-weight: 600 !important;
            font-size: 0.82rem !important;
            color: #78716C !important;
            margin: 0 !important;
        }
        div[role="radiogroup"] > label:hover p {
            color: #1C1917 !important;
        }
        div[role="radiogroup"] > label:has(input:checked) {
            background: #FFFFFF !important;
            border-color: #D6CABA !important;
            box-shadow: 0 1px 3px rgba(60, 50, 40, 0.08) !important;
        }
        div[role="radiogroup"] > label:has(input:checked) p {
            color: #059669 !important;
            font-weight: 800 !important;
        }

        /* Bento Card Clean Ivory */
        .bento-card {
            background: #FFFFFF;
            border: 1px solid #EAE5D9;
            border-radius: 14px;
            padding: 16px 18px;
            height: 100%;
            box-shadow: 0 1px 4px rgba(60, 50, 40, 0.03);
            color: #1C1917;
            transition: all 0.15s ease;
        }
        .bento-card:hover {
            border-color: #D6CABA;
            box-shadow: 0 3px 8px rgba(60, 50, 40, 0.06);
        }

        /* Hero Wealth Card (Rich Deep Espresso for High Contrast) */
        .hero-wealth-card {
            background: #1C1917;
            color: #FAF8F5;
            border: 1px solid #292524;
            border-radius: 14px;
            padding: 16px 20px;
            box-shadow: 0 4px 16px rgba(28, 25, 23, 0.18);
        }

        /* Refined Minimalist Pills */
        .m-pill {
            display: inline-flex;
            align-items: center;
            gap: 4px;
            padding: 2px 9px;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 700;
        }
        .m-pill-emerald { background: #ECFDF5; color: #047857; border: 1px solid #A7F3D0; }
        .m-pill-amber   { background: #FFFBEB; color: #B45309; border: 1px solid #FDE68A; }
        .m-pill-rose    { background: #FFF1F2; color: #BE123C; border: 1px solid #FECDD3; }
        .m-pill-indigo  { background: #EEF2FF; color: #4338CA; border: 1px solid #C7D2FE; }
        .m-pill-stone   { background: #F5F1E9; color: #44403C; border: 1px solid #E2D9CA; }
        .m-pill-sky     { background: #F0F9FF; color: #0369A1; border: 1px solid #BAE6FD; }

        .meter-track {
            width: 100%;
            height: 6px;
            background: #EFE9DE;
            border-radius: 999px;
            overflow: hidden;
            margin-top: 6px;
        }
        .meter-fill {
            height: 100%;
            border-radius: 999px;
        }

        .pulse-card {
            background: #FFFFFF;
            border: 1px solid #EAE5D9;
            border-radius: 10px;
            padding: 10px 14px;
            margin-bottom: 8px;
            box-shadow: 0 1px 3px rgba(60, 50, 40, 0.02);
        }

        .crit-bento-hero {
            background: #FFFFFF;
            border: 1px solid #EAE5D9;
            border-radius: 14px;
            padding: 16px 20px;
            box-shadow: 0 1px 4px rgba(60, 50, 40, 0.03);
            margin-top: 8px;
            margin-bottom: 12px;
        }

        .pillar-row {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 6px;
            font-size: 0.78rem;
            color: #44403C;
        }
        .pillar-track {
            width: 120px;
            height: 6px;
            background: #EFE9DE;
            border-radius: 999px;
            overflow: hidden;
            display: inline-block;
            margin-left: 8px;
            vertical-align: middle;
        }
        .pillar-fill {
            height: 100%;
            border-radius: 999px;
        }

        .memo-box {
            background: #FFFFFF;
            border: 1px solid #EAE5D9;
            border-radius: 12px;
            padding: 14px 16px;
            height: 100%;
            box-shadow: 0 1px 3px rgba(60, 50, 40, 0.02);
        }

        /* Streamlit Buttons Clean Editorial */
        .stButton > button {
            border-radius: 8px !important;
            font-weight: 700 !important;
            border: 1px solid #D6CABA !important;
            background-color: #FFFFFF !important;
            color: #1C1917 !important;
            box-shadow: 0 1px 2px rgba(60, 50, 40, 0.04) !important;
            transition: all 0.15s ease !important;
        }
        .stButton > button:hover {
            border-color: #1C1917 !important;
            background-color: #F8F5EE !important;
            color: #1C1917 !important;
        }

        /* Streamlit Tabs */
        button[data-baseweb="tab"] {
            font-family: 'Plus Jakarta Sans', sans-serif !important;
            font-weight: 700 !important;
            font-size: 0.84rem !important;
            color: #78716C !important;
            border-bottom: 2px solid transparent !important;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            color: #059669 !important;
            border-bottom: 2px solid #059669 !important;
        }

        div[data-baseweb="select"] {
            background-color: #FFFFFF !important;
            border-color: #D6CABA !important;
        }
    </style>
    """
)

BRAND_LOGO_SVG = '<svg width="38" height="38" viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg"><rect width="40" height="40" rx="10" fill="#F3EEE3" stroke="#D6CABA" stroke-width="1.5"/><path d="M10 28L17 21L23 25L30 14" stroke="#059669" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/><circle cx="30" cy="14" r="3" fill="#0F766E"/><path d="M10 32H30" stroke="#D6CABA" stroke-width="2" stroke-linecap="round"/></svg>'



def apply_terminal_chart_theme(fig: go.Figure, height: Optional[int] = None) -> go.Figure:
    """Aplica formato visual limpio y editorial sobre fondo crema a gráficos Plotly."""
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="'JetBrains Mono', 'Plus Jakarta Sans', sans-serif", color="#57534E", size=11),
        margin=dict(l=35, r=25, t=35, b=30),
        xaxis=dict(
            gridcolor="rgba(100, 90, 80, 0.08)",
            zerolinecolor="rgba(100, 90, 80, 0.18)",
            tickfont=dict(family="'JetBrains Mono', monospace", size=10, color="#78716C"),
        ),
        yaxis=dict(
            gridcolor="rgba(100, 90, 80, 0.08)",
            zerolinecolor="rgba(100, 90, 80, 0.18)",
            tickfont=dict(family="'JetBrains Mono', monospace", size=10, color="#78716C"),
        ),
        legend=dict(
            bgcolor="rgba(255, 255, 255, 0.88)",
            bordercolor="#E6DFD3",
            font=dict(size=10, color="#1C1917"),
        ),
    )
    if height is not None:
        fig.update_layout(height=height)
    return fig


def render_score_ring_svg(score: int) -> str:
    """Genera un anillo SVG elegante sobre fondo crema de 0 a 100."""
    color = "#059669" if score >= 75 else ("#D97706" if score >= 55 else "#DC2626")
    dash = int(round((score / 100.0) * 163.0))
    return (
        f'<svg width="56" height="56" viewBox="0 0 64 64">'
        f'<circle cx="32" cy="32" r="26" fill="none" stroke="#EAE5D9" stroke-width="5"/>'
        f'<circle cx="32" cy="32" r="26" fill="none" stroke="{color}" stroke-width="5" '
        f'stroke-dasharray="{dash} 164" stroke-linecap="round" transform="rotate(-90 32 32)"/>'
        f'<text x="32" y="35" text-anchor="middle" dominant-baseline="middle" '
        f'font-family="JetBrains Mono, monospace" font-weight="800" font-size="16" fill="#1C1917">{score}</text>'
        f'</svg>'
    )


def format_maturity_human(years: float) -> str:
    """Formatea plazos en meses o años."""
    if years < 1.0:
        return f"{max(int(round(years * 12)), 1)} Meses"
    if abs(years - round(years)) < 0.05:
        return f"{int(round(years))} Años" if round(years) > 1 else "1 Año"
    return f"{years:.1f} Años"


# ==============================================================================
# 3. MOTOR CUANTITATIVO VECTORIZADO Y CACHÉ EN MEMORIA
# ==============================================================================
RATING_SCORE_MAP = {
    "AAA": 98, "AA+": 94, "AA": 90, "AA-": 86,
    "A+": 82, "A": 78, "A-": 74,
    "BBB+": 68, "BBB": 64, "BBB-": 58,
    "BB+": 48, "BB": 42, "BB-": 36,
    "B+": 28, "B": 22, "B-": 18, "CCC": 10,
}

MOODYS_RATING_MAP = {
    "AAA": "Aaa",
    "AA+": "Aa1", "AA": "Aa2", "AA-": "Aa3",
    "A+": "A1", "A": "A2", "A-": "A3",
    "BBB+": "Baa1", "BBB": "Baa2", "BBB-": "Baa3",
    "BB+": "Ba1", "BB": "Ba2", "BB-": "Ba3",
    "B+": "B1", "B": "B2", "B-": "B3",
    "CCC": "Caa1", "CCC+": "Caa1", "CCC-": "Caa3",
}

MOODYS_ORDER = [
    "Aaa", "Aa1", "Aa2", "Aa3",
    "A1", "A2", "A3",
    "Baa1", "Baa2", "Baa3",
    "Ba1", "Ba2", "Ba3",
    "B1", "B2", "B3", "Caa1",
]
MOODYS_RANK_MAP = {r: idx + 1 for idx, r in enumerate(MOODYS_ORDER)}

MOODYS_FILTER_OPTIONS = [
    "Todos los Ratings (Moody's)",
    "🏛️ Todo Grado Inversión (Aaa - Baa3)",
    "💎 Máxima Calidad (Aaa)",
    "🛡️ Alta Calidad (Aa1 - Aa3)",
    "🔵 Calidad Media-Alta (A1 - A3)",
    "⚖️ Grado Inversión (Baa1 - Baa3)",
    "🔥 High Yield (Ba1 - Caa1)",
] + [f"Rating exacto: {r}" for r in MOODYS_ORDER]


def get_moodys_tier(m_rating: str) -> str:
    if m_rating == "Aaa":
        return "💎 Máxima Calidad (Aaa)"
    if m_rating.startswith("Aa"):
        return "🛡️ Alta Calidad (Aa1 - Aa3)"
    if m_rating.startswith("A"):
        return "🔵 Calidad Media-Alta (A1 - A3)"
    if m_rating.startswith("Baa"):
        return "⚖️ Grado Inversión (Baa1 - Baa3)"
    return "🔥 High Yield (Ba1 - Caa1)"


def filter_by_moodys(df_in: pd.DataFrame, choice: str) -> pd.DataFrame:
    if not choice or choice == "Todos los Ratings (Moody's)":
        return df_in
    if choice == "🏛️ Todo Grado Inversión (Aaa - Baa3)":
        return df_in[df_in["moodys_rank"] <= 10]
    if choice.startswith("Rating exacto: "):
        target_r = choice.replace("Rating exacto: ", "").strip()
        return df_in[df_in["moodys_rating"] == target_r]
    return df_in[df_in["moodys_tier"] == choice]

COUNTRY_FLAG = {
    "España": "🇪🇸", "Alemania": "🇩🇪", "Francia": "🇫🇷", "Italia": "🇮🇹",
    "Portugal": "🇵🇹", "Países Bajos": "🇳🇱", "Grecia": "🇬🇷", "Unión Europea": "🇪🇺",
    "Austria": "🇦🇹", "Bélgica": "🇧🇪", "Irlanda": "🇮🇪", "Suiza": "🇨🇭",
    "Estados Unidos": "🇺🇸", "Reino Unido": "🇬🇧", "Japón": "🇯🇵",
    "China": "🇨🇳", "México": "🇲🇽", "Brasil": "🇧🇷", "Polonia": "🇵🇱",
}


@st.cache_data(ttl=1800, show_spinner=False)
def load_and_enrich_universe() -> Dict[str, Any]:
    ust_date, df_ust = SovereignBondFeed.get_us_treasury_curve()
    ecb_date, df_ecb = SovereignBondFeed.get_ecb_euro_curve()

    nss_ust = NelsonSiegelSvensson()
    nss_ust.fit(df_ust["tenor"].to_numpy(), df_ust["yield"].to_numpy())

    nss_ecb = NelsonSiegelSvensson()
    nss_ecb.fit(df_ecb["tenor"].to_numpy(), df_ecb["yield"].to_numpy())

    df_raw = get_complete_bond_universe()
    enriched_rows: List[Dict[str, Any]] = []

    rf_short_eur = float(nss_ecb.get_spot_curve(1.0))
    rf_short_usd = float(nss_ust.get_spot_curve(1.0))

    for _, row in df_raw.iterrows():
        maturity = float(row["maturity_years"])
        coupon = float(row["coupon_rate"])
        freq = int(row["frequency"])
        clean_p = float(row["market_price"])
        currency = str(row["currency"])
        b_type = str(row["type"])
        sector = str(row["sector"])
        rating = str(row["rating"])
        moodys_rating = MOODYS_RATING_MAP.get(rating, "Baa2")
        moodys_rank = MOODYS_RANK_MAP.get(moodys_rating, 9)
        moodys_tier = get_moodys_tier(moodys_rating)
        country = str(row["country"])
        periodicity = str(row["periodicity"])
        sen_lvl = int(row["seniority_level"])

        nss_ref = nss_ecb if currency == "EUR" else nss_ust
        rf_short = rf_short_eur if currency == "EUR" else rf_short_usd
        bench_yield_T = float(nss_ref.get_spot_curve(maturity))
        swap_rate_T = bench_yield_T + (0.0022 if currency == "EUR" else 0.0018)

        is_discount_bill = periodicity == "Vencimiento" or maturity <= 1.0
        accrued_fraction = 0.0 if is_discount_bill else 0.25
        accrued_interest = (coupon * 100.0 / max(freq, 1)) * accrued_fraction if not is_discount_bill else 0.0
        dirty_p = clean_p + accrued_interest

        engine = BondRiskEngine(coupon_rate=coupon, maturity=maturity, freq=freq, face_value=100.0)
        ytm = engine.solve_ytm(clean_p)
        mac_dur = engine.macaulay_duration(ytm)
        mod_dur = engine.modified_duration(ytm)
        conv = engine.convexity(ytm)
        dv01_val = engine.dv01(clean_p, mod_dur)

        breakeven_bps = BondRiskEngine.breakeven_yield_shock_bps(ytm, mod_dur)
        real_tax_metrics = BondRiskEngine.real_and_after_tax_yield(ytm, inflation_rate=0.020, tax_rate=0.19)

        yield_vol = 0.0055 if b_type == "Pública" else (0.0130 if "High Yield" in sector or "BB" in rating or "B+" in rating else 0.0080)
        rr_prof = engine.risk_return_profile(ytm, clean_p, rf_rate=rf_short, yield_vol=yield_vol)

        g_spread_bps = CreditEngine.calculate_g_spread(ytm, bench_yield_T) or 0.0
        i_spread_bps = CreditEngine.calculate_i_spread(ytm, swap_rate_T) or 0.0
        z_spread_dec = CreditEngine.calculate_z_spread(clean_p, engine.cf_times, engine.cfs, nss_ref.get_spot_curve, max(freq, 1))
        z_spread_bps = float(z_spread_dec * 10000.0) if z_spread_dec is not None else g_spread_bps
        asw_dec = CreditEngine.calculate_asset_swap_spread(dirty_p, coupon, engine.cf_times, nss_ref.get_spot_curve, max(freq, 1))
        asw_spread_bps = float(asw_dec * 10000.0) if asw_dec is not None else i_spread_bps

        credit_metrics = CreditEngine.calculate_credit_risk_metrics(
            ytm, g_spread_bps, sen_lvl, rating, bench_yield=bench_yield_T, is_sovereign=(b_type == "Pública")
        )
        fair_price_val = engine.price_from_ytm(credit_metrics["fair_ytm_pct"] / 100.0)
        price_upside_pct = round(((fair_price_val - clean_p) / max(clean_p, 1.0)) * 100.0, 2)
        curr_yield_pct = round(engine.current_yield(clean_p) * 100.0, 2)

        carry_roll = CreditEngine.calculate_carry_and_rolldown(
            coupon_rate=coupon,
            market_price=clean_p,
            maturity=maturity,
            ytm=ytm,
            mod_dur=mod_dur,
            conv=conv,
            spot_curve_func=nss_ref.get_spot_curve,
            horizon_years=min(1.0, maturity),
            yield_vol=yield_vol,
        )

        has_fx_risk = currency != "EUR"
        retail_ok = "Minorista" in str(row["eu_purchasable"]) or "Sí" in str(row["eu_purchasable"])

        if b_type == "Pública":
            category_label = "Gubernamental"
        elif "High Yield" in sector or rating in ("BB+", "BB", "BB-", "B+", "B", "B-", "CCC"):
            category_label = "Corporativo High Yield"
        else:
            category_label = "Corporativo IG"

        if maturity <= 1.0:
            tenor_bucket = "⚡ Monetario / Corto (≤ 1a)"
        elif maturity <= 3.0:
            tenor_bucket = "🔹 Corto-Medio (1 a 3a)"
        elif maturity <= 7.0:
            tenor_bucket = "⚖️ Medio Plazo (3 a 7a)"
        elif maturity <= 15.0:
            tenor_bucket = "📈 Largo Plazo (7 a 15a)"
        else:
            tenor_bucket = "🏛️ Ultra-Largo (> 15a)"

        if mod_dur < 3.0 and category_label != "Corporativo High Yield" and not has_fx_risk:
            risk_badge = "Bajo"
            risk_pill_cls = "m-pill-emerald"
        elif mod_dur < 7.5 and category_label != "Corporativo High Yield":
            risk_badge = "Moderado"
            risk_pill_cls = "m-pill-amber"
        else:
            risk_badge = "Alto"
            risk_pill_cls = "m-pill-rose"

        # Ratios de eficiencia cuantitativa y margen crediticio
        spread_to_dur = round(float(g_spread_bps) / max(float(mod_dur), 0.25), 1)
        credit_margin_of_safety = round(float(g_spread_bps) - (2.0 * float(credit_metrics["expected_loss_bps"])), 1)

        # 5 Pilares Cuantitativos Institucionales (0 a 100)
        alpha_int = int(round(credit_metrics["alpha_spread_bps"]))
        pillar_val = int(round(np.clip(50.0 + (alpha_int * 1.25), 5.0, 99.0)))
        pillar_cushion = int(round(np.clip((breakeven_bps / 110.0) * 100.0, 10.0, 99.0)))
        base_solv = RATING_SCORE_MAP.get(rating, 60)
        pillar_solvency = int(round(np.clip(base_solv - (credit_metrics["expected_loss_bps"] * 0.35), 10.0, 99.0)))
        pillar_efficiency = int(round(np.clip(35.0 + (spread_to_dur * 1.4) + (rr_prof["sharpe_ratio"] * 12.0), 10.0, 99.0)))
        pillar_carry = int(round(np.clip((real_tax_metrics["net_after_tax_pct"] / 4.2) * 100.0, 10.0, 99.0)))

        # Global Score Ponderado Institucional
        fx_penalty = 12 if has_fx_risk else 0
        global_score = int(round(np.clip(
            0.22 * pillar_val +
            0.22 * pillar_cushion +
            0.22 * pillar_solvency +
            0.18 * pillar_efficiency +
            0.16 * pillar_carry - fx_penalty,
            15, 99
        )))

        # Dictamen Cuantitativo Crítico del Comité
        if global_score >= 80 and alpha_int >= 8 and breakeven_bps >= 45:
            verdict_badge = "🟢 COMPRA CONVINCENTE"
            verdict_badge_short = "Compra Fuerte"
            verdict_cls = "m-pill-emerald"
            verdict_category = "Compra Convincente"
            verdict_desc = "Excelente relación rentabilidad/riesgo: prima Alpha positiva, amplio colchón frente a subidas de tipos y solvencia contrastada."
        elif global_score >= 68 and breakeven_bps >= 35:
            verdict_badge = "🔵 COMPRA SELECTIVA"
            verdict_badge_short = "Selectivo"
            verdict_cls = "m-pill-sky"
            verdict_category = "Compra Selectiva"
            verdict_desc = "Perfil equilibrado con adecuada remuneración del riesgo crediticio; aconsejable para generación de rentas periódicas."
        elif global_score >= 50 and alpha_int >= -20:
            verdict_badge = "⚖️ NEUTRAL / MANTENER"
            verdict_badge_short = "Neutral"
            verdict_cls = "m-pill-indigo"
            verdict_category = "Neutral"
            verdict_desc = "Cotiza en precio justo sin anomalías de valoración. Útil para diversificación o preservación en tramos específicos de curva."
        elif breakeven_bps < 32 and mod_dur >= 5.0:
            verdict_badge = "🟠 PRECAUCIÓN (Asimetría)"
            verdict_badge_short = "Precaución"
            verdict_cls = "m-pill-amber"
            verdict_category = "Precaución"
            verdict_desc = "Asimetría negativa: duración elevada con escaso colchón protector ante repuntes en los rendimientos de mercado."
        else:
            verdict_badge = "🔴 DESACONSEJADO / CARO"
            verdict_badge_short = "Desaconsejado"
            verdict_cls = "m-pill-rose"
            verdict_category = "Desaconsejado"
            verdict_desc = "Cotización sobrevalorada (Alpha negativo) o prima de crédito insuficiente para el riesgo de impago asumido."

        # Flash Memo Cuantitativo (Tres bloques críticos)
        if b_type == "Pública":
            thesis_pros = f"Máxima liquidez y respaldo soberano del Tesoro de {country}. Exento de riesgo comercial y sin retención en origen en la eurozona."
        else:
            thesis_pros = f"Diferencial de crédito de {g_spread_bps:+.0f} pb sobre la curva soberana, aportando {spread_to_dur:.1f} pb de prima por cada año de duración asumido."
        
        thesis_cons = f"Sensibilidad a tipos: un alza de +100 pb reduciría el valor de mercado un {mod_dur:.1f}%. El colchón de absorción anual es de +{breakeven_bps:.0f} pb."
        if has_fx_risk:
            thesis_cons += f" Incorpora exposición al tipo de cambio {currency}/EUR no cubierto."
            
        thesis_stress = f"Gatillo de pérdidas anuales: Si la rentabilidad sube más de +{breakeven_bps:.0f} pb en el horizonte de 1 año, el cupón devengado no compensará la depreciación de capital."

        verdict_text = f"{verdict_badge} · Colchón: +{breakeven_bps:.0f} pb · Alpha: {alpha_int:+d} pb"

        row_dict = row.to_dict()
        row_dict.update(
            {
                "isin": str(row.get("isin", "ES00000128C6")),
                "moodys_rating": moodys_rating,
                "moodys_rank": moodys_rank,
                "moodys_tier": moodys_tier,
                "flag": COUNTRY_FLAG.get(country, "🏳️"),
                "maturity_human": format_maturity_human(maturity),
                "tenor_bucket": tenor_bucket,
                "clean_price": round(clean_p, 2),
                "dirty_price": round(dirty_p, 2),
                "accrued_interest": round(accrued_interest, 2),
                "fair_price": round(fair_price_val, 2),
                "price_upside_pct": price_upside_pct,
                "current_yield_pct": curr_yield_pct,
                "ytm_pct": round(ytm * 100.0, 2),
                "risk_adj_ytm_pct": credit_metrics["risk_adjusted_ytm_pct"],
                "pd_annual_pct": credit_metrics["pd_annual_pct"],
                "expected_loss_bps": credit_metrics["expected_loss_bps"],
                "recovery_rate_pct": credit_metrics["recovery_rate_pct"],
                "fair_ytm_pct": credit_metrics["fair_ytm_pct"],
                "alpha_spread_bps": alpha_int,
                "valuation_tag": credit_metrics["valuation_tag"],
                "valuation_cls": credit_metrics["valuation_cls"],
                "net_irpf_yield_pct": real_tax_metrics["net_after_tax_pct"],
                "real_yield_pct": real_tax_metrics["real_pre_tax_pct"],
                "coupon_pct": round(coupon * 100.0, 2),
                "mac_duration": round(mac_dur, 2),
                "mod_duration": round(mod_dur, 2),
                "convexity": round(conv, 2),
                "dv01_per_10k": round(dv01_val * 100.0, 2),
                "breakeven_bps": round(breakeven_bps, 0),
                "g_spread_bps": round(g_spread_bps, 1),
                "i_spread_bps": round(i_spread_bps, 1),
                "z_spread_bps": round(z_spread_bps, 1),
                "asw_spread_bps": round(asw_spread_bps, 1),
                "spread_to_dur": spread_to_dur,
                "credit_margin_of_safety": credit_margin_of_safety,
                "pillar_val": pillar_val,
                "pillar_cushion": pillar_cushion,
                "pillar_solvency": pillar_solvency,
                "pillar_efficiency": pillar_efficiency,
                "pillar_carry": pillar_carry,
                "verdict_badge": verdict_badge,
                "verdict_badge_short": verdict_badge_short,
                "verdict_cls": verdict_cls,
                "verdict_category": verdict_category,
                "verdict_desc": verdict_desc,
                "thesis_pros": thesis_pros,
                "thesis_cons": thesis_cons,
                "thesis_stress": thesis_stress,
                "sharpe_ratio": round(rr_prof["sharpe_ratio"], 2),
                "var_95_pct": round(rr_prof["var_95"], 2),
                "expected_1y_return_pct": round(carry_roll["total_1y_return"], 2),
                "carry_1y_pct": round(carry_roll["carry_pct"], 2),
                "rolldown_1y_pct": round(carry_roll["rolldown_pct"], 2),
                "convexity_1y_pct": round(carry_roll["convexity_pct"], 2),
                "rf_benchmark_pct": round(bench_yield_T * 100.0, 2),
                "has_fx_risk": has_fx_risk,
                "retail_eligible": retail_ok,
                "category_label": category_label,
                "fx_label": "EUR (Sin Riesgo Divisa)" if not has_fx_risk else f"{currency} (Con Riesgo Divisa)",
                "risk_badge": risk_badge,
                "risk_pill_cls": risk_pill_cls,
                "global_score": global_score,
                "verdict_text": verdict_text,
            }
        )
        enriched_rows.append(row_dict)

    return {
        "df": pd.DataFrame(enriched_rows),
        "ust_date": ust_date,
        "ecb_date": ecb_date,
        "nss_ust": nss_ust,
        "nss_ecb": nss_ecb,
    }


data_bundle = load_and_enrich_universe()
df_universe: pd.DataFrame = data_bundle["df"]
ust_date_str: str = data_bundle["ust_date"]
ecb_date_str: str = data_bundle["ecb_date"]
nss_ust_model: NelsonSiegelSvensson = data_bundle["nss_ust"]
nss_ecb_model: NelsonSiegelSvensson = data_bundle["nss_ecb"]


# ==============================================================================
# 4. BARRA LATERAL: MACRO PULSE INSTITUCIONAL RIGUROSO
# ==============================================================================
with st.sidebar:
    st.html(
        f"""
        <div style="padding-bottom:10px; border-bottom:1px solid #D6C7B2; margin-bottom:12px;">
            <div style="display:flex; align-items:center; justify-content:space-between;">
                <span style="font-size:0.68rem; font-weight:800; color:#38BDF8; text-transform:uppercase; letter-spacing:0.08em;">
                    MACRO PULSE
                </span>
                <span class="m-pill m-pill-emerald" style="padding:2px 8px; font-size:0.65rem;">● LIVE</span>
            </div>
            <div style="font-size:1.05rem; font-weight:800; color:#1C1917; margin-top:4px;">
                Política Monetaria
            </div>
            <div style="font-size:0.72rem; color:#94A3B8;">Sesión BCE: {ecb_date_str}</div>
        </div>

        <div class="pulse-card">
            <div style="display:flex; justify-content:space-between; align-items:baseline;">
                <span style="font-size:0.74rem; font-weight:700; color:#94A3B8;">🇪🇺 Depósito BCE (DFR)</span>
                <span style="font-family:'JetBrains Mono',monospace; font-size:1.08rem; font-weight:800; color:#1C1917;">3.25%</span>
            </div>
            <div class="meter-track"><div class="meter-fill" style="width:65%; background:#059669;"></div></div>
            <div style="font-size:0.68rem; color:#94A3B8; margin-top:4px;">Referencia suelo del dinero en Euros</div>
        </div>

        <div class="pulse-card">
            <div style="display:flex; justify-content:space-between; align-items:baseline;">
                <span style="font-size:0.74rem; font-weight:700; color:#94A3B8;">🇪🇺 Tipo Principal (MRO)</span>
                <span style="font-family:'JetBrains Mono',monospace; font-size:1.08rem; font-weight:800; color:#1C1917;">3.40%</span>
            </div>
            <div class="meter-track"><div class="meter-fill" style="width:68%; background:#8C6239;"></div></div>
            <div style="font-size:0.68rem; color:#94A3B8; margin-top:4px;">Subastas de liquidez semanal SEBC</div>
        </div>

        <div class="pulse-card">
            <div style="display:flex; justify-content:space-between; align-items:baseline;">
                <span style="font-size:0.74rem; font-weight:700; color:#94A3B8;">🇪🇺 €STR / Euribor 12M</span>
                <span style="font-family:'JetBrains Mono',monospace; font-size:1.02rem; font-weight:800; color:#2563EB;">3.16% / 2.68%</span>
            </div>
            <div class="meter-track"><div class="meter-fill" style="width:56%; background:#2563EB;"></div></div>
            <div style="font-size:0.68rem; color:#94A3B8; margin-top:4px;">Interbancario a 1 día y 12 meses</div>
        </div>

        <div class="pulse-card">
            <div style="display:flex; justify-content:space-between; align-items:baseline;">
                <span style="font-size:0.74rem; font-weight:700; color:#94A3B8;">🇺🇸 Fed Funds EE.UU.</span>
                <span style="font-family:'JetBrains Mono',monospace; font-size:1.02rem; font-weight:800; color:#1C1917;">4.50%-4.75%</span>
            </div>
            <div class="meter-track"><div class="meter-fill" style="width:85%; background:#D97706;"></div></div>
            <div style="font-size:0.68rem; color:#94A3B8; margin-top:4px;">Rango oficial Reserva Federal (USD)</div>
        </div>

        <div class="pulse-card">
            <div style="display:flex; justify-content:space-between; align-items:baseline;">
                <span style="font-size:0.74rem; font-weight:700; color:#94A3B8;">💧 Exceso Liquidez SEBC</span>
                <span style="font-family:'JetBrains Mono',monospace; font-size:1.02rem; font-weight:800; color:#059669;">2.84 Bn€</span>
            </div>
            <div style="font-size:0.68rem; color:#94A3B8; margin-top:4px;">Balance: 6.42 Bn€ · Inflación Obj.: 2.0%</div>
        </div>
        """
    )


# ==============================================================================
# 5. NAVBAR MODERNA Y COMMAND BAR ESTILO BLOOMBERG (<GO>)
# ==============================================================================
if "isin" not in df_universe.columns:
    df_universe["isin"] = "ES00000128C6"

df_filtered_global = df_universe.copy()
if st.session_state["filter_eur_only"]:
    df_filtered_global = df_filtered_global[df_filtered_global["currency"] == "EUR"].copy()
if st.session_state["filter_retail_only"]:
    df_filtered_global = df_filtered_global[df_filtered_global["retail_eligible"] == True].copy()
df_filtered_global = filter_by_moodys(df_filtered_global, st.session_state["filter_moodys_global"]).copy()

if df_filtered_global.empty:
    df_filtered_global = df_universe[df_universe["currency"] == "EUR"].copy()

active_count = len(df_filtered_global)
gov_count = int((df_filtered_global["type"] == "Pública").sum())
corp_count = int((df_filtered_global["type"] == "Privada").sum())

fx_badge_text = (
    f"💶 Sin Riesgo Divisa · {active_count} Bonos EUR ({gov_count} Gub. + {corp_count} Corp.)"
    if st.session_state["filter_eur_only"]
    else f"🌍 Universo Global · {active_count} Bonos ({gov_count} Gub. + {corp_count} Corp.)"
)
fx_badge_cls = "m-pill-emerald" if st.session_state["filter_eur_only"] else "m-pill-amber"

# ==============================================================================
# 5. CABECERA MINIMALISTA Y NAVEGACIÓN PRO
# ==============================================================================
def resolve_command_to_bond(cmd: str) -> Optional[str]:
    raw = cmd.strip().upper().replace("<GO>", "").strip()
    if not raw:
        return None
    for b_id in df_universe["id"]:
        if raw == b_id.upper():
            return b_id
    for _, r_b in df_universe.iterrows():
        if raw == str(r_b.get("isin", "")).upper():
            return str(r_b["id"])
    alias_map = {
        "SPGB 10Y": "SOV-ESP-10Y",
        "SPGB 5Y": "SOV-ESP-5Y",
        "SPGB 2Y": "SOV-ESP-2Y",
        "SPGB 30Y": "SOV-ESP-30Y",
        "BONO ESP 10Y": "SOV-ESP-10Y",
        "BONO ESP 5Y": "SOV-ESP-5Y",
        "LETRA 12M": "SOV-ESP-1Y",
        "LETRA 6M": "SOV-ESP-6M",
        "LETRA 3M": "SOV-ESP-3M",
        "LETRA 1M": "SOV-ESP-1M",
        "BUND 10Y": "SOV-DEU-10Y",
        "BUND 5Y": "SOV-DEU-5Y",
        "BUND 2Y": "SOV-DEU-2Y",
        "BUND 30Y": "SOV-DEU-30Y",
        "UST 10Y": "SOV-USA-10Y",
        "UST 2Y": "SOV-USA-2Y",
        "UST 30Y": "SOV-USA-30Y",
        "SAN 29": "CORP-SAN-5Y",
        "IBE 29": "CORP-IBE-5Y",
    }
    if raw in alias_map:
        return alias_map[raw]
    matches = df_universe[
        df_universe["isin"].str.contains(raw, case=False, regex=False)
        | df_universe["name"].str.contains(raw, case=False, regex=False)
        | df_universe["id"].str.contains(raw, case=False, regex=False)
        | df_universe["issuer"].str.contains(raw, case=False, regex=False)
    ]
    if not matches.empty:
        return str(matches.iloc[0]["id"])
    return None


def _handle_quick_cmd() -> None:
    cmd_val = st.session_state.get("quick_cmd_input", "")
    if cmd_val:
        res_id = resolve_command_to_bond(cmd_val)
        if res_id:
            st.session_state["selected_bond_id"] = res_id
            st.session_state["active_module"] = MODULES_LIST[0]
        st.session_state["quick_cmd_input"] = ""


hdr_left, hdr_mid, hdr_mood, hdr_right = st.columns([2.0, 1.25, 1.1, 1.05])
with hdr_left:
    st.html(
        f"""
        <div style="display:flex; align-items:center; gap:12px; margin-bottom:4px; margin-top:4px;">
            <div style="font-size:1.30rem; font-weight:800; color:#1C1917; letter-spacing:-0.02em;">
                🏛️ Renta Fija <span style="font-size:0.70rem; font-weight:700; color:#059669; background:#ECFDF5; border:1px solid #A7F3D0; padding:2px 8px; border-radius:999px; margin-left:4px;">PRO</span>
            </div>
            <div style="font-size:0.76rem; color:#78716C; border-left:1px solid #EAE5D9; padding-left:10px;">
                <b>{active_count}</b> Emisiones ({gov_count} Gub. · {corp_count} Corp.) · BCE: {ecb_date_str}
            </div>
        </div>
        """
    )
with hdr_mid:
    st.text_input(
        "Acceso rápido por ISIN o Ticker",
        placeholder="🔎 Saltar a ISIN o Ticker (ej. ES0L02411155, SPGB 10Y, SAN 29)...",
        key="quick_cmd_input",
        on_change=_handle_quick_cmd,
        label_visibility="collapsed",
    )
with hdr_mood:
    st.selectbox(
        "Filtro Global Rating Moody's",
        options=MOODYS_FILTER_OPTIONS,
        key="filter_moodys_global",
        label_visibility="collapsed",
        help="Filtra globalmente todas las vistas por Rating Moody's (Aaa a Caa1)",
    )
with hdr_right:
    t_c1, t_c2 = st.columns(2)
    with t_c1:
        st.toggle("💶 Solo EUR", key="filter_eur_only", help="Filtra emisiones en euros (sin riesgo divisa)")
    with t_c2:
        st.toggle("👤 Minorista", key="filter_retail_only", help="Filtra bonos accesibles desde 1.000 €")

st.radio(
    "Módulo Activo",
    options=MODULES_LIST,
    key="active_module",
    horizontal=True,
    label_visibility="collapsed",
)

st.write("")


def format_bond_label(b_id: str) -> str:
    r = df_universe[df_universe["id"] == b_id].iloc[0]
    isin_val = r.get("isin", "") if "isin" in r and pd.notnull(r.get("isin")) else ""
    isin_txt = f"  ·  ISIN: {isin_val}" if isin_val else ""
    m_rtg = r.get("moodys_rating", r.get("rating", ""))
    return (
        f"{r.get('flag', '🏳️')} {r.get('name', b_id)}{isin_txt}  ·  "
        f"Moody's: {m_rtg}  ·  Plazo: {r.get('maturity_human', '')}  ·  TIR {float(r.get('ytm_pct', 0.0)):.2f}%  ·  {r.get('currency', 'EUR')}"
    )


# ==============================================================================
# FRAGMENTO REACTIVO ULTRA-FLUIDO: SIMULADOR VISUAL SIMPLIFICADO
# ==============================================================================
def _set_sim_cap(val: int) -> None:
    st.session_state["sim_capital_eur"] = val


def _set_sim_hor(h_txt: str) -> None:
    st.session_state["sim_horizon_label"] = h_txt


def _set_sim_rate(sh_bps: int, sp_bps: int = 0) -> None:
    st.session_state["sim_rate_shift_bps"] = sh_bps
    st.session_state["sim_spread_shift_bps"] = sp_bps


@st.fragment
def render_interactive_simulator_fragment(bond: pd.Series) -> None:
    """
    Simulador Visual Simplificado en 3 pasos claros con comparativa visual de barras
    (Tu Bono vs. Cuenta Remunerada vs. Inflación) y curva de P&L interactiva (<20ms).
    """
    sim_left, sim_right = st.columns([1.0, 1.4])

    with sim_left:
        with st.container(border=True):
            st.markdown("##### 💶 1. Importe a Invertir (€)")
            b_5k, b_10k, b_25k, b_50k, b_100k = st.columns(5)
            b_5k.button("5k €", on_click=_set_sim_cap, args=(5000,), width="stretch")
            b_10k.button("10k €", on_click=_set_sim_cap, args=(10000,), width="stretch")
            b_25k.button("25k €", on_click=_set_sim_cap, args=(25000,), width="stretch")
            b_50k.button("50k €", on_click=_set_sim_cap, args=(50000,), width="stretch")
            b_100k.button("100k €", on_click=_set_sim_cap, args=(100000,), width="stretch")

            capital_eur = st.number_input(
                "Capital (€)",
                min_value=1000,
                max_value=5000000,
                value=int(st.session_state["sim_capital_eur"]),
                step=1000,
                label_visibility="collapsed",
            )
            st.session_state["sim_capital_eur"] = capital_eur

            st.markdown("##### ⏱️ 2. Horizonte Temporal")
            h_cols = st.columns(5)
            h_labels = ["6 Meses", "1 Año", "3 Años", "5 Años", "Vencimiento"]
            for col_h, h_txt in zip(h_cols, h_labels):
                col_h.button(h_txt, key=f"btn_h_{h_txt}", on_click=_set_sim_hor, args=(h_txt,), width="stretch")

            st.markdown("##### 🌡️ 3. Escenario de Tipos de Interés")
            m_c1, m_c2, m_c3 = st.columns(3)
            m_c1.button("📉 Bajada (-100 pb)", key="sim_m_piv", on_click=_set_sim_rate, args=(-100, 0), width="stretch")
            m_c2.button("⚖️ Sin Cambios (0 pb)", key="sim_m_base", on_click=_set_sim_rate, args=(0, 0), width="stretch")
            m_c3.button("📈 Subida (+100 pb)", key="sim_m_inf", on_click=_set_sim_rate, args=(100, 0), width="stretch")

            rate_shift_bps = st.slider(
                "Variación de Tipos del Mercado (pb):",
                min_value=-200,
                max_value=200,
                value=int(np.clip(st.session_state["sim_rate_shift_bps"], -200, 200)),
                step=10,
            )
            st.session_state["sim_rate_shift_bps"] = rate_shift_bps

            with st.expander("⚙️ Ajustes Avanzados (Reinversión y Spread)", expanded=False):
                reinv_chk = st.checkbox(
                    "🔄 Reinvertir cupones (Interés Compuesto)",
                    value=st.session_state["sim_reinvest"],
                )
                st.session_state["sim_reinvest"] = reinv_chk
                spread_shift_bps = st.slider(
                    "Variación adicional Spread Crédito (pb):",
                    min_value=-100,
                    max_value=150,
                    value=int(st.session_state["sim_spread_shift_bps"]),
                    step=5,
                )
                st.session_state["sim_spread_shift_bps"] = spread_shift_bps

    # Mapeo de horizonte numérico
    h_choice = st.session_state["sim_horizon_label"]
    mat_years = float(bond["maturity_years"])
    if h_choice == "6 Meses":
        horizon_sim = min(0.5, mat_years)
    elif h_choice == "1 Año":
        horizon_sim = min(1.0, mat_years)
    elif h_choice == "2 Años":
        horizon_sim = min(2.0, mat_years)
    elif h_choice == "3 Años":
        horizon_sim = min(3.0, mat_years)
    elif h_choice == "5 Años":
        horizon_sim = min(5.0, mat_years)
    else:
        horizon_sim = mat_years

    reinv_yield = float(bond["ytm_pct"]) / 100.0 if st.session_state["sim_reinvest"] else 0.0
    spread_shift_val = float(st.session_state.get("sim_spread_shift_bps", 0.0))

    sim_res = CreditEngine.simulate_investment_scenario(
        investment_amount=float(capital_eur),
        clean_price=float(bond["clean_price"]),
        coupon_rate=float(bond["coupon_rate"]),
        mod_dur=float(bond["mod_duration"]),
        conv=float(bond["convexity"]),
        rolldown_pct=float(bond["rolldown_1y_pct"]),
        delta_yield_pct=float(rate_shift_bps) / 100.0,
        horizon_years=horizon_sim,
        reinvestment_yield=reinv_yield,
        delta_spread_bps=spread_shift_val,
    )

    final_cap = float(capital_eur) + float(sim_res["total_profit_eur"])

    # Comparativa frente a Cuenta Remunerada (2.50% TAE) e Inflación (2.00%)
    depo_gross_eur = float(capital_eur) * ((1.0 + 0.025) ** horizon_sim - 1.0)
    depo_net_eur = CreditEngine.calculate_spanish_savings_tax(depo_gross_eur)["net_profit_eur"]
    infl_erosion_eur = float(capital_eur) * ((1.0 + 0.020) ** horizon_sim - 1.0)

    bond_net_eur = float(sim_res["net_after_tax_profit_eur"])
    max_ref = max(abs(bond_net_eur), abs(depo_net_eur), abs(infl_erosion_eur), 100.0)
    bar_bond_w = int(np.clip((max(bond_net_eur, 0.0) / max_ref) * 100.0, 6.0, 100.0))
    bar_depo_w = int(np.clip((depo_net_eur / max_ref) * 100.0, 6.0, 100.0))
    bar_infl_w = int(np.clip((infl_erosion_eur / max_ref) * 100.0, 6.0, 100.0))

    with sim_right:
        profit_color = "#34D399" if sim_res["total_profit_eur"] >= 0 else "#FB7185"
        profit_sign = "+" if sim_res["total_profit_eur"] >= 0 else ""
        h_display = f"{horizon_sim:.1f} AÑOS" if horizon_sim >= 1.0 else "6 MESES"
        tot_shock_bps = int(round(rate_shift_bps + spread_shift_val))

        st.html(
            f"""
            <div class="hero-wealth-card" style="margin-bottom:10px;">
                <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; border-bottom:1px solid #292524; padding-bottom:10px; margin-bottom:12px;">
                    <div>
                        <div style="font-size:0.68rem; font-weight:700; color:#38BDF8; text-transform:uppercase; letter-spacing:0.06em;">
                            RESULTADO ESTIMADO ({h_display}) · ESCENARIO {tot_shock_bps:+d} PB
                        </div>
                        <div style="font-size:1.25rem; font-weight:800; color:#FFFFFF; margin-top:2px;">
                            Capital Final: <span style="font-family:'JetBrains Mono',monospace;">{final_cap:,.0f} €</span>
                        </div>
                        <div style="font-size:0.76rem; color:#A8A29E; margin-top:2px;">
                            Limpio en cuenta (tras IRPF): <b style="color:#34D399; font-family:'JetBrains Mono',monospace;">{bond_net_eur:+,.0f} €</b> · Cupones: <b>+{sim_res['coupons_eur'] + sim_res.get('reinvestment_eur', 0.0):,.0f} €</b>
                        </div>
                    </div>
                    <div style="text-align:right;">
                        <div style="font-size:0.65rem; font-weight:700; color:#A8A29E; text-transform:uppercase;">GANANCIA BRUTA</div>
                        <div style="font-family:'JetBrains Mono',monospace; font-size:1.55rem; font-weight:800; color:{profit_color}; line-height:1.1;">
                            {profit_sign}{sim_res['total_profit_eur']:,.0f} €
                        </div>
                        <div style="font-size:0.76rem; font-weight:700; color:{profit_color};">
                            {profit_sign}{sim_res['total_return_pct']:.2f}% ({sim_res['annualized_return_pct']:.2f}% / año)
                        </div>
                    </div>
                </div>

                <div style="font-size:0.68rem; font-weight:700; color:#A8A29E; text-transform:uppercase; margin-bottom:6px;">
                    COMPARATIVA VISUAL DE GANANCIA NETA ({h_display})
                </div>
                <div style="display:flex; flex-direction:column; gap:6px;">
                    <div>
                        <div style="display:flex; justify-content:space-between; font-size:0.74rem; margin-bottom:2px;">
                            <span style="color:#FAF8F5; font-weight:700;">🟢 Este Bono (Neto IRPF)</span>
                            <span style="font-family:'JetBrains Mono',monospace; color:#34D399; font-weight:800;">{bond_net_eur:+,.0f} €</span>
                        </div>
                        <div style="width:100%; height:7px; background:rgba(255,255,255,0.08); border-radius:999px; overflow:hidden;">
                            <div style="width:{bar_bond_w}%; height:100%; background:#10B981; border-radius:999px;"></div>
                        </div>
                    </div>
                    <div>
                        <div style="display:flex; justify-content:space-between; font-size:0.74rem; margin-bottom:2px;">
                            <span style="color:#A8A29E;">🔵 Cuenta Remunerada Media (2,5% TAE Neto)</span>
                            <span style="font-family:'JetBrains Mono',monospace; color:#60A5FA; font-weight:700;">+{depo_net_eur:,.0f} €</span>
                        </div>
                        <div style="width:100%; height:7px; background:rgba(255,255,255,0.08); border-radius:999px; overflow:hidden;">
                            <div style="width:{bar_depo_w}%; height:100%; background:#3B82F6; border-radius:999px;"></div>
                        </div>
                    </div>
                    <div>
                        <div style="display:flex; justify-content:space-between; font-size:0.74rem; margin-bottom:2px;">
                            <span style="color:#A8A29E;">🟠 Inflación Estimada (2,0% anual)</span>
                            <span style="font-family:'JetBrains Mono',monospace; color:#FBBF24; font-weight:700;">+{infl_erosion_eur:,.0f} €</span>
                        </div>
                        <div style="width:100%; height:7px; background:rgba(255,255,255,0.08); border-radius:999px; overflow:hidden;">
                            <div style="width:{bar_infl_w}%; height:100%; background:#F59E0B; border-radius:999px;"></div>
                        </div>
                    </div>
                </div>
            </div>
            """
        )

        with st.container(border=True):
            st.markdown(f"##### 📊 Mapa Visual de Beneficio / Pérdida según Tipos ({h_display})")
            shifts_grid = np.linspace(-200.0, 200.0, 41)
            pnl_grid_eur = []
            for sh in shifts_grid:
                s_out = CreditEngine.simulate_investment_scenario(
                    investment_amount=float(capital_eur),
                    clean_price=float(bond["clean_price"]),
                    coupon_rate=float(bond["coupon_rate"]),
                    mod_dur=float(bond["mod_duration"]),
                    conv=float(bond["convexity"]),
                    rolldown_pct=float(bond["rolldown_1y_pct"]),
                    delta_yield_pct=float(sh) / 100.0,
                    horizon_years=horizon_sim,
                    reinvestment_yield=reinv_yield,
                    delta_spread_bps=spread_shift_val,
                )
                pnl_grid_eur.append(s_out["total_profit_eur"])

            fig_scen = go.Figure()
            fig_scen.add_trace(
                go.Scatter(
                    x=shifts_grid,
                    y=pnl_grid_eur,
                    mode="lines",
                    name="Beneficio (€)",
                    line=dict(color="#059669", width=3.0, shape="spline"),
                    fill="tozeroy",
                    fillcolor="rgba(5, 150, 105, 0.08)",
                    hovertemplate="Variación Tipos: %{x:+.0f} pb<br>Resultado: %{y:+,.0f} €<extra></extra>",
                )
            )
            curr_shift = float(rate_shift_bps)
            curr_profit = float(sim_res["total_profit_eur"])
            fig_scen.add_trace(
                go.Scatter(
                    x=[curr_shift],
                    y=[curr_profit],
                    mode="markers+text",
                    name="Tu Escenario",
                    marker=dict(size=12, color="#D97706", line=dict(width=2, color="#1C1917")),
                    text=[f"{curr_profit:+,.0f} €"],
                    textposition="top center",
                    hovertemplate="<b>Tu Escenario</b><br>Tipos: %{x:+.0f} pb<br>Resultado: %{y:+,.0f} €<extra></extra>",
                )
            )
            be_val = float(bond["breakeven_bps"])
            if -200.0 <= be_val <= 200.0:
                fig_scen.add_vline(
                    x=be_val,
                    line_width=1.5,
                    line_dash="dash",
                    line_color="#DC2626",
                    annotation_text=f"Límite 0€ (+{be_val:.0f} pb)",
                    annotation_position="bottom right",
                    annotation_font=dict(size=9, color="#DC2626"),
                )
            fig_scen.add_hline(y=0, line_width=1, line_color="#94A3B8", line_dash="solid")

            apply_terminal_chart_theme(fig_scen, height=215)
            fig_scen.update_layout(
                yaxis_title="Ganancia / Pérdida (€)",
                xaxis_title="Movimiento de Tipos (pb)",
                showlegend=False,
            )
            st.plotly_chart(fig_scen, width="stretch")


# ==============================================================================
# VISTA 1: ANALIZADOR & SIMULADOR VISUAL (TODO DE UN VISTAZO)
# ==============================================================================
if st.session_state["active_module"] == MODULES_LIST[0]:

    filt_c, mood_c, sel_c = st.columns([1.05, 1.05, 2.3])
    with filt_c:
        cat_choice = st.selectbox(
            "Categoría",
            options=[
                "🌍 Todo el Universo",
                "🇪🇸 España (Letras, Bonos e IBEX)",
                "🏛️ Deuda Soberana (Estados)",
                "🏦 Grandes Bancos & Seguros",
                "⚡ Energía, Redes & Utilities",
                "⚡ Corto Plazo (≤ 1 Año)",
            ],
            index=0,
            label_visibility="collapsed",
        )
    with mood_c:
        moodys_choice_m1 = st.selectbox(
            "Rating Moody's",
            options=MOODYS_FILTER_OPTIONS,
            index=0,
            label_visibility="collapsed",
        )

    df_pool_m1 = df_filtered_global.copy()
    if cat_choice == "🇪🇸 España (Letras, Bonos e IBEX)":
        df_pool_m1 = df_pool_m1[df_pool_m1["country"].str.contains("España", case=False)]
    elif cat_choice == "🏛️ Deuda Soberana (Estados)":
        df_pool_m1 = df_pool_m1[df_pool_m1["category_label"] == "Gubernamental"]
    elif cat_choice == "🏦 Grandes Bancos & Seguros":
        df_pool_m1 = df_pool_m1[df_pool_m1["sector"].str.contains("Financiero|Banca|Seguros", case=False)]
    elif cat_choice == "⚡ Energía, Redes & Utilities":
        df_pool_m1 = df_pool_m1[df_pool_m1["sector"].str.contains("Energía|Utilities|Gas|Redes|Petróleo", case=False)]
    elif cat_choice == "⚡ Corto Plazo (≤ 1 Año)":
        df_pool_m1 = df_pool_m1[df_pool_m1["maturity_years"] <= 1.0]

    df_pool_m1 = filter_by_moodys(df_pool_m1, moodys_choice_m1)

    if df_pool_m1.empty:
        st.warning("No hay emisiones para esa combinación de filtros; mostrando todo el universo activo.")
        df_pool_m1 = df_filtered_global.copy()

    pool_ids = df_pool_m1["id"].tolist()
    if st.session_state["selected_bond_id"] not in pool_ids:
        st.session_state["selected_bond_id"] = pool_ids[0]

    with sel_c:
        picked_bond_id = st.selectbox(
            "Activo Seleccionado",
            options=pool_ids,
            index=pool_ids.index(st.session_state["selected_bond_id"]),
            format_func=format_bond_label,
            label_visibility="collapsed",
        )
        st.session_state["selected_bond_id"] = picked_bond_id

    bond = df_universe[df_universe["id"] == st.session_state["selected_bond_id"]].iloc[0]

    # --- 1. TARJETA VISUAL DE IDENTIDAD + ANILLO DE SCORE + BROKERS ---
    is_eur = bond["currency"] == "EUR"
    fx_txt = "EUR Sin FX" if is_eur else f"FX ({bond['currency']})"
    fx_cls = "m-pill-emerald" if is_eur else "m-pill-amber"
    fair_p = float(bond.get("fair_price", bond["clean_price"]))
    upside_p = float(bond.get("price_upside_pct", 0.0))
    upside_col = "#059669" if upside_p >= 0 else "#DC2626"
    hero_ring_svg = render_score_ring_svg(int(bond["global_score"]))

    b_hdr_c1, b_hdr_c2 = st.columns([3.45, 0.95])
    with b_hdr_c1:
        st.html(
            f"""
            <div class="bento-card" style="padding:12px 18px; margin-bottom:10px;">
                <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
                    <div style="display:flex; align-items:center; gap:14px;">
                        <div>{hero_ring_svg}</div>
                        <div>
                            <div style="display:flex; align-items:center; gap:7px; flex-wrap:wrap;">
                                <span style="font-size:1.3rem; line-height:1;">{bond['flag']}</span>
                                <span style="font-size:1.16rem; font-weight:800; color:#1C1917;">{bond['name']}</span>
                                <span class="m-pill {bond['verdict_cls']}">{bond['verdict_badge']}</span>
                                <span class="m-pill m-pill-stone">Moody's {bond['moodys_rating']}</span>
                                <span class="m-pill m-pill-stone">{bond['maturity_human']}</span>
                                <span class="m-pill {fx_cls}">{fx_txt}</span>
                            </div>
                            <div style="font-size:0.76rem; color:#64748B; margin-top:4px;">
                                ISIN: <b style="font-family:'JetBrains Mono',monospace; color:#0369A1; background:#F0F9FF; padding:2px 7px; border-radius:5px; border:1px solid #BAE6FD; user-select:all;">{bond.get('isin', 'N/A')}</b>
                                · Cotización: <b>{bond['clean_price']:.2f}%</b> vs Valor Justo: <b>{fair_p:.2f}%</b> (<span style="color:{upside_col}; font-weight:700;">{upside_p:+.2f}%</span>)
                            </div>
                        </div>
                    </div>
                    <div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap;">
                        <a href="https://traderepublic.com/" target="_blank" style="text-decoration:none;"><span class="m-pill m-pill-emerald" style="cursor:pointer;">Trade Republic ↗</span></a>
                        <a href="https://es.scalable.capital/" target="_blank" style="text-decoration:none;"><span class="m-pill m-pill-sky" style="cursor:pointer;">Scalable ↗</span></a>
                        <a href="https://myinvestor.es/" target="_blank" style="text-decoration:none;"><span class="m-pill m-pill-amber" style="cursor:pointer;">MyInvestor ↗</span></a>
                    </div>
                </div>
            </div>
            """
        )
    with b_hdr_c2:
        st.button(
            "💼 + Añadir a Cartera",
            key=f"bento_add_{bond['id']}",
            on_click=add_to_portfolio,
            args=(bond["id"],),
            width="stretch",
        )

    # --- 2. CUATRO KPI CARDS VISUALES CON BARRA DE NIVEL ---
    kpi_c1, kpi_c2, kpi_c3, kpi_c4 = st.columns(4)
    w_tir = int(np.clip(float(bond["net_irpf_yield_pct"]) * 22.0, 12.0, 100.0))
    w_cpn = int(np.clip(float(bond["coupon_pct"]) * 20.0, 10.0, 100.0))
    w_cush = int(np.clip(float(bond["breakeven_bps"]) * 0.9, 10.0, 100.0))
    w_dur = int(np.clip(float(bond["mod_duration"]) * 8.0, 8.0, 100.0))

    with kpi_c1:
        st.html(
            f"""
            <div class="bento-card">
                <div style="font-size:0.70rem; font-weight:700; color:#78716C; text-transform:uppercase;">Rentabilidad Neta (IRPF)</div>
                <div style="font-family:'JetBrains Mono',monospace; font-size:1.75rem; font-weight:800; color:#059669; margin-top:2px;">
                    {bond['net_irpf_yield_pct']:.2f}%
                </div>
                <div class="meter-track"><div class="meter-fill" style="width:{w_tir}%; background:#059669;"></div></div>
                <div style="font-size:0.71rem; color:#78716C; margin-top:5px;">
                    TIR Bruta: <b style="color:#1C1917;">{bond['ytm_pct']:.2f}%</b> · Alpha: <b>{int(round(bond['alpha_spread_bps'])):+d} pb</b>
                </div>
            </div>
            """
        )
    with kpi_c2:
        st.html(
            f"""
            <div class="bento-card">
                <div style="font-size:0.70rem; font-weight:700; color:#78716C; text-transform:uppercase;">Rentas por cada 10.000 €</div>
                <div style="font-family:'JetBrains Mono',monospace; font-size:1.75rem; font-weight:800; color:#1C1917; margin-top:2px;">
                    +{(10000 * float(bond['coupon_rate'])):,.0f} €<span style="font-size:0.82rem; color:#78716C;">/año</span>
                </div>
                <div class="meter-track"><div class="meter-fill" style="width:{w_cpn}%; background:#8C6239;"></div></div>
                <div style="font-size:0.71rem; color:#78716C; margin-top:5px;">
                    Cupón fijo: <b style="color:#1C1917;">{bond['coupon_pct']:.2f}%</b> ({bond['frequency']} cobro/año)
                </div>
            </div>
            """
        )
    with kpi_c3:
        st.html(
            f"""
            <div class="bento-card">
                <div style="font-size:0.70rem; font-weight:700; color:#78716C; text-transform:uppercase;">Escudo Anti-Subida Tipos</div>
                <div style="font-family:'JetBrains Mono',monospace; font-size:1.75rem; font-weight:800; color:#0284C7; margin-top:2px;">
                    +{bond['breakeven_bps']:.0f} pb
                </div>
                <div class="meter-track"><div class="meter-fill" style="width:{w_cush}%; background:#0284C7;"></div></div>
                <div style="font-size:0.71rem; color:#78716C; margin-top:5px;">
                    Subida máxima en 1 año sin perder dinero
                </div>
            </div>
            """
        )
    with kpi_c4:
        st.html(
            f"""
            <div class="bento-card">
                <div style="font-size:0.70rem; font-weight:700; color:#78716C; text-transform:uppercase;">Sensibilidad (Duración)</div>
                <div style="font-family:'JetBrains Mono',monospace; font-size:1.75rem; font-weight:800; color:#4338CA; margin-top:2px;">
                    {bond['mod_duration']:.2f} <span style="font-size:0.85rem; font-weight:600; color:#78716C;">años</span>
                </div>
                <div class="meter-track"><div class="meter-fill" style="width:{w_dur}%; background:#4338CA;"></div></div>
                <div style="font-size:0.71rem; color:#78716C; margin-top:5px;">
                    Riesgo <b style="color:#1C1917;">{bond['risk_badge']}</b> · Si tipos +1% → <b>{-bond['mod_duration']:+.1f}%</b>
                </div>
            </div>
            """
        )

    # --- 3. SIMULADOR VISUAL INTERACTIVO ---
    st.write("")
    render_interactive_simulator_fragment(bond)

    # --- 4. RADIOGRAFÍA VISUAL EN 3 COLUMNAS (SIN PESTAÑAS OCULTAS) ---
    st.write("")
    v_col1, v_col2, v_col3 = st.columns([1.15, 1.05, 1.05])

    with v_col1:
        p_val_col = "#059669" if bond["pillar_val"] >= 65 else ("#D97706" if bond["pillar_val"] >= 45 else "#DC2626")
        p_cush_col = "#059669" if bond["pillar_cushion"] >= 60 else ("#D97706" if bond["pillar_cushion"] >= 40 else "#DC2626")
        p_solv_col = "#059669" if bond["pillar_solvency"] >= 70 else ("#D97706" if bond["pillar_solvency"] >= 50 else "#DC2626")
        p_eff_col = "#059669" if bond["pillar_efficiency"] >= 65 else ("#D97706" if bond["pillar_efficiency"] >= 45 else "#DC2626")
        p_carr_col = "#059669" if bond["pillar_carry"] >= 65 else ("#D97706" if bond["pillar_carry"] >= 45 else "#DC2626")

        st.html(
            f"""
            <div class="bento-card" style="padding:16px 18px;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
                    <span style="font-size:0.86rem; font-weight:800; color:#1C1917;">🏛️ Semáforo Cuantitativo 5D</span>
                    <span class="m-pill {bond['verdict_cls']}">{bond['verdict_badge_short']} ({bond['global_score']}/100)</span>
                </div>
                <div class="pillar-row">
                    <span>1. Precio / Valor Relativo ({int(round(bond['alpha_spread_bps'])):+d} pb)</span>
                    <div><b>{bond['pillar_val']}%</b><div class="pillar-track"><div class="pillar-fill" style="width:{bond['pillar_val']}%; background:{p_val_col};"></div></div></div>
                </div>
                <div class="pillar-row">
                    <span>2. Escudo Anti-Tipos (+{bond['breakeven_bps']:.0f} pb)</span>
                    <div><b>{bond['pillar_cushion']}%</b><div class="pillar-track"><div class="pillar-fill" style="width:{bond['pillar_cushion']}%; background:{p_cush_col};"></div></div></div>
                </div>
                <div class="pillar-row">
                    <span>3. Solvencia Emisor (Moody's {bond['moodys_rating']})</span>
                    <div><b>{bond['pillar_solvency']}%</b><div class="pillar-track"><div class="pillar-fill" style="width:{bond['pillar_solvency']}%; background:{p_solv_col};"></div></div></div>
                </div>
                <div class="pillar-row">
                    <span>4. Eficiencia Rentabilidad/Riesgo</span>
                    <div><b>{bond['pillar_efficiency']}%</b><div class="pillar-track"><div class="pillar-fill" style="width:{bond['pillar_efficiency']}%; background:{p_eff_col};"></div></div></div>
                </div>
                <div class="pillar-row">
                    <span>5. Retorno Neto Limpio ({bond['net_irpf_yield_pct']:.2f}%)</span>
                    <div><b>{bond['pillar_carry']}%</b><div class="pillar-track"><div class="pillar-fill" style="width:{bond['pillar_carry']}%; background:{p_carr_col};"></div></div></div>
                </div>
                <div style="margin-top:10px; padding-top:10px; border-top:1px solid #EAE5D9; font-size:0.76rem; color:#44403C; line-height:1.45;">
                    <div>✅ <b>Punto fuerte:</b> {bond['thesis_pros']}</div>
                    <div style="margin-top:4px;">⚠️ <b>A vigilar:</b> {bond['thesis_cons']}</div>
                </div>
            </div>
            """
        )

    with v_col2:
        with st.container(border=True):
            st.markdown(f"##### 📅 Calendario de Cobros ({st.session_state['sim_capital_eur']:,.0f} €)")
            sim_cap_f = float(st.session_state["sim_capital_eur"])
            nominal_f = sim_cap_f / (float(bond["clean_price"]) / 100.0)
            eng_f = BondRiskEngine(
                coupon_rate=float(bond["coupon_rate"]),
                maturity=float(bond["maturity_years"]),
                freq=int(bond["frequency"]),
                face_value=float(nominal_f),
            )
            t_f = eng_f.cf_times
            cfs_f = eng_f.cfs
            if eng_f.is_zero:
                c_arr = np.array([float(cfs_f[0]) - float(nominal_f)])
                p_arr = np.array([float(nominal_f)])
            else:
                c_arr = np.full_like(cfs_f, float(nominal_f) * float(bond["coupon_rate"]) / max(int(bond["frequency"]), 1))
                p_arr = cfs_f - c_arr

            fig_cf_tab = go.Figure()
            fig_cf_tab.add_trace(go.Bar(x=t_f, y=c_arr, name="Cupones (€)", marker_color="#059669"))
            fig_cf_tab.add_trace(go.Bar(x=t_f, y=p_arr, name="Principal (€)", marker_color="#8C6239"))
            fig_cf_tab.update_layout(
                barmode="stack",
                barcornerradius=5,
                height=245,
                margin=dict(l=6, r=6, t=12, b=6),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                xaxis_title="Años hasta el cobro",
                yaxis_title="Importe (€)",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            apply_terminal_chart_theme(fig_cf_tab, 245)
            st.plotly_chart(fig_cf_tab, width="stretch")

    with v_col3:
        with st.container(border=True):
            df_issuer_peers = df_universe[df_universe["issuer"] == bond["issuer"]].sort_values("maturity_years")
            if len(df_issuer_peers) >= 2:
                df_p = df_issuer_peers
                l_title = f"📈 Curva de {bond['name'].split(' ')[0]}"
            else:
                df_p = df_universe[(df_universe["country"] == bond["country"]) & (df_universe["type"] == bond["type"])].sort_values("maturity_years")
                l_title = f"📈 Curva {bond['country']} ({bond['type']})"

            st.markdown(f"##### {l_title}")
            p_colors = ["#D97706" if pid == bond["id"] else "#059669" for pid in df_p["id"]]
            p_sizes = [13 if pid == bond["id"] else 7 for pid in df_p["id"]]

            fig_p = go.Figure()
            fig_p.add_trace(
                go.Scatter(
                    x=df_p["maturity_years"],
                    y=df_p["ytm_pct"],
                    mode="lines+markers+text",
                    text=df_p["maturity_human"],
                    textposition="top center",
                    marker=dict(size=p_sizes, color=p_colors, line=dict(width=1.5, color="#1C1917")),
                    line=dict(color="#78716C", width=2.2, shape="spline"),
                    hovertemplate="<b>%{customdata}</b><br>Plazo: %{x}a<br>TIR: %{y:.2f}%<extra></extra>",
                    customdata=df_p["name"],
                )
            )
            apply_terminal_chart_theme(fig_p, 245)
            fig_p.update_layout(
                xaxis_title="Plazo (Años)",
                yaxis_title="TIR Anual (%)",
                showlegend=False,
            )
            st.plotly_chart(fig_p, width="stretch")

    with st.expander("🔬 Ver Ficha Técnica Institucional (Spreads, Prelación y Sensibilidad KRD)", expanded=False):
        m_c1, m_c2 = st.columns([1.2, 1.0])
        with m_c1:
            sp_df = pd.DataFrame(
                [
                    {"Indicador": "Código ISIN (Broker)", "Valor": f"{bond.get('isin', 'N/A')}", "Lectura": "Identificador oficial en Trade Republic / Brokers"},
                    {"Indicador": "G-Spread (vs Gobierno)", "Valor": f"{bond['g_spread_bps']:+.1f} pb", "Lectura": "Prima sobre deuda pública de igual plazo"},
                    {"Indicador": "Z-Spread (Descuento Curva)", "Valor": f"{bond['z_spread_bps']:+.1f} pb", "Lectura": "Spread constante sobre la curva cupón cero"},
                    {"Indicador": "Alpha de Valoración", "Valor": f"{int(round(bond['alpha_spread_bps'])):+d} pb", "Lectura": f"Diferencial frente a TIR Justa ({bond['fair_ytm_pct']:.2f}%)"},
                    {"Indicador": "Pérdida Esperada (EL)", "Valor": f"-{bond['expected_loss_bps']:.1f} pb", "Lectura": f"Prob. Impago {bond['pd_annual_pct']:.2f}% × Recobro {bond['recovery_rate_pct']:.0f}%"},
                ]
            )
            st.dataframe(sp_df, width="stretch", hide_index=True)
        with m_c2:
            try:
                b_eng_krd = BondRiskEngine(float(bond["coupon_rate"]), float(bond["maturity_years"]), int(bond["frequency"]), 100.0)
                nss_f = nss_ust_model.get_spot_curve if bond["currency"] == "USD" else nss_ecb_model.get_spot_curve
                krds_dict = b_eng_krd.key_rate_durations(nss_f, key_tenors=(1.0, 2.0, 5.0, 10.0, 30.0))
                df_krd = pd.DataFrame([
                    {"Tramo": "1Y", "KRD": round(krds_dict.get("KRD_1Y", 0.0), 2)},
                    {"Tramo": "2Y", "KRD": round(krds_dict.get("KRD_2Y", 0.0), 2)},
                    {"Tramo": "5Y", "KRD": round(krds_dict.get("KRD_5Y", 0.0), 2)},
                    {"Tramo": "10Y", "KRD": round(krds_dict.get("KRD_10Y", 0.0), 2)},
                    {"Tramo": "30Y", "KRD": round(krds_dict.get("KRD_30Y", 0.0), 2)},
                ])
                fig_krd = go.Figure(go.Bar(
                    x=df_krd["Tramo"],
                    y=df_krd["KRD"],
                    marker_color="#059669",
                    text=[f"{v:.2f}a" for v in df_krd["KRD"]],
                    textposition="outside",
                ))
                apply_terminal_chart_theme(fig_krd, 200)
                fig_krd.update_layout(yaxis_title="Sensibilidad KRD (años)")
                st.plotly_chart(fig_krd, width="stretch")
            except Exception:
                st.info("Sensibilidad KRD no aplicable.")


# ==============================================================================
# VISTA 2: RADAR DE OPORTUNIDADES (MAPA VISUAL DE BURBUJAS + PODIO)
# ==============================================================================
elif st.session_state["active_module"] == MODULES_LIST[1]:
    op_top_c1, op_top_c2, op_top_c3 = st.columns([1.15, 2.2, 1.15])
    with op_top_c1:
        st.markdown("##### 🏆 Radar Visual de Mejores Bonos")
    with op_top_c2:
        hor_filter_op = st.radio(
            "Filtro de Plazo",
            options=[
                "🌍 Todos los Plazos",
                "⚡ Corto Plazo (≤ 2 Años)",
                "⚖️ Medio Plazo (2 a 7 Años)",
                "🏛️ Largo Plazo (> 7 Años)",
            ],
            index=0,
            horizontal=True,
            label_visibility="collapsed",
        )
    with op_top_c3:
        moodys_filter_op = st.selectbox(
            "Rating Moody's",
            options=MOODYS_FILTER_OPTIONS,
            index=0,
            key="op_moodys_filter",
            label_visibility="collapsed",
        )

    df_rank = df_filtered_global.copy()
    if "Corto Plazo" in hor_filter_op:
        df_rank = df_rank[df_rank["maturity_years"] <= 2.0].copy()
    elif "Medio Plazo" in hor_filter_op:
        df_rank = df_rank[(df_rank["maturity_years"] > 2.0) & (df_rank["maturity_years"] <= 7.0)].copy()
    elif "Largo Plazo" in hor_filter_op:
        df_rank = df_rank[df_rank["maturity_years"] > 7.0].copy()

    df_rank = filter_by_moodys(df_rank, moodys_filter_op)

    if df_rank.empty:
        st.warning("No hay emisiones para esa combinación de plazo y rating Moody's; mostrando todo el universo.")
        df_rank = df_filtered_global.copy()

    best_global = df_rank.sort_values(by=["global_score", "sharpe_ratio"], ascending=[False, False]).iloc[0]
    best_yield = df_rank.sort_values(by="ytm_pct", ascending=False).iloc[0]
    best_safe = df_rank.sort_values(by=["mod_duration", "var_95_pct"], ascending=[True, True]).iloc[0]

    # Podio de 3 Campeones
    p1, p2, p3 = st.columns(3)
    for col_obj, item, badge_title, accent_hex, btn_key in [
        (p1, best_global, "🥇 MEJOR EQUILIBRIO GLOBAL", "#059669", "pod_gl"),
        (p2, best_yield, "💰 MAYOR RENTABILIDAD ANUAL", "#D97706", "pod_yl"),
        (p3, best_safe, "🛡️ MÁS ESTABLE Y SEGURO", "#2563EB", "pod_sf"),
    ]:
        with col_obj:
            ring_html = render_score_ring_svg(int(item["global_score"]))
            st.html(
                f"""
                <div class="bento-card" style="border-top:4px solid {accent_hex};">
                    <div style="display:flex; justify-content:space-between; align-items:flex-start;">
                        <div>
                            <span style="font-size:0.68rem; font-weight:800; color:{accent_hex}; letter-spacing:0.05em;">{badge_title}</span>
                            <div style="font-size:1.05rem; font-weight:800; color:#1C1917; margin-top:4px;">{item['flag']} {item['name']}</div>
                            <div style="font-size:0.74rem; color:#78716C; margin-top:2px;">{item['maturity_human']} · Moody's <b>{item['moodys_rating']}</b> · ISIN: <b style="font-family:'JetBrains Mono',monospace; color:#0369A1; background:#F0F9FF; padding:1px 5px; border-radius:4px;">{item.get('isin', 'N/A')}</b></div>
                        </div>
                        <div>{ring_html}</div>
                    </div>
                    <div style="display:flex; justify-content:space-between; margin-top:12px; padding-top:10px; border-top:1px solid #EAE5D9;">
                        <div>
                            <div style="font-size:0.64rem; color:#78716C; font-weight:700;">TIR BRUTA</div>
                            <div style="font-family:'JetBrains Mono',monospace; font-size:1.15rem; font-weight:800; color:#059669;">{item['ytm_pct']:.2f}%</div>
                        </div>
                        <div>
                            <div style="font-size:0.64rem; color:#78716C; font-weight:700;">TIR NETA</div>
                            <div style="font-family:'JetBrains Mono',monospace; font-size:1.15rem; font-weight:800; color:#1C1917;">{item['net_irpf_yield_pct']:.2f}%</div>
                        </div>
                        <div>
                            <div style="font-size:0.64rem; color:#78716C; font-weight:700;">ALPHA</div>
                            <div style="font-family:'JetBrains Mono',monospace; font-size:1.15rem; font-weight:800; color:#0284C7;">{int(round(item['alpha_spread_bps'])):+d} pb</div>
                        </div>
                        <div>
                            <div style="font-size:0.64rem; color:#78716C; font-weight:700;">DURACIÓN</div>
                            <div style="font-family:'JetBrains Mono',monospace; font-size:1.15rem; font-weight:800; color:#2563EB;">{item['mod_duration']:.2f}a</div>
                        </div>
                    </div>
                </div>
                """
            )
            b_p1, b_p2 = st.columns([1.3, 0.9])
            with b_p1:
                st.button(
                    "Simular ➜",
                    key=btn_key,
                    on_click=navigate_to_bond,
                    args=(item["id"],),
                    width="stretch",
                )
            with b_p2:
                st.button(
                    "+ Cartera",
                    key=f"pod_add_{item['id']}",
                    on_click=add_to_portfolio,
                    args=(item["id"],),
                    width="stretch",
                )

    st.write("")

    # Vista Visual Dividida: Mapa Interactivo de Oportunidades (Izquierda) + Selección Top (Derecha)
    map_col, list_col = st.columns([1.22, 1.18])

    with map_col:
        with st.container(border=True):
            st.markdown("##### 🗺️ Mapa Visual Rentabilidad vs. Duración (Tamaño = Puntuación)")
            st.caption("Las burbujas verdes más altas y situadas a la izquierda ofrecen mayor rentabilidad con menor riesgo de tipos.")
            df_map = df_rank.copy()
            df_map["bubble_sz"] = np.clip(df_map["global_score"] * 0.30, 8.0, 28.0)
            fig_opp = px.scatter(
                df_map,
                x="mod_duration",
                y="ytm_pct",
                color="verdict_category",
                size="bubble_sz",
                hover_name="name",
                hover_data={"isin": True, "moodys_rating": True, "maturity_human": True, "net_irpf_yield_pct": ":.2f", "alpha_spread_bps": True, "bubble_sz": False},
                color_discrete_map={
                    "Compra Convincente": "#059669",
                    "Compra Selectiva": "#0284C7",
                    "Neutral": "#6366F1",
                    "Precaución": "#D97706",
                    "Desaconsejado": "#DC2626",
                },
                labels={
                    "mod_duration": "Sensibilidad / Duración (Años)",
                    "ytm_pct": "Rentabilidad Anual TIR (%)",
                    "verdict_category": "Dictamen",
                },
            )
            fig_opp.update_traces(marker=dict(line=dict(width=1, color="#1C1917")))
            apply_terminal_chart_theme(fig_opp, 460)
            fig_opp.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
            st.plotly_chart(fig_opp, width="stretch")

    with list_col:
        with st.container(border=True):
            rank_mode = st.selectbox(
                "Categoría de Ranking:",
                options=[
                    "⭐ Top Mejores Bonos (Mayor Puntuación Global)",
                    "🛡️ Mejor Rating Moody's (Aaa ➜ Caa1)",
                    "💎 Más Infravalorados (Mayor Alpha Positivo)",
                    "🏛️ Mejores Letras y Deuda Pública",
                    "🏢 Mejores Bonos Corporativos Sólidos (IG)",
                    "🚨 Bonos Caros / Desaconsejados (Evitar)",
                ],
                index=0,
                label_visibility="collapsed",
            )

            if "Moody's" in rank_mode:
                df_top_list = df_rank.sort_values(by=["moodys_rank", "global_score"], ascending=[True, False]).head(6)
                is_avoid = False
            elif "Infravalorados" in rank_mode:
                df_top_list = df_rank.sort_values(by=["alpha_spread_bps", "ytm_pct"], ascending=[False, False]).head(6)
                is_avoid = False
            elif "Pública" in rank_mode:
                df_top_list = df_rank[df_rank["type"] == "Pública"].sort_values(by=["global_score", "ytm_pct"], ascending=[False, False]).head(6)
                is_avoid = False
            elif "Corporativos" in rank_mode:
                df_top_list = df_rank[df_rank["category_label"] == "Corporativo IG"].sort_values(by=["global_score", "ytm_pct"], ascending=[False, False]).head(6)
                is_avoid = False
            elif "Evitar" in rank_mode:
                df_top_list = df_rank.sort_values(by=["alpha_spread_bps", "breakeven_bps"], ascending=[True, True]).head(6)
                is_avoid = True
            else:
                df_top_list = df_rank.sort_values(by=["global_score", "sharpe_ratio"], ascending=[False, False]).head(6)
                is_avoid = False

            for idx, (_, r_row) in enumerate(df_top_list.iterrows(), start=1):
                rc1, rc2 = st.columns([3.5, 1.0])
                bar_col = "#DC2626" if is_avoid else ("#059669" if r_row["global_score"] >= 75 else "#0284C7")
                with rc1:
                    st.html(
                        f"""
                        <div style="background:#FBF9F5; border:1px solid #EAE5D9; border-left:4px solid {bar_col}; border-radius:10px; padding:8px 12px; margin-bottom:6px;">
                            <div style="display:flex; justify-content:space-between; align-items:center;">
                                <div style="font-weight:800; font-size:0.88rem; color:#1C1917;">
                                    #{idx} {r_row['flag']} {r_row['name']} <span style="font-weight:600; color:#78716C; font-size:0.75rem;">({r_row['maturity_human']})</span>
                                </div>
                                <div style="font-family:'JetBrains Mono',monospace; font-weight:800; font-size:0.95rem; color:#059669;">
                                    TIR {r_row['ytm_pct']:.2f}%
                                </div>
                            </div>
                            <div style="display:flex; justify-content:space-between; align-items:center; font-size:0.72rem; color:#78716C; margin-top:3px;">
                                <span>Moody's: <b style="color:#1C1917;">{r_row['moodys_rating']}</b> · ISIN: <b style="font-family:'JetBrains Mono',monospace; color:#0369A1;">{r_row.get('isin', 'N/A')}</b> · Alpha: <b>{int(round(r_row['alpha_spread_bps'])):+d} pb</b></span>
                                <span>Score: <b>{r_row['global_score']}/100</b></span>
                            </div>
                        </div>
                        """
                    )
                with rc2:
                    st.button(
                        "Abrir ➜",
                        key=f"rk_btn_{idx}_{r_row['id']}",
                        on_click=navigate_to_bond,
                        args=(r_row["id"],),
                        width="stretch",
                    )


# ==============================================================================
# VISTA 3: CONSTRUCTOR VISUAL DE CARTERA
# ==============================================================================
elif st.session_state["active_module"] == MODULES_LIST[2]:
    def _apply_portfolio_preset(bond_list: List[str]) -> None:
        st.session_state["portfolio_bonds"] = bond_list

    # 1. Cestas en 1 Clic
    pr1, pr2, pr3, pr4, pr5, pr6 = st.columns(6)
    pr1.button(
        "🌟 Equilibrada",
        on_click=_apply_portfolio_preset,
        args=(["SOV-ESP-3Y", "SOV-ESP-5Y", "CORP-SAN-2029", "CORP-IBE-2028-3.5Y", "SOV-DEU-2Y"],),
        width="stretch",
    )
    pr2.button(
        "🛡️ Soberana Segura",
        on_click=_apply_portfolio_preset,
        args=(["SOV-DEU-2Y", "SOV-DEU-5Y", "SOV-ESP-3Y", "SOV-ESP-10Y", "SOV-FRA-5Y"],),
        width="stretch",
    )
    pr3.button(
        "🚀 Rentas Altas",
        on_click=_apply_portfolio_preset,
        args=(["CORP-SAN-2029", "CORP-BBVA-2030-5Y", "CORP-REP-2028", "CORP-SAN-2031-7Y", "CORP-IBE-2033-8Y"],),
        width="stretch",
    )
    pr4.button(
        "⚡ Liquidez Corto",
        on_click=_apply_portfolio_preset,
        args=(["SOV-ESP-3M", "SOV-ESP-6M", "SOV-ESP-1Y", "SOV-DEU-6M", "CORP-SAN-2026-1Y"],),
        width="stretch",
    )
    pr5.button(
        "🪜 Escalera 1-10Y",
        on_click=_apply_portfolio_preset,
        args=(["SOV-ESP-1Y", "SOV-ESP-3Y", "SOV-ESP-5Y", "SOV-ESP-7Y", "SOV-ESP-10Y"],),
        width="stretch",
    )
    pr6.button(
        "💎 Top Alpha",
        on_click=_apply_portfolio_preset,
        args=(
            df_filtered_global.sort_values(by=["global_score", "alpha_spread_bps"], ascending=[False, False])["id"].head(5).tolist(),
        ),
        width="stretch",
    )

    # 2. Barra de Configuración Limpia
    cfg_c1, cfg_c2 = st.columns([1.25, 2.75])
    with cfg_c1:
        with st.container(border=True):
            port_cap = st.number_input(
                "💶 Capital Total de Cartera (€):",
                min_value=1000,
                max_value=10000000,
                value=int(st.session_state["portfolio_capital_eur"]),
                step=5000,
            )
            st.session_state["portfolio_capital_eur"] = float(port_cap)

            alloc_mode = st.selectbox(
                "🧠 Modo de Reparto:",
                options=[
                    "⚖️ Equitativa (Mismo importe por bono)",
                    "🧠 Optimizador Cuantitativo (Max Score & Alpha)",
                    "🏋️ Barbell (50% Corto Plazo + 50% Largo Plazo)",
                    "🎯 Duración Objetivo (Inmunización)",
                    "✍️ Manual por Bono (€)",
                ],
                index=0,
            )

            target_dur_val = float(st.session_state["target_port_dur"])
            if "Duración Objetivo" in alloc_mode:
                target_dur_val = st.slider(
                    "Duración Objetivo (años):",
                    min_value=0.5,
                    max_value=15.0,
                    value=float(st.session_state["target_port_dur"]),
                    step=0.25,
                )
                st.session_state["target_port_dur"] = target_dur_val

    with cfg_c2:
        with st.container(border=True):
            avail_ids = df_filtered_global["id"].tolist()
            cur_sel = [b for b in st.session_state["portfolio_bonds"] if b in avail_ids]
            selected_b_ids = st.multiselect(
                "📋 Bonos incluidos en tu cartera:",
                options=avail_ids,
                default=cur_sel,
                format_func=format_bond_label,
            )
            st.session_state["portfolio_bonds"] = selected_b_ids

    if not selected_b_ids:
        st.info("💡 Pulsa cualquiera de las 6 cestas superiores o elige bonos en el desplegable para ver el análisis visual.")
    else:
        n_bonds = len(selected_b_ids)
        bonds_objs = [df_universe[df_universe["id"] == b_id].iloc[0] for b_id in selected_b_ids]
        positions = []

        if "Manual" in alloc_mode:
            with st.expander("⚖️ Ajustar Importe por Bono (€)", expanded=True):
                custom_cols = st.columns(min(n_bonds, 3))
                default_slice = port_cap / n_bonds
                for idx_b, b_row in enumerate(bonds_objs):
                    b_id = b_row["id"]
                    with custom_cols[idx_b % 3]:
                        c_amt = st.number_input(
                            f"{b_row['flag']} {b_row['name']} (€)",
                            min_value=100.0,
                            max_value=float(port_cap * 2),
                            value=float(st.session_state.get(f"port_amt_{b_id}", default_slice)),
                            step=500.0,
                            key=f"input_port_amt_{b_id}",
                        )
                        st.session_state[f"port_amt_{b_id}"] = c_amt
                        positions.append({"id": b_id, "amount_eur": c_amt, "bond": b_row})
        else:
            strat_code = (
                "max_sharpe"
                if "Optimizador" in alloc_mode
                else ("barbell" if "Barbell" in alloc_mode else ("target_duration" if "Duración Objetivo" in alloc_mode else "equal"))
            )
            positions = CreditEngine.optimize_portfolio_weights(
                bonds_objs, total_capital=port_cap, strategy=strat_code, target_duration=target_dur_val
            )

        p_analytics = CreditEngine.calculate_portfolio_analytics(positions, total_capital=port_cap)

        # 4 KPIs Visuales
        pk1, pk2, pk3, pk4 = st.columns(4)
        with pk1:
            st.html(
                f"""
                <div class="bento-card">
                    <div style="font-size:0.70rem; font-weight:700; color:#78716C; text-transform:uppercase;">TIR Media Cartera</div>
                    <div style="font-family:'JetBrains Mono',monospace; font-size:1.7rem; font-weight:800; color:#059669; margin-top:4px;">
                        {p_analytics['weighted_ytm_pct']:.2f}%
                    </div>
                    <div class="meter-track"><div class="meter-fill" style="width:{int(np.clip(p_analytics['weighted_ytm_pct']*20, 10, 100))}%; background:#059669;"></div></div>
                    <div style="font-size:0.72rem; color:#78716C; margin-top:6px;">
                        Neta IRPF: <b style="color:#1C1917;">{p_analytics['weighted_net_ytm_pct']:.2f}%</b> · Score: <b>{p_analytics['weighted_global_score']}/100</b>
                    </div>
                </div>
                """
            )
        with pk2:
            st.html(
                f"""
                <div class="bento-card">
                    <div style="font-size:0.70rem; font-weight:700; color:#78716C; text-transform:uppercase;">Duración & Escudo</div>
                    <div style="font-family:'JetBrains Mono',monospace; font-size:1.7rem; font-weight:800; color:#2563EB; margin-top:4px;">
                        {p_analytics['weighted_mod_duration']:.2f}a <span style="font-size:0.82rem; font-weight:700; color:#059669;">(+{p_analytics['portfolio_breakeven_bps']:.0f} pb)</span>
                    </div>
                    <div class="meter-track"><div class="meter-fill" style="width:{int(np.clip(p_analytics['weighted_mod_duration']*10, 10, 100))}%; background:#2563EB;"></div></div>
                    <div style="font-size:0.72rem; color:#78716C; margin-top:6px;">
                        Sensibilidad: <b style="color:#1C1917;">{p_analytics['portfolio_dv01_eur']:,.0f} € por pb</b>
                    </div>
                </div>
                """
            )
        with pk3:
            st.html(
                f"""
                <div class="bento-card">
                    <div style="font-size:0.70rem; font-weight:700; color:#78716C; text-transform:uppercase;">Rentas Anuales (Cupones)</div>
                    <div style="font-family:'JetBrains Mono',monospace; font-size:1.7rem; font-weight:800; color:#1C1917; margin-top:4px;">
                        +{p_analytics['annual_coupon_eur']:,.0f} €
                    </div>
                    <div class="meter-track"><div class="meter-fill" style="width:70%; background:#8C6239;"></div></div>
                    <div style="font-size:0.72rem; color:#78716C; margin-top:6px;">
                        Limpio IRPF: <b style="color:#059669;">+{p_analytics['net_annual_coupon_eur']:,.0f} €/año</b> ({p_analytics['net_annual_coupon_eur']/12:,.0f} €/mes)
                    </div>
                </div>
                """
            )
        with pk4:
            st.html(
                f"""
                <div class="bento-card">
                    <div style="font-size:0.70rem; font-weight:700; color:#78716C; text-transform:uppercase;">Riesgo & Diversificación</div>
                    <div style="font-family:'JetBrains Mono',monospace; font-size:1.7rem; font-weight:800; color:#1C1917; margin-top:4px;">
                        {len(positions)} <span style="font-size:0.86rem; font-weight:600; color:#78716C;">emisiones</span>
                    </div>
                    <div class="meter-track"><div class="meter-fill" style="width:{int(np.clip(len(positions)*16, 15, 100))}%; background:#059669;"></div></div>
                    <div style="font-size:0.72rem; color:#78716C; margin-top:6px;">
                        Pérdida Esp.: <b>-{p_analytics['expected_loss_bps']:.1f} pb</b> · Diversif.: <b>{p_analytics['effective_n_assets']:.1f}x</b>
                    </div>
                </div>
                """
            )

        st.write("")

        # 3 Gráficos Visuales en Paralelo
        g_c1, g_c2, g_c3 = st.columns([1.35, 0.95, 1.15])

        with g_c1:
            with st.container(border=True):
                st.markdown("##### 📅 Escalera de Cobros Anuales (€)")
                df_cf = pd.DataFrame(p_analytics["cf_ladder"])
                fig_ladder = go.Figure()
                fig_ladder.add_trace(go.Bar(x=df_cf["Año"], y=df_cf["Cupones"], name="Cupones (€)", marker_color="#059669"))
                fig_ladder.add_trace(go.Bar(x=df_cf["Año"], y=df_cf["Amortización"], name="Principal (€)", marker_color="#8C6239"))
                fig_ladder.update_layout(
                    barmode="stack",
                    barcornerradius=5,
                    height=270,
                    margin=dict(l=10, r=10, t=15, b=10),
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                )
                apply_terminal_chart_theme(fig_ladder, 270)
                st.plotly_chart(fig_ladder, width="stretch")

        with g_c2:
            with st.container(border=True):
                st.markdown("##### 🌍 Reparto por País")
                df_ctry = pd.DataFrame(list(p_analytics["country_alloc"].items()), columns=["País", "Capital"])
                fig_ctry = px.pie(
                    df_ctry,
                    names="País",
                    values="Capital",
                    hole=0.58,
                    color_discrete_sequence=["#059669", "#8C6239", "#2563EB", "#D97706", "#64748B", "#EC4899"],
                )
                fig_ctry.update_layout(
                    height=270,
                    margin=dict(l=5, r=5, t=15, b=10),
                    paper_bgcolor="rgba(0,0,0,0)",
                    legend=dict(orientation="h", yanchor="bottom", y=-0.15, xanchor="center", x=0.5),
                )
                st.plotly_chart(fig_ctry, width="stretch")

        with g_c3:
            with st.container(border=True):
                st.markdown("##### ⚡ Impacto de Tipos en 1 Año (€)")
                df_stress = pd.DataFrame(p_analytics["stress_scenarios"])
                fig_st = go.Figure(go.Bar(
                    x=df_stress["Escenario"],
                    y=df_stress["Retorno Total 1Y (€)"],
                    marker_color=["#059669" if v >= 0 else "#E11D48" for v in df_stress["Retorno Total 1Y (€)"]],
                    text=[f"{v:+,.0f}€" for v in df_stress["Retorno Total 1Y (€)"]],
                    textposition="outside",
                ))
                apply_terminal_chart_theme(fig_st, 270)
                fig_st.update_layout(yaxis_title="Resultado 1Y (€)")
                st.plotly_chart(fig_st, width="stretch")

        # Tabla Visual de Posiciones con Barra de Peso
        with st.container(border=True):
            st.markdown(f"##### 📑 Resumen de tu Cartera ({len(positions)} bonos)")
            table_rows = []
            for p in positions:
                b = p["bond"]
                amt = p["amount_eur"]
                w_pct = (amt / p_analytics["total_invested"]) * 100.0
                table_rows.append({
                    "Activo": f"{b['flag']} {b['name']}",
                    "ISIN (Broker)": b.get("isin", "N/A"),
                    "Plazo": b["maturity_human"],
                    "Moody's": b["moodys_rating"],
                    "Inversión (€)": round(amt, 0),
                    "Peso (%)": round(w_pct, 1),
                    "TIR Neta (%)": round(float(b["net_irpf_yield_pct"]), 2),
                    "Score": int(b["global_score"]),
                })
            df_table = pd.DataFrame(table_rows)
            st.dataframe(
                df_table,
                column_config={
                    "Peso (%)": st.column_config.ProgressColumn("Peso (%)", min_value=0, max_value=100, format="%.1f%%"),
                    "Score": st.column_config.ProgressColumn("Score (0-100)", min_value=0, max_value=100, format="%d/100"),
                },
                width="stretch",
                hide_index=True,
            )


# ==============================================================================
# VISTA 4: COMPARADOR VISUAL CARA A CARA (A vs. B)
# ==============================================================================
elif st.session_state["active_module"] == MODULES_LIST[3]:
    cp_c1, cp_c2 = st.columns(2)

    pool_comp = df_filtered_global["id"].tolist()
    if st.session_state["comp_bond_a"] not in pool_comp:
        st.session_state["comp_bond_a"] = pool_comp[0]
    if st.session_state["comp_bond_b"] not in pool_comp:
        st.session_state["comp_bond_b"] = pool_comp[min(1, len(pool_comp) - 1)]

    with cp_c1:
        sel_a = st.selectbox(
            "🟢 Selecciona Activo A:",
            options=pool_comp,
            index=pool_comp.index(st.session_state["comp_bond_a"]),
            format_func=format_bond_label,
            key="sel_comp_a",
        )
        st.session_state["comp_bond_a"] = sel_a
        b_a = df_universe[df_universe["id"] == sel_a].iloc[0]

    with cp_c2:
        sel_b = st.selectbox(
            "🔵 Selecciona Activo B:",
            options=pool_comp,
            index=pool_comp.index(st.session_state["comp_bond_b"]),
            format_func=format_bond_label,
            key="sel_comp_b",
        )
        st.session_state["comp_bond_b"] = sel_b
        b_b = df_universe[df_universe["id"] == sel_b].iloc[0]

    # Veredicto Visual Directo
    score_diff = int(b_a["global_score"] - b_b["global_score"])
    tir_diff = float(b_a["net_irpf_yield_pct"] - b_b["net_irpf_yield_pct"])
    cush_diff = int(round(b_a["breakeven_bps"] - b_b["breakeven_bps"]))

    if b_a["global_score"] > b_b["global_score"] + 2:
        verdict_msg = f"<b>Ganador: {b_a['flag']} {b_a['name']}</b> (+{score_diff} pts de Score). Rinde <b>{tir_diff:+.2f}%</b> neto anual extra y ofrece <b>{cush_diff:+d} pb</b> de escudo frente al Activo B."
        v_color = "#059669"
        v_badge = "🏆 MEJOR OPCIÓN: ACTIVO A"
    elif b_b["global_score"] > b_a["global_score"] + 2:
        verdict_msg = f"<b>Ganador: {b_b['flag']} {b_b['name']}</b> (+{abs(score_diff)} pts de Score). Rinde <b>{-tir_diff:+.2f}%</b> neto anual extra y ofrece <b>{-cush_diff:+d} pb</b> de escudo frente al Activo A."
        v_color = "#2563EB"
        v_badge = "🏆 MEJOR OPCIÓN: ACTIVO B"
    else:
        verdict_msg = "<b>Empate Técnico:</b> Ambos bonos presentan una relación rentabilidad/riesgo muy similar. Elige el de menor duración si buscas estabilidad."
        v_color = "#6366F1"
        v_badge = "⚖️ EMPATE TÉCNICO"

    st.html(
        f"""
        <div style="background:#FFFFFF; border:1px solid #EAE5D9; border-left:6px solid {v_color}; border-radius:14px; padding:12px 18px; margin-bottom:12px; display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px;">
            <div style="font-size:0.9rem; color:#1C1917;">{verdict_msg}</div>
            <span class="m-pill" style="background:{v_color}18; color:{v_color}; border:1px solid {v_color}40; font-weight:800; font-size:0.76rem;">{v_badge}</span>
        </div>
        """
    )

    # Tarjetas Visuales Cara a Cara
    comp_col_a, comp_col_b = st.columns(2)
    for col_t, b_item, tag_t, acc_col in [
        (comp_col_a, b_a, "ACTIVO A", "#059669"),
        (comp_col_b, b_b, "ACTIVO B", "#2563EB"),
    ]:
        with col_t:
            ring_c = render_score_ring_svg(int(b_item["global_score"]))
            st.html(
                f"""
                <div class="bento-card" style="border-top:4px solid {acc_col};">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <div>
                            <span style="font-size:0.68rem; font-weight:800; color:{acc_col};">{tag_t} · {b_item['maturity_human']} · Moody's {b_item['moodys_rating']}</span>
                            <div style="font-size:1.08rem; font-weight:800; color:#1C1917; margin-top:2px;">{b_item['flag']} {b_item['name']}</div>
                            <div style="font-size:0.74rem; color:#78716C; margin-top:2px;">
                                ISIN: <b style="font-family:'JetBrains Mono',monospace; color:#0369A1; background:#F0F9FF; padding:1px 6px; border-radius:4px;">{b_item.get('isin', 'N/A')}</b>
                            </div>
                        </div>
                        <div>{ring_c}</div>
                    </div>
                    <div style="margin-top:12px; display:grid; grid-template-columns: 1fr 1fr 1fr; gap:8px;">
                        <div style="background:#FBF9F5; border:1px solid #EAE5D9; padding:7px 9px; border-radius:8px; text-align:center;">
                            <div style="font-size:0.64rem; color:#78716C; font-weight:700;">TIR NETA</div>
                            <div style="font-family:'JetBrains Mono',monospace; font-size:1.18rem; font-weight:800; color:#059669;">{b_item['net_irpf_yield_pct']:.2f}%</div>
                        </div>
                        <div style="background:#FBF9F5; border:1px solid #EAE5D9; padding:7px 9px; border-radius:8px; text-align:center;">
                            <div style="font-size:0.64rem; color:#78716C; font-weight:700;">DURACIÓN</div>
                            <div style="font-family:'JetBrains Mono',monospace; font-size:1.18rem; font-weight:800; color:#2563EB;">{b_item['mod_duration']:.2f}a</div>
                        </div>
                        <div style="background:#FBF9F5; border:1px solid #EAE5D9; padding:7px 9px; border-radius:8px; text-align:center;">
                            <div style="font-size:0.64rem; color:#78716C; font-weight:700;">COLCHÓN</div>
                            <div style="font-family:'JetBrains Mono',monospace; font-size:1.18rem; font-weight:800; color:#0284C7;">+{b_item['breakeven_bps']:.0f} pb</div>
                        </div>
                    </div>
                </div>
                """
            )

    st.write("")
    rad_col, pnl_col = st.columns([1.0, 1.25])
    with rad_col:
        with st.container(border=True):
            st.markdown("##### 🕸️ Radar Visual 5D (A vs. B)")
            cats_5d = ["Valor/Alpha", "Escudo Tipos", "Solvencia", "Eficiencia", "Retorno Neto"]
            vals_a = [int(b_a["pillar_val"]), int(b_a["pillar_cushion"]), int(b_a["pillar_solvency"]), int(b_a["pillar_efficiency"]), int(b_a["pillar_carry"])]
            vals_b = [int(b_b["pillar_val"]), int(b_b["pillar_cushion"]), int(b_b["pillar_solvency"]), int(b_b["pillar_efficiency"]), int(b_b["pillar_carry"])]

            fig_rad = go.Figure()
            fig_rad.add_trace(go.Scatterpolar(
                r=vals_a + [vals_a[0]],
                theta=cats_5d + [cats_5d[0]],
                fill="toself",
                name=f"A: {b_a['name']}",
                line=dict(color="#059669", width=2.5),
                fillcolor="rgba(5, 150, 105, 0.16)",
            ))
            fig_rad.add_trace(go.Scatterpolar(
                r=vals_b + [vals_b[0]],
                theta=cats_5d + [cats_5d[0]],
                fill="toself",
                name=f"B: {b_b['name']}",
                line=dict(color="#2563EB", width=2.5),
                fillcolor="rgba(37, 99, 235, 0.14)",
            ))
            fig_rad.update_layout(
                polar=dict(radialaxis=dict(visible=True, range=[0, 100], gridcolor="#EAE5D9")),
                height=290,
                margin=dict(l=28, r=28, t=24, b=20),
                paper_bgcolor="rgba(0,0,0,0)",
                legend=dict(orientation="h", yanchor="bottom", y=1.04, xanchor="center", x=0.5),
            )
            st.plotly_chart(fig_rad, width="stretch")

    with pnl_col:
        with st.container(border=True):
            st.markdown("##### 📈 Comparativa de Ganancias / Pérdidas a 1 Año (-200 a +200 pb)")
            sh_vec = np.linspace(-200.0, 200.0, 41)
            cap_duel = float(st.session_state["sim_capital_eur"])
            pnl_a_vec = [
                CreditEngine.simulate_investment_scenario(
                    cap_duel, float(b_a["clean_price"]), float(b_a["coupon_rate"]), float(b_a["mod_duration"]), float(b_a["convexity"]), float(b_a["rolldown_1y_pct"]), s / 100.0, 1.0
                )["total_profit_eur"]
                for s in sh_vec
            ]
            pnl_b_vec = [
                CreditEngine.simulate_investment_scenario(
                    cap_duel, float(b_b["clean_price"]), float(b_b["coupon_rate"]), float(b_b["mod_duration"]), float(b_b["convexity"]), float(b_b["rolldown_1y_pct"]), s / 100.0, 1.0
                )["total_profit_eur"]
                for s in sh_vec
            ]
            fig_duel_pnl = go.Figure()
            fig_duel_pnl.add_trace(go.Scatter(x=sh_vec, y=pnl_a_vec, mode="lines", name=f"A: {b_a['name']}", line=dict(color="#059669", width=3.0)))
            fig_duel_pnl.add_trace(go.Scatter(x=sh_vec, y=pnl_b_vec, mode="lines", name=f"B: {b_b['name']}", line=dict(color="#2563EB", width=3.0, dash="dash")))
            fig_duel_pnl.add_hline(y=0, line_width=1, line_color="#94A3B8")
            apply_terminal_chart_theme(fig_duel_pnl, 290)
            fig_duel_pnl.update_layout(
                xaxis_title="Variación de Tipos (pb)",
                yaxis_title=f"Resultado 1Y ({cap_duel:,.0f} €)",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            st.plotly_chart(fig_duel_pnl, width="stretch")


# ==============================================================================
# VISTA 5: CURVAS SOBERANAS & CATÁLOGO VISUAL ISIN
# ==============================================================================
elif st.session_state["active_module"] == MODULES_LIST[4]:
    df_sov = get_sovereign_yield_curves().copy()
    deu_10y = float(df_sov[df_sov["iso"] == "DEU"]["10Y"].iloc[0])
    df_sov["Prima 10Y vs Alemania (pb)"] = ((df_sov["10Y"] - deu_10y) * 100.0).round(0).astype(int)

    # 1. Gráficos Visuales de Curvas Soberanas y Primas de Riesgo
    g_left, g_right = st.columns([1.25, 1.0])
    tenor_cols = ["3M", "6M", "1Y", "2Y", "3Y", "5Y", "7Y", "10Y", "15Y", "30Y"]
    tenor_years = [0.25, 0.50, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 15.0, 30.0]

    with g_left:
        with st.container(border=True):
            chosen_countries = st.multiselect(
                "📈 Curvas de Tipos Soberanas por País (3M a 30Y):",
                options=df_sov["country"].tolist(),
                default=["Alemania", "España", "Francia", "Italia", "Estados Unidos"],
            )
            fig_sov = go.Figure()
            for c_name in chosen_countries:
                c_row = df_sov[df_sov["country"] == c_name].iloc[0]
                y_vals = [float(c_row[c]) for c in tenor_cols]
                fig_sov.add_trace(
                    go.Scatter(
                        x=tenor_years,
                        y=y_vals,
                        mode="lines+markers",
                        name=f"{c_name} ({c_row['currency']})",
                        line=dict(width=2.8, shape="spline"),
                    )
                )
            apply_terminal_chart_theme(fig_sov, 290)
            fig_sov.update_layout(
                xaxis_title="Plazo (Años)",
                yaxis_title="Rentabilidad Anual (%)",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            st.plotly_chart(fig_sov, width="stretch")

    with g_right:
        with st.container(border=True):
            st.markdown("##### 🛡️ Prima de Riesgo Soberana 10Y vs. Alemania (pb)")
            df_eur_sov = df_sov[df_sov["currency"] == "EUR"].sort_values("Prima 10Y vs Alemania (pb)", ascending=True)
            fig_sp = go.Figure(
                go.Bar(
                    x=df_eur_sov["Prima 10Y vs Alemania (pb)"],
                    y=df_eur_sov["country"],
                    orientation="h",
                    marker_color=["#059669" if v <= 45 else ("#D97706" if v <= 110 else "#E11D48") for v in df_eur_sov["Prima 10Y vs Alemania (pb)"]],
                    text=[f"{int(v):+d} pb" for v in df_eur_sov["Prima 10Y vs Alemania (pb)"]],
                    textposition="outside",
                )
            )
            apply_terminal_chart_theme(fig_sp, 330)
            fig_sp.update_layout(xaxis_title="Prima de Riesgo 10Y (pb)", yaxis_title="")
            st.plotly_chart(fig_sp, width="stretch")

    # 2. Catálogo Visual Interactivo de las 228 Emisiones con ISIN
    with st.container(border=True):
        st.markdown("##### 🔍 Buscador Visual de Bonos y Códigos ISIN (Trade Republic / Brokers)")
        fc1, fc2, fc3, fc4, fc5 = st.columns([1.4, 0.95, 1.05, 0.95, 0.95])
        with fc1:
            q_text = st.text_input(
                "Buscar por ISIN, País o Emisor",
                placeholder="🔎 Buscar ISIN, España, Alemania, Santander...",
                label_visibility="collapsed",
            )
        with fc2:
            sel_cat = st.selectbox(
                "Categoría",
                options=["Todas las Categorías", "Gubernamental", "Corporativo IG", "Corporativo High Yield"],
                index=0,
                label_visibility="collapsed",
            )
        with fc3:
            sel_moodys_cat = st.selectbox(
                "Rating Moody's",
                options=MOODYS_FILTER_OPTIONS,
                index=0,
                key="cat_moodys_filter",
                label_visibility="collapsed",
            )
        with fc4:
            sel_verdict = st.selectbox(
                "Filtro Dictamen",
                options=[
                    "Todos los Dictámenes",
                    "⭐ Solo Compras Recomendadas",
                    "🟢 Solo Compra Convincente",
                    "🚨 Solo Caros / Evitar",
                ],
                index=0,
                label_visibility="collapsed",
            )
        with fc5:
            sel_sort_cat = st.selectbox(
                "Clasificar / Ordenar por",
                options=[
                    "📊 Score Global",
                    "🛡️ Rating Moody's (Aaa ➜ Caa1)",
                    "💰 Mayor TIR Bruta",
                    "⏱️ Menor Duración",
                ],
                index=0,
                key="cat_sort_mode",
                label_visibility="collapsed",
            )

        df_search = df_filtered_global.copy()
        if q_text:
            s_term = q_text.strip().lower()
            df_search = df_search[
                df_search["isin"].str.lower().str.contains(s_term)
                | df_search["name"].str.lower().str.contains(s_term)
                | df_search["issuer"].str.lower().str.contains(s_term)
                | df_search["country"].str.lower().str.contains(s_term)
                | df_search["sector"].str.lower().str.contains(s_term)
                | df_search["moodys_rating"].str.lower().str.contains(s_term)
            ]

        if sel_cat != "Todas las Categorías":
            df_search = df_search[df_search["category_label"] == sel_cat]

        df_search = filter_by_moodys(df_search, sel_moodys_cat)

        if sel_verdict == "⭐ Solo Compras Recomendadas":
            df_search = df_search[df_search["verdict_category"].isin(["Compra Convincente", "Compra Selectiva"])]
        elif sel_verdict == "🟢 Solo Compra Convincente":
            df_search = df_search[df_search["verdict_category"] == "Compra Convincente"]
        elif sel_verdict == "🚨 Solo Caros / Evitar":
            df_search = df_search[df_search["verdict_category"].isin(["Desaconsejado", "Precaución"])]

        if "Moody's" in sel_sort_cat:
            df_search = df_search.sort_values(by=["moodys_rank", "global_score"], ascending=[True, False])
        elif "TIR" in sel_sort_cat:
            df_search = df_search.sort_values(by=["ytm_pct", "global_score"], ascending=[False, False])
        elif "Duración" in sel_sort_cat:
            df_search = df_search.sort_values(by=["mod_duration", "global_score"], ascending=[True, False])
        else:
            df_search = df_search.sort_values(by=["global_score", "ytm_pct"], ascending=[False, False])

        if df_search.empty:
            st.info("No se encontraron emisiones con esos filtros.")
        else:
            df_show = df_search[
                [
                    "flag", "name", "isin", "moodys_rating", "moodys_tier", "verdict_badge_short", "global_score",
                    "maturity_human", "ytm_pct", "net_irpf_yield_pct",
                    "breakeven_bps", "mod_duration"
                ]
            ].copy()
            df_show.columns = [
                "🏳️", "Emisión", "ISIN (Broker)", "Moody's", "Grado Moody's", "Dictamen", "Score",
                "Plazo", "TIR Bruta (%)", "TIR Neta (%)",
                "Escudo (+pb)", "Duración (a)"
            ]

            st.dataframe(
                df_show,
                column_config={
                    "Score": st.column_config.ProgressColumn("Score (0-100)", min_value=0, max_value=100, format="%d/100"),
                    "TIR Bruta (%)": st.column_config.NumberColumn("TIR Bruta", format="%.2f%%"),
                    "TIR Neta (%)": st.column_config.NumberColumn("TIR Neta", format="%.2f%%"),
                    "Escudo (+pb)": st.column_config.NumberColumn("Escudo Tipos", format="+%.0f pb"),
                    "Duración (a)": st.column_config.NumberColumn("Duración", format="%.2f a"),
                },
                width="stretch",
                hide_index=True,
            )

            sc1, sc2, sc3 = st.columns([2.6, 1.0, 1.0])
            with sc1:
                jump_bond = st.selectbox(
                    "Abrir emisión seleccionada:",
                    options=df_search["id"].tolist(),
                    format_func=format_bond_label,
                    label_visibility="collapsed",
                )
            with sc2:
                st.button("Simular Bono ➜", on_click=navigate_to_bond, args=(jump_bond,), width="stretch")
            with sc3:
                st.button("+ Añadir a Cartera", on_click=add_to_portfolio, args=(jump_bond,), width="stretch")
