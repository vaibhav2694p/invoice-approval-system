"""InvoiceFlow — Premium Invoice Approval System
UI-UX Pro Max Design System Applied: Finance/Accounting SaaS Dashboard
Pattern: Data-Dense Dashboard + Clean Admin
Style: Professional Minimal with Warmth
Primary: #0A2540 | Accent: #D4A843 | Success: #059669 | Danger: #DC2626
"""
import os
import logging
import calendar
import base64
import requests
from datetime import datetime, date, timedelta
import streamlit as st
import streamlit.components.v1 as components
import json
import time

logging.getLogger("tornado.websocket").setLevel(logging.CRITICAL)

BACKEND = os.getenv("BACKEND_BASE_URL", "http://192.168.1.56:8000")
API = BACKEND

st.set_page_config(
    page_title="InvoiceFlow — Invoice Approval",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={"Get Help": None, "Report a bug": None, "About": None},
)


# ====================== DESIGN SYSTEM ======================
DS = {
    "colors": {
        "primary": "#0A2540",
        "primary_light": "#1E4A7A",
        "accent": "#D4A843",
        "accent_hover": "#C29B3B",
        "success": "#059669",
        "success_light": "#D1FAE5",
        "danger": "#DC2626",
        "danger_light": "#FEE2E2",
        "warning": "#D97706",
        "warning_light": "#FEF3C7",
        "info": "#2563EB",
        "info_light": "#DBEAFE",
        "purple": "#7C3AED",
        "purple_light": "#EDE9FE",
        "teal": "#0891B2",
        "teal_light": "#CFFAFE",
        "connected": "#10B981",
        "bg": "#F8FAFC",
        "card": "#FFFFFF",
        "card_hover": "#FAFBFC",
        "border": "#E2E8F0",
        "border_hover": "#CBD5E1",
        "text": "#0F172A",
        "text_muted": "#475569",
        "text_light": "#94A3B8",
        "sidebar_bg": "#0A2540",
        "sidebar_bg_end": "#071520",
        "sidebar_text": "#E2E8F0",
        "sidebar_heading": "#FFFFFF",
    },
    "shadows": {
        "xs": "0 1px 2px rgba(0,0,0,0.03)",
        "sm": "0 1px 3px rgba(0,0,0,0.05), 0 1px 2px rgba(0,0,0,0.03)",
        "md": "0 4px 6px -1px rgba(0,0,0,0.07), 0 2px 4px -1px rgba(0,0,0,0.04)",
        "lg": "0 10px 15px -3px rgba(0,0,0,0.08), 0 4px 6px -2px rgba(0,0,0,0.04)",
        "xl": "0 20px 25px -5px rgba(0,0,0,0.1), 0 10px 10px -5px rgba(0,0,0,0.04)",
        "glow": "0 0 0 3px rgba(212,168,67,0.25)",
        "glow_primary": "0 0 0 3px rgba(10,37,64,0.15)",
    },
    "radius": {
        "sm": "6px",
        "md": "10px",
        "lg": "14px",
        "xl": "18px",
        "full": "9999px",
    },
    "spacing": {
        "xs": "4px",
        "sm": "8px",
        "md": "16px",
        "lg": "24px",
        "xl": "32px",
        "2xl": "48px",
    },
    "transitions": {
        "fast": "0.1s ease",
        "base": "0.15s ease",
        "smooth": "0.2s cubic-bezier(0.4, 0, 0.2, 1)",
        "bounce": "0.3s cubic-bezier(0.34, 1.56, 0.64, 1)",
    },
}
C = DS["colors"]
S = DS["shadows"]
R = DS["radius"]
Sp = DS["spacing"]
T = DS["transitions"]


# ====================== Logo Loader ======================
@st.cache_data

def get_logo_data_uri() -> str:
    logo_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "logo.png")
    if os.path.exists(logo_path):
        with open(logo_path, "rb") as f:
            return f"data:image/png;base64,{base64.b64encode(f.read()).decode()}"
    return ""

LOGO_URI = get_logo_data_uri()


# ====================== BRANDED CSS ======================
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

/* ── Base ───────────────────────────────────── */
html, body, [class*="css"] {{
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
    font-size: 14px;
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
}}

.stApp {{
    background: {C["bg"]} !important;
}}
.stApp > header {{
    background: transparent !important;
}}
.stApp > header [data-testid="stDecoration"] {{
    display: none !important;
}}
.stMainBlockContainer {{
    padding-top: 0 !important;
}}
.block-container {{
    padding-top: 1.5rem !important;
}}
[data-testid="stAppViewBlockContainer"] > div:first-child > div:first-child > div:first-child {{
    border-top: 3px solid {C["accent"]};
    padding-top: 0 !important;
}}

/* ── Scrollbar ───────────────────────────────── */
::-webkit-scrollbar {{
    width: 6px; height: 6px;
}}
::-webkit-scrollbar-track {{
    background: transparent;
}}
::-webkit-scrollbar-thumb {{
    background: {C["border"]};
    border-radius: 3px;
}}
::-webkit-scrollbar-thumb:hover {{
    background: {C["text_light"]};
}}

/* ── Typography ────────────────────────────────── */
h1, h2, h3, h4, h5, h6 {{
    color: {C["text"]} !important;
    font-weight: 700 !important;
    letter-spacing: -0.01em;
    line-height: 1.3 !important;
}}

label, .stMarkdown p, .stMarkdown li,
[data-testid="stWidgetLabel"] {{
    color: {C["text"]} !important;
    font-size: 14px !important;
    font-weight: 500 !important;
    letter-spacing: -0.01em;
}}

/* ── Sidebar ─────────────────────────────────── */
section[data-testid="stSidebar"] {{
    background: linear-gradient(180deg, {C["sidebar_bg"]} 0%, {C["sidebar_bg_end"]} 100%) !important;
    border-right: none !important;
    min-width: 260px !important;
}}
section[data-testid="stSidebar"]::-webkit-scrollbar {{
    width: 4px;
}}
section[data-testid="stSidebar"]::-webkit-scrollbar-thumb {{
    background: rgba(255,255,255,0.1);
    border-radius: 2px;
}}
section[data-testid="stSidebar"]::-webkit-scrollbar-thumb:hover {{
    background: rgba(255,255,255,0.2);
}}
section[data-testid="stSidebar"] .stMarkdown p,
section[data-testid="stSidebar"] .stMarkdown li,
section[data-testid="stSidebar"] .stMarkdown h1,
section[data-testid="stSidebar"] .stMarkdown h2,
section[data-testid="stSidebar"] .stMarkdown h3,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] .stRadio label,
section[data-testid="stSidebar"] .stRadio label span,
section[data-testid="stSidebar"] .stRadio label div {{
    color: {C["sidebar_text"]} !important;
}}
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] strong {{
    color: {C["sidebar_heading"]} !important;
}}
section[data-testid="stSidebar"] hr {{
    border-color: rgba(255,255,255,0.08) !important;
    margin: 16px 0 !important;
}}
section[data-testid="stSidebar"] .stTextInput input {{
    background: rgba(255,255,255,0.06) !important;
    color: #FFFFFF !important;
    border: 1px solid rgba(255,255,255,0.1) !important;
    border-radius: {R["md"]} !important;
    transition: {T["smooth"]} !important;
    padding: 10px 14px !important;
    min-height: 44px !important;
    font-size: 14px !important;
}}
section[data-testid="stSidebar"] .stTextInput input:focus {{
    border-color: {C["accent"]} !important;
    box-shadow: {S["glow"]} !important;
    background: rgba(255,255,255,0.1) !important;
}}
section[data-testid="stSidebar"] .stTextInput input::placeholder {{
    color: rgba(255,255,255,0.3) !important;
}}
section[data-testid="stSidebar"] .stButton > button {{
    background: rgba(255,255,255,0.06) !important;
    color: {C["sidebar_text"]} !important;
    border: 1px solid rgba(255,255,255,0.1) !important;
    border-radius: {R["md"]} !important;
    transition: {T["smooth"]} !important;
    padding: 12px 16px !important;
    min-height: 44px !important;
    font-weight: 500 !important;
}}
section[data-testid="stSidebar"] .stButton > button:hover {{
    background: rgba(220,38,38,0.15) !important;
    border-color: rgba(220,38,38,0.3) !important;
    transform: translateY(-1px);
    color: #FCA5A5 !important;
}}

/* ── Sidebar custom classes ───────────────────── */
.sidebar-logo-wrap {{
    text-align: center;
    padding: {Sp["lg"]} {Sp["md"]} {Sp["md"]};
    background: rgba(255,255,255,0.04);
    border-radius: {R["md"]};
    margin-bottom: {Sp["md"]};
    border: 1px solid rgba(255,255,255,0.06);
}}
.sidebar-logo-wrap img {{
    max-width: 100%;
    max-height: 56px;
    filter: brightness(0) invert(1);
    transition: {T["smooth"]};
}}
.sidebar-logo-wrap img:hover {{
    transform: scale(1.04);
}}
.sidebar-brand {{
    color: {C["accent"]} !important;
    font-weight: 700;
}}
.sidebar-profile {{
    display: flex;
    align-items: center;
    gap: 14px;
    padding: 12px;
    background: rgba(255,255,255,0.04);
    border-radius: {R["md"]};
    border: 1px solid rgba(255,255,255,0.06);
    margin-bottom: 8px;
}}
.sidebar-profile-avatar {{
    font-size: 28px;
    width: 44px;
    height: 44px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: rgba(255,255,255,0.08);
    border-radius: {R["full"]};
    flex-shrink: 0;
}}
.sidebar-profile-info {{
    flex: 1;
    min-width: 0;
}}
.sidebar-user-name {{
    color: {C["sidebar_heading"]} !important;
    font-weight: 600;
    font-size: 14px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}}
.sidebar-user-email {{
    color: rgba(255,255,255,0.45);
    font-size: 11px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}}
.sidebar-user-role {{
    color: rgba(255,255,255,0.6);
    font-size: 11px;
    margin-top: 2px;
}}
.sidebar-role-badge {{
    display: inline-block;
    padding: 1px 8px;
    border-radius: 10px;
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.3px;
    background: rgba(212,168,67,0.2);
    color: {C["accent"]};
    text-transform: uppercase;
}}
.sidebar-connected {{
    color: {C["connected"]};
    font-size: 12px;
    padding: 8px 12px;
    background: rgba(16,185,129,0.08);
    border-radius: {R["sm"]};
    border: 1px solid rgba(16,185,129,0.15);
}}
.sidebar-connect-link {{
    display: block;
    text-align: center;
    padding: 10px 16px;
    background: rgba(212,168,67,0.15);
    color: {C["accent"]};
    border-radius: {R["md"]};
    text-decoration: none;
    font-weight: 600;
    font-size: 13px;
    border: 1px solid rgba(212,168,67,0.2);
    transition: {T["smooth"]};
}}
.sidebar-connect-link:hover {{
    background: rgba(212,168,67,0.25);
    color: {C["accent_hover"]};
    border-color: rgba(212,168,67,0.4);
    transform: translateY(-1px);
}}

/* ── Brand Header ────────────────────────────── */
.brand-header {{
    background: linear-gradient(135deg, {C["primary"]} 0%, {C["primary_light"]} 100%);
    padding: 28px 36px;
    border-radius: {R["lg"]};
    color: #FFFFFF;
    margin-bottom: {Sp["lg"]};
    box-shadow: {S["lg"]};
    display: flex;
    align-items: center;
    gap: 24px;
    position: relative;
    overflow: hidden;
}}
.brand-header::before {{
    content: '';
    position: absolute;
    top: 0; right: 0;
    width: 200px; height: 200px;
    background: radial-gradient(circle, rgba(212,168,67,0.15) 0%, transparent 70%);
    border-radius: 50%;
    transform: translate(30%, -30%);
}}
.brand-header img {{
    max-height: 52px;
    background: white;
    padding: 10px 16px;
    border-radius: {R["sm"]};
    box-shadow: {S["md"]};
    transition: {T["smooth"]};
}}
.brand-header img:hover {{
    transform: scale(1.03);
}}
.brand-header .brand-text h1 {{
    margin: 0; font-size: 24px; font-weight: 700;
    letter-spacing: -0.01em; color: #FFFFFF !important;
}}
.brand-header .brand-text p {{
    margin: 6px 0 0; opacity: 0.75; font-size: 12px;
    letter-spacing: 1.5px; text-transform: uppercase;
    color: #FFFFFF !important; font-weight: 500;
}}

/* ── Card ──────────────────────────────────────── */
.card {{
    background: {C["card"]} !important;
    padding: 24px;
    border-radius: {R["lg"]};
    box-shadow: {S["xs"]};
    border: 1px solid {C["border"]};
    margin-bottom: {Sp["md"]};
    transition: {T["smooth"]};
    position: relative;
}}
.card:hover {{
    box-shadow: {S["md"]};
    border-color: {C["border_hover"]};
}}
.calc-preview {{
    background: linear-gradient(135deg, {C["info_light"]}, #DBEAFE) !important;
    border-color: #93C5FD !important;
}}
.calc-label {{
    color: {C["primary_light"]};
}}
.net-payable {{
    color: {C["primary"]};
    font-size: 16px;
}}

/* ── Metric Card ───────────────────────────────── */
.metric {{
    background: {C["card"]} !important;
    padding: 22px 20px 18px;
    border-radius: {R["lg"]};
    border: 1px solid {C["border"]};
    text-align: center;
    transition: {T["smooth"]};
    position: relative;
    overflow: hidden;
}}
.metric:hover {{
    box-shadow: {S["lg"]};
    transform: translateY(-3px);
    border-color: {C["primary"]}22;
}}
.metric::after {{
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    background: {C["primary"]};
    border-radius: {R["lg"]} {R["lg"]} 0 0;
}}
.metric.accent::after {{ background: {C["accent"]}; }}
.metric.success::after {{ background: {C["success"]}; }}
.metric.danger::after {{ background: {C["danger"]}; }}
.metric.warning::after {{ background: {C["warning"]}; }}
.metric h2 {{
    margin: 0; color: {C["text"]} !important;
    font-size: 32px; font-weight: 700;
    letter-spacing: -0.02em;
}}
.metric p {{
    margin: 6px 0 0;
    color: {C["text_muted"]} !important;
    font-size: 11px; font-weight: 600;
    text-transform: uppercase; letter-spacing: 0.5px;
}}

/* ── Status Badges ─────────────────────────────── */
.status {{
    display: inline-block;
    padding: 4px 14px;
    border-radius: {R["full"]};
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.3px;
    text-transform: uppercase;
    border: 1px solid transparent;
    transition: {T["base"]};
}}
.s-Uploaded {{
    background: {C["info_light"]};
    color: {C["info"]};
    border-color: {C["info"]}33;
}}
.s-Pending {{
    background: {C["warning_light"]};
    color: {C["warning"]};
    border-color: {C["warning"]}33;
}}
.s-Approved {{
    background: {C["success_light"]};
    color: {C["success"]};
    border-color: {C["success"]}33;
}}
.s-Rejected {{
    background: {C["danger_light"]};
    color: {C["danger"]};
    border-color: {C["danger"]}33;
}}
.s-Accountant {{
    background: {C["purple_light"]};
    color: {C["purple"]};
    border-color: {C["purple"]}33;
}}
.s-Done {{
    background: {C["teal_light"]};
    color: {C["teal"]};
    border-color: {C["teal"]}33;
}}
.tds-highlight {{
    color: {C["danger"]};
    font-weight: 700;
}}

/* ── Flow Steps ────────────────────────────────── */
.flow-step {{
    background: {C["card"]};
    padding: 14px 16px;
    border-radius: {R["md"]};
    border: 2px solid {C["border"]};
    text-align: center; min-width: 140px;
    font-size: 13px; font-weight: 600;
    color: {C["text_muted"]};
    transition: {T["smooth"]};
    position: relative;
}}
.flow-step:hover {{
    border-color: {C["border_hover"]};
    transform: translateY(-1px);
}}
.flow-step.active {{
    border-color: {C["accent"]};
    background: linear-gradient(135deg, {C["accent"]}08, {C["accent"]}15);
    color: {C["text"]};
    box-shadow: 0 0 0 3px rgba(212,168,67,0.12);
}}
.flow-step.active .step-icon {{
    color: {C["accent"]};
}}
.flow-step .step-icon {{
    font-size: 20px; display: block; margin-bottom: 4px;
}}
.flow-arrow {{
    font-size: 20px; color: {C["text_light"]};
    text-align: center; align-self: center;
    transition: {T["base"]};
}}
.flow-step:hover + .flow-arrow {{
    color: {C["accent"]};
}}

/* ── Timeline ────────────────────────────────────── */
.timeline {{
    border-left: 3px solid {C["border"]};
    padding-left: 20px;
    margin-bottom: 14px;
    position: relative;
    transition: {T["base"]};
}}
.timeline:hover {{
    border-left-color: {C["accent"]};
}}
.timeline::before {{
    content: '';
    position: absolute; left: -8px; top: 4px;
    width: 13px; height: 13px;
    border-radius: 50%;
    background: {C["accent"]};
    border: 2px solid {C["card"]};
    box-shadow: 0 0 0 2px {C["accent"]}33;
    transition: {T["base"]};
}}
.timeline:hover::before {{
    transform: scale(1.2);
}}
.timeline-action {{
    font-weight: 700;
    color: {C["primary"]};
    font-size: 14px;
}}
.timeline-meta {{
    font-size: 12px;
    color: {C["text_muted"]};
}}
.timeline-detail {{
    font-size: 13px;
    color: {C["text"]};
    margin-top: 6px;
}}

/* ── Buttons ────────────────────────────────────── */
.stButton > button {{
    background: linear-gradient(135deg, {C["primary"]}, {C["primary_light"]}) !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: {R["md"]} !important;
    font-weight: 600 !important;
    padding: 10px 22px !important;
    font-size: 14px !important;
    transition: {T["smooth"]} !important;
    min-height: 44px !important;
    letter-spacing: -0.01em;
    box-shadow: 0 2px 4px rgba(10,37,64,0.15) !important;
    position: relative;
    overflow: hidden;
}}
.stButton > button::after {{
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    bottom: 0;
    background: linear-gradient(135deg, rgba(255,255,255,0.1), transparent);
    pointer-events: none;
}}
.stButton > button:hover {{
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 20px rgba(10,37,64,0.25) !important;
}}
.stButton > button:active {{
    transform: translateY(0) !important;
}}
.stButton > button:focus {{
    outline: none !important;
    box-shadow: {S["glow"]} !important;
}}
.stButton > button:focus-visible {{
    outline: 2px solid {C["accent"]} !important;
    outline-offset: 2px !important;
}}
.stButton > button:disabled {{
    opacity: 0.5 !important;
    cursor: not-allowed !important;
    transform: none !important;
}}

/* ── Download Button ────────────────────────────── */
.stDownloadButton > button {{
    background: linear-gradient(135deg, {C["success"]}, #047857) !important;
    color: white !important;
    border-radius: {R["md"]} !important;
    transition: {T["smooth"]} !important;
    box-shadow: 0 2px 4px rgba(5,150,105,0.15) !important;
}}
.stDownloadButton > button:hover {{
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 20px rgba(5,150,105,0.25) !important;
}}

/* ── Form Inputs ────────────────────────────────── */
.stTextInput input, .stTextArea textarea, .stNumberInput input,
.stDateInput input, .stSelectbox [data-baseweb="select"] {{
    background: {C["card"]} !important;
    color: {C["text"]} !important;
    border: 1.5px solid {C["border"]} !important;
    border-radius: {R["md"]} !important;
    font-size: 14px !important;
    min-height: 44px !important;
    transition: {T["smooth"]} !important;
    padding: 8px 12px !important;
}}
.stTextInput input::placeholder, .stTextArea textarea::placeholder {{
    color: {C["text_light"]} !important;
}}
.stTextInput input:focus, .stTextArea textarea:focus,
.stNumberInput input:focus, .stDateInput input:focus {{
    border-color: {C["accent"]} !important;
    box-shadow: 0 0 0 3px rgba(212,168,67,0.15) !important;
}}
.stSelectbox [data-baseweb="select"] {{
    background: {C["card"]} !important;
    color: {C["text"]} !important;
    border-color: {C["border"]} !important;
}}
.stSelectbox [data-baseweb="select"]:hover {{
    border-color: {C["border_hover"]} !important;
}}

/* ── Tabs ────────────────────────────────────────── */
.stTabs [data-baseweb="tab-list"] {{
    gap: 4px;
    background: transparent;
    border-bottom: 1px solid {C["border"]};
    padding-bottom: 0;
}}
.stTabs [data-baseweb="tab"] {{
    padding: 12px 24px;
    border-radius: {R["md"]} {R["md"]} 0 0;
    font-weight: 600;
    font-size: 13px;
    color: {C["text_muted"]};
    background: transparent;
    border: none;
    border-bottom: 3px solid transparent;
    transition: {T["base"]};
}}
.stTabs [data-baseweb="tab"]:hover {{
    color: {C["text"]};
    background: rgba(10,37,64,0.03);
}}
.stTabs [aria-selected="true"] {{
    background: {C["card"]} !important;
    color: {C["primary"]} !important;
    border-bottom-color: {C["accent"]} !important;
    font-weight: 700;
}}

/* ── Tables ──────────────────────────────────────── */
[data-baseweb="table"] {{
    font-size: 13px !important;
    border-radius: {R["lg"]};
    overflow: hidden;
    border: 1px solid {C["border"]};
}}
[data-baseweb="table"] th {{
    background: {C["bg"]} !important;
    color: {C["text"]} !important;
    font-weight: 600 !important;
    padding: 12px 16px !important;
    border-bottom: 1px solid {C["border"]} !important;
}}
[data-baseweb="table"] td {{
    color: {C["text"]} !important;
    border-bottom: 1px solid {C["border"]} !important;
    padding: 12px 16px !important;
    transition: {T["base"]};
}}
[data-baseweb="table"] tr:hover td {{
    background: rgba(10,37,64,0.02) !important;
}}

/* ── Alerts ──────────────────────────────────────── */
.stAlert {{
    border-radius: {R["md"]} !important;
    font-size: 14px !important;
    border-left: 4px solid !important;
}}
.stSuccess {{
    background: {C["success_light"]} !important;
    color: {C["success"]} !important;
    border-left-color: {C["success"]} !important;
}}
.stError {{
    background: {C["danger_light"]} !important;
    color: {C["danger"]} !important;
    border-left-color: {C["danger"]} !important;
}}
.stWarning {{
    background: {C["warning_light"]} !important;
    color: {C["warning"]} !important;
    border-left-color: {C["warning"]} !important;
}}
.stInfo {{
    background: {C["info_light"]} !important;
    color: {C["info"]} !important;
    border-left-color: {C["info"]} !important;
}}

/* ── Progress ────────────────────────────────────── */
.stProgress > div > div {{
    background: linear-gradient(90deg, {C["accent"]}, {C["accent_hover"]}) !important;
    border-radius: {R["sm"]} !important;
}}

/* ── Expander ────────────────────────────────────── */
.stExpander {{
    background: {C["card"]} !important;
    border: 1px solid {C["border"]} !important;
    border-radius: {R["lg"]} !important;
    transition: {T["smooth"]};
}}
.stExpander:hover {{
    border-color: {C["border_hover"]} !important;
    box-shadow: {S["sm"]} !important;
}}
.stExpander summary {{
    color: {C["text"]} !important;
    font-weight: 600 !important;
    font-size: 14px !important;
}}

/* ── Radio / Navigation ────────────────────────── */
.stRadio {{
    display: flex;
    flex-direction: column;
    gap: 2px;
    padding: 4px;
    background: rgba(255,255,255,0.02);
    border-radius: {R["md"]};
}}
.stRadio label {{
    background: transparent !important;
    border-radius: {R["sm"]} !important;
    padding: 10px 16px 10px 14px !important;
    margin: 0 !important;
    transition: {T["smooth"]} !important;
    border-left: 3px solid transparent !important;
    cursor: pointer !important;
    font-size: 14px !important;
    font-weight: 500 !important;
    min-height: 44px !important;
    display: flex !important;
    align-items: center !important;
    letter-spacing: 0.01em !important;
    color: {C["text"]} !important;
    gap: 8px !important;
}}
.stRadio label:hover {{
    background: rgba(255,255,255,0.06) !important;
    border-left-color: rgba(212,168,67,0.3) !important;
    padding-left: 18px !important;
}}
.stRadio label[data-checked="true"] {{
    background: linear-gradient(135deg, rgba(212,168,67,0.15), rgba(212,168,67,0.05)) !important;
    border-left-color: {C["accent"]} !important;
    color: {C["accent"]} !important;
    font-weight: 600 !important;
    box-shadow: inset 0 1px 0 rgba(212,168,67,0.08) !important;
}}
section[data-testid="stSidebar"] .stRadio label[data-checked="true"] {{
    color: {C["accent"]} !important;
}}

/* ── File Uploader ───────────────────────────────── */
.stFileUploader {{
    border: 2px dashed {C["border"]} !important;
    border-radius: {R["lg"]} !important;
    padding: 24px !important;
    transition: {T["smooth"]};
    background: {C["card"]} !important;
}}
.stFileUploader:hover {{
    border-color: {C["accent"]} !important;
    background: rgba(212,168,67,0.03) !important;
}}

/* ── Spinner ─────────────────────────────────────── */
.stSpinner > div {{
    border-color: {C["accent"]} !important;
}}

/* ── Loading Skeleton ────────────────────────────── */
@keyframes shimmer {{
    0% {{ background-position: -200% 0; }}
    100% {{ background-position: 200% 0; }}
}}
.skeleton {{
    background: linear-gradient(90deg, {C["border"]} 25%, #F1F5F9 50%, {C["border"]} 75%);
    background-size: 200% 100%;
    animation: shimmer 1.5s infinite;
    border-radius: {R["sm"]};
}}

/* ── Footer ──────────────────────────────────────── */
.brand-footer {{
    text-align: center;
    color: {C["text_muted"]};
    font-size: 12px;
    padding: 24px;
    margin-top: 32px;
    border-top: 1px solid {C["border"]};
}}
.brand-footer strong {{
    color: {C["primary"]};
}}

/* ── Responsive ──────────────────────────────────── */
@media (max-width: 1024px) {{
    .brand-header {{ padding: 24px 28px; }}
    .metric h2 {{ font-size: 28px; }}
    .flow-step {{ min-width: 110px; }}
    .stRadio label {{ min-height: 40px !important; padding: 8px 14px 8px 12px !important; font-size: 13px !important; }}
}}
@media (max-width: 768px) {{
    .brand-header {{ padding: 20px 24px; flex-direction: column; text-align: center; }}
    .brand-header .brand-text h1 {{ font-size: 20px; }}
    .brand-header img {{ max-height: 44px; }}
    .metric {{ padding: 16px; }}
    .metric h2 {{ font-size: 24px; }}
    .flow-step {{ min-width: 80px; font-size: 11px; padding: 10px; }}
    .card {{ padding: 16px; }}
    .sidebar-logo-wrap {{ padding: 12px; }}
    .stRadio {{ padding: 2px; }}
    .stRadio label {{ min-height: 38px !important; padding: 6px 12px 6px 10px !important; font-size: 13px !important; }}
    section[data-testid="stSidebar"] {{ min-width: 220px !important; }}
    .sidebar-profile {{ padding: 8px; gap: 10px; }}
    .sidebar-profile-avatar {{ font-size: 22px; width: 36px; height: 36px; }}
    .sidebar-user-name {{ font-size: 13px; }}
}}
@media (max-width: 480px) {{
    .brand-header {{ padding: 16px; }}
    .brand-header .brand-text h1 {{ font-size: 17px; }}
    .brand-header .brand-text p {{ font-size: 10px; letter-spacing: 1px; }}
    .metric h2 {{ font-size: 20px; }}
    .card {{ padding: 12px; }}
    .flow-step {{ min-width: 60px; font-size: 10px; padding: 8px; }}
    .status {{ font-size: 10px; padding: 3px 10px; }}
    section[data-testid="stSidebar"] {{ min-width: 180px !important; }}
    .stRadio label {{ min-height: 34px !important; padding: 4px 10px 4px 8px !important; font-size: 12px !important; }}
}}

/* ── Selection Color ──────────────────────────────── */
::selection {{
    background: {C["accent"]}44;
    color: {C["text"]};
}}
.pagination-info {{
    text-align: center;
    padding-top: 8px;
    color: {C["text_muted"]};
    font-size: 13px;
}}
</style>
""", unsafe_allow_html=True)


# ====================== Helpers ======================
def api(method, path, token=None, **kw):
    h = {"Authorization": f"Bearer {token}"} if token else {}
    kw.setdefault("verify", True)  # Set False only for local dev with self-signed certs
    return requests.request(method, f"{API}{path}", headers=h, timeout=30, **kw)


# ====================== Token Persistence ======================
# JS bridge: reads token from localStorage, injects into URL (causes one reload)
st.markdown("""
<script>
(function() {
    var t = localStorage.getItem('inv_token');
    if (t && window.location.search.indexOf('t=') === -1) {
        window.location.search = 't=' + encodeURIComponent(t);
    }
})();
</script>
""", unsafe_allow_html=True)

# Restore token from URL query param (set by JS above)
if "t" in st.query_params and not st.session_state.get("_restore_done"):
    token = st.query_params["t"]
    st.session_state._restore_done = True
    del st.query_params["t"]
    if "token" not in st.session_state or not st.session_state.token:
        try:
            r = api("GET", "/auth/me", token=token)
            if r.ok:
                st.session_state.token = token
                st.session_state.user = r.json()
        except Exception:
            pass
    st.rerun()
# =============================================================


def status_badge(status):
    m = {"Uploaded": "s-Uploaded", "Pending Approval": "s-Pending", "Approved": "s-Approved",
         "Rejected": "s-Rejected", "Sent to Accountant": "s-Accountant",
         "Payment Done": "s-Done"}
    cls = m.get(status, "s-Uploaded")
    return f'<span class="status {cls}">{status}</span>'


def brand_header(title, subtitle=""):
    if LOGO_URI:
        st.markdown(f"""
        <div class="brand-header">
          <img src="{LOGO_URI}" alt="InvoiceFlow">
          <div class="brand-text">
            <h1>{title}</h1>
            <p>{subtitle or 'Outsourced Accounting \u2022 Tax \u2022 Bookkeeping'}</p>
          </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div class="brand-header">
          <div class="brand-text">
            <h1>InvoiceFlow \u2014 {title}</h1>
            <p>{subtitle or 'Outsourced Accounting \u2022 Tax \u2022 Bookkeeping'}</p>
          </div>
        </div>
        """, unsafe_allow_html=True)


def brand_footer():
    st.markdown(f"""
    <div class="brand-footer">
      <strong>InvoiceFlow</strong> — Outsourced Accounting, Tax &amp; Bookkeeping<br>
      InvoiceFlow Invoice Approval System v2.0
    </div>
    """, unsafe_allow_html=True)


# ====================== Helpers ======================
def fmt_money(v):
    return f"₹{v:,.2f}" if v else "₹0.00"


def render_amount_breakdown(inv):
    amt = inv.get("amount", 0)
    gst_pct = inv.get("gst_tax_percent", 0)
    gst_amt = inv.get("gst_tax_amount", 0)
    gross = amt + gst_amt
    tds_pct = inv.get("tds_percent", 0)
    tds_amt = inv.get("tds_amount", 0)
    net = gross - tds_amt
    return f"""
    <div class="card calc-preview" style="margin: 8px 0;">
      <table style="width:100%; font-size:13px; border-collapse: collapse;">
        <tr><td style="padding:4px 8px; color:#475569;">Invoice Amount</td><td style="padding:4px 8px; text-align:right; font-weight:600;">₹{amt:,.2f}</td></tr>
        <tr><td style="padding:4px 8px; color:#475569;">GST ({gst_pct}%)</td><td style="padding:4px 8px; text-align:right;">₹{gst_amt:,.2f}</td></tr>
        <tr style="border-top:1px dashed #e2e8f0;"><td style="padding:4px 8px; color:#475569; font-weight:600;">Gross Amount</td><td style="padding:4px 8px; text-align:right; font-weight:700; color:#0A2540;">₹{gross:,.2f}</td></tr>
        <tr><td style="padding:4px 8px; color:#475569;">TDS ({tds_pct}%)</td><td style="padding:4px 8px; text-align:right; color:#DC2626;">-₹{tds_amt:,.2f}</td></tr>
        <tr style="border-top:2px solid #0A2540;"><td style="padding:6px 8px; color:#0A2540; font-weight:700;">Net Payable</td><td style="padding:6px 8px; text-align:right; font-weight:800; color:#0A2540; font-size:15px;">₹{net:,.2f}</td></tr>
      </table>
    </div>
    """


# ====================== Session State ======================
for k, v in {"token": None, "user": None, "page": "🏠 Dashboard", "_restore_done": False}.items():
    if k not in st.session_state:
        st.session_state[k] = v


# ====================== Login ======================
def login_page():
    brand_header("Invoice Approval System", "Secure • Multi-Role • Auditable")

    tab1, tab2 = st.tabs(["🔐 Sign In", "📝 Register"])

    with tab1:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        c1, c2, c3 = st.columns([1, 2, 1])
        with c2:
            st.markdown("### Welcome back")
            email = st.text_input("Email", key="login_email", placeholder="name@company.com")
            pwd = st.text_input("Password", type="password", key="login_pwd", placeholder="••••••••")
            remember_me = st.checkbox("Remember me (stay logged in for 7 days)", value=True)
            if st.button("Sign In", use_container_width=True, type="primary"):
                with st.spinner("Authenticating..."):
                    r = api("POST", "/auth/login", json={"email": email, "password": pwd, "remember_me": remember_me})
                if r.ok:
                    data = r.json()
                    st.session_state.token = data["access_token"]
                    st.session_state.user = data["user"]
                    # Persist to browser localStorage
                    components.html(f"""
                    <script>
                    localStorage.setItem('inv_token', '{data["access_token"]}');
                    </script>
                    """, height=0, width=0)
                    st.success(f"Welcome, {st.session_state.user.get('full_name') or email}!")
                    st.rerun()
                else:
                    st.error("Invalid credentials. Please try again.")
            st.info("""
**Team Accounts:**
- admin@example.com *(Admin/IT)*
- uploader@example.com *(Uploader)*
- approver1@example.com *(Approver)*
- approver2@example.com *(Approver)*
- approver3@example.com *(Approver)*
- accountant@example.com *(Accountant)*

*Check backend console for passwords on first run.*
""")
        st.markdown('</div>', unsafe_allow_html=True)
    brand_footer()

    with tab2:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        c1, c2, c3 = st.columns([1, 2, 1])
        with c2:
            st.markdown("### Create your account")
            email = st.text_input("Email", key="reg_email", placeholder="name@company.com")
            name = st.text_input("Full Name", key="reg_name", placeholder="Your full name")
            pwd = st.text_input("Password", type="password", key="reg_pwd", placeholder="Min 8 characters")
            role = st.selectbox("Role", ["uploader", "approver", "accountant"], key="reg_role")
            if st.button("Register", use_container_width=True, type="primary"):
                with st.spinner("Creating account..."):
                    r = api("POST", "/auth/register",
                            json={"email": email, "password": pwd, "full_name": name, "role": role})
                if r.ok:
                    st.success("✅ Account created! Please sign in.")
                else:
                    st.error(r.json().get("detail", "Registration failed"))
        st.markdown('</div>', unsafe_allow_html=True)


# ====================== Flowchart ======================
def render_flowchart(current_status):
    if current_status == "Rejected":
        steps = [("📤", "Uploaded"), ("⏳", "Pending Approval"), ("❌", "Rejected"), ("📨", "Returned to Uploader")]
        active_idx = 2
    else:
        steps = [("📤", "Uploaded"), ("⏳", "Pending Approval"), ("✅", "Approved"), ("📨", "Sent to Accountant"), ("💰", "Payment Done"), ("📄", "Voucher")]
        active_idx = {"Uploaded": 0, "Pending Approval": 1, "Approved": 2, "Sent to Accountant": 3, "Payment Done": 4}.get(current_status, 0)

    cols = st.columns(len(steps) * 2 - 1)
    idx = 0
    for i, (icon, label) in enumerate(steps):
        with cols[idx]:
            cls = "flow-step active" if i == active_idx else "flow-step"
            st.markdown(f'<div class="{cls}"><span class="step-icon">{icon}</span><br>{label}</div>', unsafe_allow_html=True)
        idx += 1
        if i < len(steps) - 1:
            with cols[idx]:
                st.markdown('<div class="flow-arrow">→</div>', unsafe_allow_html=True)
            idx += 1


# ====================== History ======================
def render_history(invoice_id, token):
    r = api("GET", f"/invoices/{invoice_id}/history", token=token)
    if not r.ok:
        st.warning("Could not load history")
        return
    logs = r.json()
    if not logs:
        st.info("No history yet")
        return
    for log in logs:
        ts = log["timestamp"][:19].replace("T", " ")
        user = log.get("performed_by_name") or log.get("performed_by_email") or "System"
        action = log["action"]
        details = log.get("details") or ""
        st.markdown(f"""
        <div class="timeline">
          <div class="timeline-action">{action}</div>
          <div class="timeline-meta">{ts} · by {user}</div>
          {f'<div class="timeline-detail">{details}</div>' if details else ""}
        </div>
        """, unsafe_allow_html=True)


# ====================== Sidebar ======================
def render_sidebar():
    with st.sidebar:
        if LOGO_URI:
            st.markdown(f'<div class="sidebar-logo-wrap"><img src="{LOGO_URI}"></div>', unsafe_allow_html=True)
        else:
            st.markdown("<h3 class='sidebar-brand'>📊 InvoiceFlow</h3>", unsafe_allow_html=True)
        st.markdown("---")
        u = st.session_state.user
        icon = {"admin": "👑", "uploader": "📤", "approver": "🎯", "accountant": "💼"}.get(u["role"], "👤")
        st.markdown(f"""
        <div class="sidebar-profile">
          <div class="sidebar-profile-avatar">{icon}</div>
          <div class="sidebar-profile-info">
            <div class="sidebar-user-name">{u.get('full_name') or u['email']}</div>
            <div class="sidebar-user-email">{u['email']}</div>
            <div class="sidebar-user-role">Role: <span class="sidebar-role-badge">{u['role'].upper()}</span></div>
          </div>
        </div>
        """, unsafe_allow_html=True)

        # Email connection
        outlook_connected = u.get("outlook_connected", False)
        gmail_connected = u.get("gmail_connected", False)
        if outlook_connected:
            st.markdown("<p class='sidebar-connected'> ✅ <strong>Outlook Connected</strong></p>", unsafe_allow_html=True)
        if gmail_connected:
            st.markdown("<p class='sidebar-connected'> ✅ <strong>Gmail Connected</strong></p>", unsafe_allow_html=True)
        if not outlook_connected and not gmail_connected:
            if "auth_outlook_url" not in st.session_state:
                r = api("GET", "/auth/outlook/url", token=st.session_state.token)
                if r.ok and r.json().get("url"):
                    st.session_state.auth_outlook_url = r.json()["url"]
            if st.session_state.get("auth_outlook_url"):
                st.markdown(f'<a href="{st.session_state.auth_outlook_url}" target="_top" class="sidebar-connect-link">🔗 Connect Outlook</a>', unsafe_allow_html=True)
            else:
                st.caption("Email not configured by admin")
        st.markdown("---")

        # Global Search
        search_q = st.text_input("🔍 Search", placeholder="Invoice #, Vendor, Amount...", key="global_search")
        if search_q:
            st.session_state.search_query = search_q
            st.session_state.page = "🔍 Search Results"
            st.rerun()
        st.markdown("---")

        def has_role(r):
            return u["role"] == r or u.get("secondary_role") == r

        opts = ["🏠 Dashboard", "📋 All Invoices"]
        if has_role("uploader") or u["role"] == "admin":
            opts.insert(1, "📤 Upload Invoice")
        if has_role("approver") or u["role"] == "admin":
            opts.insert(2, "🎯 Approvals")
        if has_role("accountant") or u["role"] == "admin":
            opts.insert(3, "💼 Payments")
        opts.append("🔍 Search Results")
        opts.append("📈 Monthly Report")
        opts.append("📊 Financial Year Report")
        opts.append("👥 Vendor-Wise Report")
        opts.append("📋 TDS Report")
        if has_role("accountant") or u["role"] == "admin":
            opts.append("📄 Vouchers")
        if u["role"] == "admin":
            opts.append("🏢 Vendor Master")
            opts.append("👥 Admin Panel")

        page = st.radio("Navigation", opts, index=0)
        st.markdown("---")
        if st.button("🚪 Sign Out", use_container_width=True):
            components.html("""
            <script>
            localStorage.removeItem('inv_token');
            </script>
            """, height=0, width=0)
            st.session_state.token = None
            st.session_state.user = None
            st.rerun()
        return page


# ====================== Pages ======================
def dashboard_page():
    from streamlit_autorefresh import st_autorefresh
    st_autorefresh(interval=30000, key="dash_autorefresh")

    u = st.session_state.user

    cols = st.columns([5, 1])
    with cols[0]:
        brand_header(f"Welcome, {u.get('full_name') or u['email']}", f"{u['role'].upper()} Dashboard • {date.today().strftime('%A, %d %B %Y')}")
    with cols[1]:
        if st.button("🔄 Refresh", use_container_width=True, type="secondary"):
            st.rerun()

    # Load dashboard widgets
    with st.spinner("🔄 Loading dashboard..."):
        r = api("GET", "/dashboard/widgets", token=st.session_state.token)
    w = r.json() if r.ok else {}

    # Main metrics
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    for col, label, val, cls in zip(
        [c1, c2, c3, c4, c5, c6],
        ["Total", "Pending", "Approved", "Rejected", "Paid", "Accountant"],
        [w.get("total_invoices", 0), w.get("pending_approval", 0),
         w.get("approved", 0), w.get("rejected", 0),
         w.get("paid", 0), w.get("sent_to_accountant", 0)],
        ["", "warning", "success", "danger", "success", ""]
    ):
        with col:
            st.markdown(f'<div class="metric {cls}"><h2>{val:,}</h2><p>{label}</p></div>', unsafe_allow_html=True)

    # Financial breakdown
    fin1, fin2, fin3, fin4, fin5, fin6, fin7 = st.columns(7)
    fin_metrics = [
        (fin1, "Total Invoice Amount", w.get("total_invoice_amount", 0), ""),
        (fin2, "Total GST Amount", w.get("total_gst_amount", 0), ""),
        (fin3, "Total Gross Amount", w.get("total_gross_amount", 0), ""),
        (fin4, "Total TDS Amount", w.get("total_tds_amount", 0), "danger"),
        (fin5, "Total Net Payable", w.get("total_net_payable", 0), "accent"),
        (fin6, "Total Paid", w.get("total_paid", 0), "success"),
        (fin7, "Outstanding", w.get("outstanding_amount", 0), "danger"),
    ]
    for col, label, val, cls in fin_metrics:
        with col:
            st.markdown(f'<div class="metric {cls}"><h2>₹{val:,.0f}</h2><p>{label}</p></div>', unsafe_allow_html=True)

    col_left, col_right = st.columns(2)
    with col_left:
        st.markdown("### ⏳ Upcoming Due Dates")
        st.markdown('<div class="card">', unsafe_allow_html=True)
        for due in w.get("upcoming_due", []):
            st.markdown(f"**• {due['invoice_number']}** — {due['vendor_name']} — ₹{due['amount']:,.2f} — Due: {due['due_date']}")
        if not w.get("upcoming_due"):
            st.info("No upcoming dues")
        st.markdown('</div>', unsafe_allow_html=True)

    with col_right:
        st.markdown("### 📜 Recent Activity")
        st.markdown('<div class="card">', unsafe_allow_html=True)
        for act in w.get("recent_activity", []):
            st.markdown(f"**• {act['action']}** — {act['user']} — {act['timestamp']}")
            if act.get("details"):
                st.caption(act["details"][:100])
        if not w.get("recent_activity"):
            st.info("No activity yet")
        st.markdown('</div>', unsafe_allow_html=True)

    brand_footer()


def upload_page():
    brand_header("Upload New Invoice", "Submit a bill for approval")

    with st.spinner("🔄 Loading vendors..."):
        vr = api("GET", "/vendors?active_only=true&page_size=100", token=st.session_state.token)
    vdata = vr.json() if vr.ok else {}
    vendors = vdata.get("vendors", []) if isinstance(vdata, dict) else vdata
    vendor_map = {v["vendor_name"]: v for v in vendors}
    vendor_names = list(vendor_map.keys())

    with st.spinner("🔄 Loading approvers..."):
        ar = api("GET", "/approvers", token=st.session_state.token)
    approvers = []
    approver_map = {}
    if ar.ok:
        approvers = ar.json()
        approver_map = {a["full_name"] or a["email"]: a for a in approvers}
    approver_names = list(approver_map.keys())

    with st.form("upload_form", clear_on_submit=True):
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown("### 📝 Invoice Information")
        c1, c2 = st.columns(2)
        with c1:
            selected_vendor = st.selectbox("Vendor Name *", options=["-- Select Vendor --"] + vendor_names, key="sel_vendor")
            vendor_id_val = None
            vendor_email_val = ""
            vendor_phone_val = ""
            vendor_address_val = ""
            vendor_gst_val = ""
            vendor_pan_val = ""
            vendor_bank_val = ""
            if selected_vendor != "-- Select Vendor --" and selected_vendor in vendor_map:
                vdata = vendor_map[selected_vendor]
                vendor_id_val = vdata["id"]
                vendor_email_val = vdata.get("vendor_email") or ""
                vendor_phone_val = vdata.get("vendor_phone") or ""
                vendor_address_val = vdata.get("vendor_address") or ""
                vendor_gst_val = vdata.get("gst_number") or ""
                vendor_pan_val = vdata.get("pan_number") or ""
                vendor_bank_val = vdata.get("bank_details") or ""
                st.info(f"📧 {vendor_email_val} | 📱 {vendor_phone_val}")
                if vendor_address_val:
                    st.caption(f"📍 {vendor_address_val}")
                if vendor_gst_val or vendor_pan_val:
                    st.caption(f"GST: {vendor_gst_val} | PAN: {vendor_pan_val}")
                if vendor_bank_val:
                    st.caption(f"🏦 {vendor_bank_val}")
            vendor_email = st.text_input("Vendor Email", value=vendor_email_val, disabled=bool(vendor_id_val))
            invoice_number = st.text_input("Invoice Number *", placeholder="e.g., INV-2024-001")
            amount = st.number_input("Invoice Amount (₹) *", min_value=0.0, step=100.0, value=0.0)
        with c2:
            invoice_date = st.date_input("Invoice Date *", value=date.today())
            due_date = st.date_input("Due Date *", value=date.today() + timedelta(days=30))
            gst_tax_percent = st.number_input("GST / Tax % *", min_value=0.0, max_value=100.0, step=0.5, value=0.0)
            tds_percent = st.number_input("TDS % *", min_value=0.0, max_value=100.0, step=0.5, value=0.0)
        st.markdown("### 👤 Select Approver(s)")
        selected_approver_ids = []
        approver_cols = st.columns(len(approver_names))
        for i, (name, col) in enumerate(zip(approver_names, approver_cols)):
            with col:
                checked = st.checkbox(name, value=False, key=f"approver_{i}")
                if checked:
                    selected_approver_ids.append(approver_map[name]["id"])
        notes = st.text_area("Notes (optional)", placeholder="Any special instructions or details...")
        attachment = st.file_uploader("Invoice Attachment (PDF/Image) *", type=["pdf", "png", "jpg", "jpeg"])
        st.markdown('</div>', unsafe_allow_html=True)

        if amount > 0:
            preview_inv = {"amount": amount, "gst_tax_percent": gst_tax_percent, "gst_tax_amount": amount * gst_tax_percent / 100, "tds_percent": tds_percent, "tds_amount": amount * tds_percent / 100}
            st.markdown(render_amount_breakdown(preview_inv), unsafe_allow_html=True)

        submitted = st.form_submit_button("🚀 Submit for Approval", use_container_width=True)

    if submitted:
        if selected_vendor == "-- Select Vendor --":
            st.error("Please select a vendor from the list")
            return
        if len(selected_approver_ids) == 0:
            st.error("Please select at least one approver")
            return
        if not (invoice_number and attachment and amount):
            st.error("Please fill all required fields and attach a file")
            return
        files = {"attachment": (attachment.name, attachment.getvalue(), attachment.type)}
        data = {
            "vendor_name": selected_vendor, "vendor_email": vendor_email or None,
            "invoice_number": invoice_number, "invoice_date": invoice_date.isoformat(),
            "due_date": due_date.isoformat(), "amount": amount,
            "gst_tax_percent": gst_tax_percent, "tds_percent": tds_percent,
            "notes": notes,
        }
        for i, aid in enumerate(selected_approver_ids[:3]):
            field = f"selected_approver_id" if i == 0 else f"selected_approver{i + 1}_id"
            data[field] = aid
        selected_names = [next((a["full_name"] for a in approvers if a["id"] == aid), str(aid)) for aid in selected_approver_ids[:3]]
        if vendor_id_val:
            data["vendor_id"] = vendor_id_val
        with st.spinner("📤 Uploading invoice..."):
            r = api("POST", "/invoices/upload", token=st.session_state.token, data=data, files=files)
        if r.ok:
            st.success(f"✅ Invoice uploaded! Voucher: **{r.json()['voucher_number']}** — Approval email sent to {', '.join(selected_names)}.")
            st.balloons()
        else:
            st.error(f"Upload failed: {r.text}")
    brand_footer()


def approver_review_page():
    brand_header("Pending Approvals", "Review and act on submitted invoices")

    with st.spinner("🔄 Loading pending approvals..."):
        r = api("GET", "/invoices", token=st.session_state.token, params={"status": "Pending Approval", "page_size": 100})
    data = r.json() if r.ok else {}
    pending = data.get("invoices", []) if isinstance(data, dict) else data

    if not pending:
        st.success("🎉 No invoices pending approval.")
        brand_footer()
        return

    for inv in pending:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        c1, c2, c3 = st.columns([3, 1, 1])
        c1.markdown(f"### {inv['voucher_number']} — {inv['vendor_name']}")
        c2.markdown(status_badge(inv["status"]), unsafe_allow_html=True)
        c3.markdown(render_amount_breakdown(inv), unsafe_allow_html=True)

        with st.expander(f"📋 Review — {inv['invoice_number']}", expanded=False):
            d1, d2 = st.columns(2)
            d1.write(f"**Vendor:** {inv['vendor_name']}")
            d1.write(f"**Vendor Email:** {inv.get('vendor_email') or '—'}")
            d1.write(f"**Invoice #:** {inv['invoice_number']}")
            d1.write(f"**Invoice Date:** {inv['invoice_date'][:10]}")
            d1.write(f"**Due Date:** {inv['due_date'][:10]}")
            d2.markdown(render_amount_breakdown(inv), unsafe_allow_html=True)
            if inv.get("notes"):
                st.write(f"**Notes:** {inv['notes']}")

            if inv.get("invoice_attachment_path"):
                att = api("GET", f"/invoices/{inv['id']}/attachment", token=st.session_state.token)
                if att.ok:
                    st.download_button("📎 Download Invoice Attachment", data=att.content,
                                       file_name=f"invoice_{inv['invoice_number']}",
                                       key=f"dl_{inv['id']}")

            render_flowchart(inv["status"])

            st.markdown("#### ✍️ Take Action")
            comment = st.text_area("Comments (required for rejection)", key=f"cmt_{inv['id']}",
                                     placeholder="Add any comments or rejection reason here…")

            b1, b2, _ = st.columns([1, 1, 4])
            if b1.button("✅ Approve", key=f"app_{inv['id']}", type="primary"):
                with st.spinner("Processing..."):
                    r = api("POST", f"/invoices/{inv['id']}/approve",
                            token=st.session_state.token, json={"comment": comment})
                if r.ok:
                    st.success("Approved! Accountant notified.")
                    st.rerun()
                else:
                    st.error(r.json().get("detail", "Approval failed"))
            if b2.button("❌ Reject", key=f"rej_{inv['id']}", type="secondary"):
                if not comment.strip():
                    st.error("Rejection reason is required")
                else:
                    with st.spinner("Processing..."):
                        r = api("POST", f"/invoices/{inv['id']}/reject",
                                token=st.session_state.token, json={"comment": comment})
                    if r.ok:
                        st.warning("Rejected. Uploader notified.")
                        st.rerun()
                    else:
                        st.error(r.json().get("detail", "Rejection failed"))

            st.markdown("---")
            st.markdown("**📜 Audit History**")
            render_history(inv["id"], st.session_state.token)
        st.markdown('</div>', unsafe_allow_html=True)
    brand_footer()


def accountant_page():
    brand_header("Approved Invoices — Payment Processing", "Record payment details and generate voucher")

    with st.spinner("🔄 Loading invoices for payment..."):
        r = api("GET", "/invoices", token=st.session_state.token, params={"status": "Sent to Accountant", "page_size": 100})
    data = r.json() if r.ok else {}
    queue = data.get("invoices", []) if isinstance(data, dict) else data

    if not queue:
        st.success("🎉 No approved invoices waiting for payment.")
        brand_footer()
        return

    for inv in queue:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        c1, c2, c3 = st.columns([3, 1, 1])
        c1.markdown(f"### {inv['voucher_number']} — {inv['vendor_name']}")
        c2.markdown(status_badge(inv["status"]), unsafe_allow_html=True)
        c3.markdown(render_amount_breakdown(inv), unsafe_allow_html=True)

        with st.expander(f"💳 Process Payment — {inv['invoice_number']}", expanded=True):
            render_flowchart(inv["status"])

            with st.form(f"pay_{inv['id']}"):
                pc1, pc2 = st.columns(2)
                with pc1:
                    p_date = st.date_input("Payment Date *", value=date.today())
                    p_mode = st.selectbox("Payment Mode *", ["Bank Transfer", "NEFT", "RTGS", "IMPS", "UPI", "Cheque", "Cash"])
                    txn = st.text_input("Transaction/Reference # *", placeholder="e.g., NEFT123456")
                with pc2:
                    net_payable = inv.get('amount', 0) + inv.get('gst_tax_amount', 0) - inv.get('tds_amount', 0)
                    paid = st.number_input("Paid Amount *", min_value=0.0, value=float(net_payable), step=100.0)
                    balance = st.number_input("Remaining Balance *", min_value=0.0, step=100.0, value=0.0)
                    comment = st.text_area("Accountant Comment", placeholder="Optional notes...")
                proof = st.file_uploader("Payment Proof (optional)", type=["pdf", "png", "jpg", "jpeg"])
                if st.form_submit_button("💰 Process Payment & Generate Voucher", use_container_width=True, type="primary"):
                    files = {}
                    if proof:
                        files["proof"] = (proof.name, proof.getvalue(), proof.type)
                    data = {
                        "payment_date": p_date.isoformat(), "payment_mode": p_mode,
                        "transaction_number": txn, "paid_amount": paid,
                        "remaining_balance": balance, "accountant_comment": comment,
                    }
                    with st.spinner("🔄 Processing payment..."):
                        r = api("POST", f"/invoices/{inv['id']}/pay",
                                token=st.session_state.token,
                                data=data, files=files if files else None)
                    if r.ok:
                        st.success("✅ Payment processed! Voucher generated.")
                        st.balloons()
                        st.rerun()
                    else:
                        st.error(r.text)
        st.markdown('</div>', unsafe_allow_html=True)
    brand_footer()


def all_invoices_page():
    brand_header("All Invoices", "Browse, filter, and download vouchers")

    if "inv_page" not in st.session_state:
        st.session_state.inv_page = 1

    f1, f2, f3 = st.columns([2, 2, 4])
    status_filter = f1.selectbox("Filter by Status",
        ["All", "Uploaded", "Pending Approval", "Approved", "Rejected", "Sent to Accountant", "Payment Done"])

    params = {"page": st.session_state.inv_page, "page_size": 25}
    if status_filter != "All":
        params["status"] = status_filter

    with st.spinner("🔄 Loading invoices..."):
        r = api("GET", "/invoices", token=st.session_state.token, params=params)

    if not r.ok:
        st.error("Failed to load invoices")
        brand_footer()
        return

    data = r.json()
    invoices = data.get("invoices", [])
    total = data.get("total", 0)
    page = data.get("page", 1)
    page_size = data.get("page_size", 25)
    total_pages = max(1, (total + page_size - 1) // page_size)

    f3.metric("Total Found", f"{total:,}")

    if total_pages > 1:
        pc1, pc2, pc3, pc4 = st.columns([1, 2, 1, 1])
        with pc1:
            if st.button("⬅ Previous", disabled=(page <= 1)):
                st.session_state.inv_page = max(1, st.session_state.inv_page - 1)
                st.rerun()
        with pc2:
            st.markdown(f"<div class='pagination-info'>Page <strong>{page}</strong> of <strong>{total_pages}</strong></div>", unsafe_allow_html=True)
        with pc3:
            if st.button("Next ➡", disabled=(page >= total_pages)):
                st.session_state.inv_page = min(total_pages, st.session_state.inv_page + 1)
                st.rerun()
        with pc4:
            go_page = st.number_input("Go to page", min_value=1, max_value=total_pages, value=page, label_visibility="collapsed")
            if go_page != page:
                st.session_state.inv_page = go_page
                st.rerun()

    if not invoices:
        st.info("No invoices found for this filter.")
        brand_footer()
        return

    selected_id = st.session_state.get("selected_invoice")

    for inv in invoices:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        c1, c2, c3, c4 = st.columns([2, 2, 2, 2])
        c1.write(f"**{inv['voucher_number']}**")
        c2.write(inv["vendor_name"])
        c3.write(f"₹{inv['amount']:,.2f}")
        c4.markdown(status_badge(inv["status"]), unsafe_allow_html=True)

        is_expanded = (selected_id == inv["id"])
        with st.expander(f"Details — {inv['invoice_number']}", expanded=is_expanded):
            render_flowchart(inv["status"])

            d1, d2 = st.columns(2)
            d1.write(f"**Vendor Email:** {inv.get('vendor_email') or '—'}")
            d1.write(f"**Invoice Date:** {inv['invoice_date'][:10]}")
            d1.write(f"**Due Date:** {inv['due_date'][:10]}")
            d2.write(f"**Uploaded:** {inv['created_at'][:19].replace('T', ' ')}")
            st.markdown(render_amount_breakdown(inv), unsafe_allow_html=True)
            if inv.get("approved_at"):
                d2.write(f"**Approved:** {inv['approved_at'][:19].replace('T', ' ')}")
            if inv.get("paid_amount"):
                d2.write(f"**Paid:** ₹{inv['paid_amount']:,.2f} on {inv['payment_date'][:10]}")
                d2.write(f"**Mode:** {inv['payment_mode']} | **Txn:** {inv['transaction_number']}")
            if inv.get("notes"):
                st.write(f"**Notes:** {inv['notes']}")
            if inv.get("approval_comments") and inv["status"] != "Rejected":
                st.success(f"**Approval Comments:** {inv['approval_comments']}")
            if inv.get("rejection_reason"):
                st.error(f"**Rejection Reason:** {inv['rejection_reason']}")

            b1, b2, b3, _ = st.columns([1, 1, 1, 3])
            if inv.get("invoice_attachment_path"):
                with b1:
                    with st.spinner("🔄 Loading..."):
                        att = api("GET", f"/invoices/{inv['id']}/attachment", token=st.session_state.token)
                    if att.ok:
                        st.download_button("📎 Invoice", data=att.content,
                                           file_name=f"invoice_{inv['invoice_number']}",
                                           key=f"att_{inv['id']}")
            if inv.get("payment_proof_path"):
                with b2:
                    with st.spinner("🔄 Loading..."):
                        pp = api("GET", f"/invoices/{inv['id']}/payment-proof", token=st.session_state.token)
                    if pp.ok:
                        st.download_button("💳 Proof", data=pp.content,
                                           file_name=f"proof_{inv['invoice_number']}",
                                           key=f"pp_{inv['id']}")
            if inv["status"] in ("Payment Done", "Sent to Accountant", "Approved"):
                with b3:
                    with st.spinner("🔄 Loading voucher..."):
                        vr = api("GET", f"/invoices/{inv['id']}/voucher", token=st.session_state.token)
                    if vr.ok:
                        st.download_button("📄 Voucher PDF", data=vr.content,
                                           file_name=f"VOUCHER_{inv['voucher_number']}.pdf",
                                           mime="application/pdf", key=f"vc_{inv['id']}")

            st.markdown("---")
            st.markdown("**📜 Audit History**")
            render_history(inv["id"], st.session_state.token)
        st.markdown('</div>', unsafe_allow_html=True)
    brand_footer()


def reports_page():
    brand_header("Reports & Analytics", "System-wide invoice metrics")

    with st.spinner("🔄 Loading reports..."):
        r = api("GET", "/admin/reports/summary", token=st.session_state.token)
    if not r.ok:
        st.error("Cannot load reports")
        return
    s = r.json()

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Invoices", f"{s['total_invoices']:,}")
    c2.metric("Total Invoice Amount", f"₹{s['total_invoice_amount']:,.2f}")
    c3.metric("Total Paid Amount", f"₹{s['total_paid_amount']:,.2f}")
    c4, c5, c6, c7, c8 = st.columns(5)
    c4.metric("Pending", s["pending_approval"])
    c5.metric("Approved", s["approved"])
    c6.metric("Sent to Accountant", s["sent_to_accountant"])
    c7.metric("Rejected", s["rejected"])
    c8.metric("Paid", sum(1 for i in [""] if False))  # placeholder
    brand_footer()


def monthly_report_page():
    brand_header("Monthly Report", "Detailed monthly invoice analytics")

    col1, col2 = st.columns(2)
    with col1:
        report_year = st.selectbox("Year", range(date.today().year, 2019, -1), key="mr_year")
    with col2:
        report_month = st.selectbox("Month", list(range(1, 13)),
                                     format_func=lambda m: calendar.month_name[m], key="mr_month")

    if st.button("Generate Report", use_container_width=True, type="primary"):
        with st.spinner("🔄 Generating report..."):
            r = api("GET", f"/reports/monthly?year={report_year}&month={report_month}", token=st.session_state.token)
        if r.ok:
            rpt = r.json()
            st.markdown(f"### {rpt['month_name']} {rpt['year']} Report")

            c1, c2, c3, c4, c5, c6 = st.columns(6)
            c1.metric("Total Invoices", rpt["total_invoices"])
            c2.metric("Approved", rpt["approved_invoices"])
            c3.metric("Rejected", rpt["rejected_invoices"])
            c4.metric("Paid", rpt["paid_invoices"])
            c5.metric("Pending Approval", rpt["pending_approval"])
            c6.metric("Pending Payment", rpt["pending_payment"])

            fin1, fin2, fin3, fin4, fin5, fin6, fin7 = st.columns(7)
            fin1.metric("Invoice Amount", f"₹{rpt.get('total_invoice_amount', rpt.get('total_amount', 0)):,.2f}")
            fin2.metric("GST Amount", f"₹{rpt.get('total_gst_amount', rpt.get('total_gst', 0)):,.2f}")
            fin3.metric("Gross Amount", f"₹{rpt.get('total_gross_amount', rpt.get('total_invoice_amount', 0) + rpt.get('total_gst', 0)):,.2f}")
            fin4.metric("TDS Amount", f"₹{rpt.get('total_tds_amount', rpt.get('total_tds', 0)):,.2f}")
            fin5.metric("Net Payable", f"₹{rpt.get('total_net_payable', rpt.get('total_amount', 0) - rpt.get('total_tds', 0)):,.2f}")
            fin6.metric("Total Paid", f"₹{rpt.get('total_paid', 0):,.2f}")
            fin7.metric("Outstanding", f"₹{rpt.get('outstanding_amount', rpt.get('outstanding_payable', 0)):,.2f}")

            if rpt.get("vendor_summary"):
                st.markdown("#### Vendor Summary")
                for vendor, data in rpt["vendor_summary"].items():
                    st.markdown(f"**• {vendor}**: {data['count']} invoices — ₹{data['amount']:,.2f} (GST: ₹{data['gst']:,.2f}, TDS: ₹{data['tds']:,.2f})")

            if rpt.get("accountant_summary"):
                st.markdown("#### Accountant Summary")
                for name, data in rpt["accountant_summary"].items():
                    st.markdown(f"**• {name}**: {data['count']} payments — ₹{data['paid']:,.2f}")

            st.markdown("---")
            ec1, ec2 = st.columns(2)
            with ec1:
                with st.spinner("🔄 Preparing Excel..."):
                    xl = api("GET", f"/export/excel?year={report_year}&month={report_month}", token=st.session_state.token).content
                st.download_button("📥 Export Excel", data=xl,
                    file_name=f"Monthly_Report_{report_year}_{report_month:02d}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            with ec2:
                with st.spinner("🔄 Preparing CSV..."):
                    csv_data = api("GET", f"/export/csv?year={report_year}&month={report_month}", token=st.session_state.token).content
                st.download_button("📥 Export CSV", data=csv_data,
                    file_name=f"Monthly_Report_{report_year}_{report_month:02d}.csv", mime="text/csv")
        else:
            st.error("Failed to generate report")
    brand_footer()


def fy_report_page():
    brand_header("Financial Year Report", "FY-wise invoice analytics")

    with st.spinner("🔄 Loading available FYs..."):
        r = api("GET", "/reports/available-fys", token=st.session_state.token)
    fys = r.json().get("fys", []) if r.ok else []

    fy = st.selectbox("Select Financial Year", fys if fys else ["FY 2025-26", "FY 2026-27"], key="fy_select")

    if st.button("Generate FY Report", use_container_width=True, type="primary"):
        with st.spinner("🔄 Generating report..."):
            r = api("GET", f"/reports/financial-year?fy={fy}", token=st.session_state.token)
        if r.ok:
            rpt = r.json()
            st.markdown(f"### {rpt['fy_label']} Report")

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Total Invoices", rpt["total_invoices"])
            c2.metric("Approved", rpt["approved_invoices"])
            c3.metric("Rejected", rpt["rejected_invoices"])
            c4.metric("Payments Made", rpt["total_payments"])

            fin1, fin2, fin3, fin4, fin5, fin6, fin7 = st.columns(7)
            fin1.metric("Invoice Amount", f"₹{rpt.get('total_invoice_amount', rpt.get('total_amount', 0)):,.2f}")
            fin2.metric("GST Amount", f"₹{rpt.get('total_gst_amount', rpt.get('total_gst', 0)):,.2f}")
            fin3.metric("Gross Amount", f"₹{rpt.get('total_gross_amount', 0):,.2f}")
            fin4.metric("TDS Amount", f"₹{rpt.get('total_tds_amount', rpt.get('total_tds', 0)):,.2f}")
            fin5.metric("Net Payable", f"₹{rpt.get('total_net_payable', 0):,.2f}")
            fin6.metric("Total Paid", f"₹{rpt.get('total_paid', 0):,.2f}")
            fin7.metric("Outstanding", f"₹{rpt.get('outstanding_amount', rpt.get('outstanding_payable', 0)):,.2f}")

            if rpt.get("vendor_totals"):
                st.markdown("#### Vendor-wise Totals")
                for vendor, data in rpt["vendor_totals"].items():
                    st.markdown(f"**• {vendor}**: {data['count']} invoices — Amount: ₹{data['amount']:,.2f} — Paid: ₹{data['paid']:,.2f}")

            if rpt.get("monthly_breakdown"):
                st.markdown("#### Monthly Breakdown")
                for month, data in rpt["monthly_breakdown"].items():
                    st.markdown(f"**• {month}**: {data['count']} invoices — ₹{data['amount']:,.2f}")

            if rpt.get("payment_mode_breakdown"):
                st.markdown("#### Payment Mode Breakdown")
                for mode, count in rpt["payment_mode_breakdown"].items():
                    st.markdown(f"**• {mode}**: {count} payments")

            st.markdown("---")
            fy_encoded = fy.replace(" ", "%20")
            ec1, ec2 = st.columns(2)
            with ec1:
                with st.spinner("🔄 Preparing Excel..."):
                    xl = api("GET", f"/export/excel?fy={fy_encoded}", token=st.session_state.token).content
                st.download_button("📥 Export Excel", data=xl,
                    file_name=f"FY_Report_{fy.replace(' ', '_')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            with ec2:
                with st.spinner("🔄 Preparing CSV..."):
                    csv_data = api("GET", f"/export/csv?fy={fy_encoded}", token=st.session_state.token).content
                st.download_button("📥 Export CSV", data=csv_data,
                    file_name=f"FY_Report_{fy.replace(' ', '_')}.csv", mime="text/csv")
        else:
            st.error("Failed to generate report")
    brand_footer()


def tds_report_page():
    brand_header("Monthly TDS Report", "Invoices where TDS was deducted")
    col1, col2 = st.columns(2)
    with col1:
        r_year = st.selectbox("Year", range(date.today().year, 2019, -1), key="tds_year")
    with col2:
        r_month = st.selectbox("Month", list(range(1, 13)),
                                format_func=lambda m: calendar.month_name[m], key="tds_month")
    if st.button("📊 Generate TDS Report", use_container_width=True, type="primary"):
        with st.spinner("🔄 Generating TDS report..."):
            r = api("GET", f"/reports/tds-monthly?year={r_year}&month={r_month}", token=st.session_state.token)
        if r.ok:
            data = r.json()
            st.success(f"**📊 {data['total_invoices_with_tds']}** invoices with TDS — Total TDS: ₹{data['total_tds_amount']:,.2f}")
            if data["invoices"]:
                for inv in data["invoices"]:
                    st.markdown(f"""
                    <div class="card">
                      <strong>{inv['invoice_number']}</strong> — {inv['vendor_name']}<br>
                      Amount: ₹{inv['amount']:,.2f} | GST: {inv['gst_tax_percent']}% (₹{inv['gst_tax_amount']:,.2f}) |
                       <span class="tds-highlight">TDS: {inv['tds_percent']}% (₹{inv['tds_amount']:,.2f})</span>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.info("No TDS invoices found for this period")
        else:
            st.error("Failed to load report")
    brand_footer()


def vouchers_page():
    brand_header("All Vouchers", "Browse, search, and download payment vouchers")

    with st.form("voucher_filter_form"):
        fc1, fc2, fc3, fc4 = st.columns(4)
        with fc1:
            v_search = st.text_input("Search", placeholder="Invoice #, Voucher #, Vendor...")
        with fc2:
            v_month = st.selectbox("Month", [None] + list(range(1, 13)),
                                    format_func=lambda m: "All" if m is None else calendar.month_name[m], key="v_month")
        with fc3:
            v_year = st.selectbox("Year", [None] + list(range(date.today().year, 2019, -1)),
                                   format_func=lambda y: "All" if y is None else str(y), key="v_year")
        with fc4:
            v_status = st.selectbox("Payment Status", ["All", "Paid", "Pending"], key="v_pstatus")
        submitted = st.form_submit_button("🔍 Search", use_container_width=True, type="primary")

    params = {}
    if v_search:
        params["search"] = v_search
    if v_month:
        params["month"] = v_month
    if v_year:
        params["year"] = v_year
    if v_status == "Paid":
        params["payment_status"] = "paid"
    elif v_status == "Pending":
        params["payment_status"] = "pending"

    with st.spinner("🔄 Loading vouchers..."):
        r = api("GET", "/vouchers", token=st.session_state.token, params=params)
    if not r.ok:
        st.error("Failed to load vouchers")
        brand_footer()
        return
    data = r.json()
    st.info(f"**📄 {data['total']}** voucher(s) found")

    if data["vouchers"]:
        if st.button("📥 Download All as ZIP", type="primary"):
            with st.spinner("🔄 Creating ZIP..."):
                zr = api("GET", "/vouchers/download-all", token=st.session_state.token)
            if zr.ok:
                st.download_button("💾 Save All Vouchers ZIP", data=zr.content,
                                   file_name="all_vouchers.zip", mime="application/zip")

        selected_ids = []
        for v in data["vouchers"]:
            st.markdown(f"""
            <div class="card">
              <strong>{v.get('voucher_number', v.get('filename', 'N/A'))}</strong> — {v.get('vendor_name', 'N/A')}<br>
              Invoice: {v.get('invoice_number', 'N/A')} | Amount: ₹{v.get('amount', 0):,.2f} | Paid: ₹{v.get('paid_amount', 0):,.2f}<br>
              Payment: {v.get('payment_mode') or '—'} | Date: {v.get('payment_date') or '—'}
            </div>
            """, unsafe_allow_html=True)
            c1, c2 = st.columns([1, 5])
            with c1:
                if v.get("exists"):
                    with st.spinner("🔄 Loading..."):
                        vr = api("GET", f"/invoices/{v['invoice_id']}/voucher", token=st.session_state.token)
                    if vr.ok:
                        st.download_button("📄 Download", data=vr.content,
                                           file_name=v.get("filename", "voucher.pdf"), mime="application/pdf",
                                           key=f"dl_{v['invoice_id']}")
            with c2:
                if st.checkbox("Select", key=f"sel_{v['invoice_id']}"):
                    selected_ids.append(str(v["invoice_id"]))

        if selected_ids:
            with st.spinner("🔄 Creating ZIP..."):
                zr = api("GET", f"/vouchers/download-selected?ids={','.join(selected_ids)}", token=st.session_state.token)
            if zr.ok:
                st.download_button("📥 Download Selected as ZIP", data=zr.content,
                                   file_name="selected_vouchers.zip", mime="application/zip")
    brand_footer()


def search_results_page():
    brand_header("Search Results", "Find invoices by any field")

    query = st.session_state.get("search_query", "")
    search_input = st.text_input("Search", value=query, placeholder="Invoice #, Voucher, Vendor, Amount, Status...",
                                  key="search_input_main")
    if search_input:
        st.session_state.search_query = search_input

    if st.session_state.get("search_query"):
        with st.spinner("🔄 Searching..."):
            r = api("GET", f"/search?q={st.session_state['search_query']}", token=st.session_state.token)
        if r.ok:
            result = r.json()
            st.info(f"Found **{result['total']}** results for **{st.session_state['search_query']}**")
            for inv in result.get("invoices", []):
                st.markdown('<div class="card">', unsafe_allow_html=True)
                c1, c2, c3, c4 = st.columns([2, 2, 2, 2])
                c1.write(f"**{inv['voucher_number']}**")
                c2.write(inv["vendor_name"])
                c3.write(f"₹{inv['amount']:,.2f}")
                c4.markdown(status_badge(inv["status"]), unsafe_allow_html=True)
                with st.expander(f"Details — {inv['invoice_number']}"):
                    d1, d2 = st.columns(2)
                    d1.write(f"**Invoice #:** {inv['invoice_number']}")
                    d1.write(f"**Invoice Date:** {inv['invoice_date'][:10]}")
                    d1.write(f"**Due Date:** {inv['due_date'][:10]}")
                    d2.markdown(render_amount_breakdown(inv), unsafe_allow_html=True)
                    if inv.get("notes"):
                        st.write(f"**Notes:** {inv['notes']}")
                st.markdown('</div>', unsafe_allow_html=True)
        else:
            st.error("Search failed")
    else:
        st.info("Enter a search term above to find invoices.")
    brand_footer()


def users_admin_page():
    brand_header("Admin Panel", "User management, invoice control, and system backup")

    tab1, tab2, tab3, tab4 = st.tabs(["👥 Users", "📋 All Invoices (Edit/Delete)", "💾 Backup & Restore", "📧 Email Settings"])

    with tab1:
        st.markdown("### Create New User")
        with st.form("create_user_form"):
            uc1, uc2 = st.columns(2)
            with uc1:
                new_email = st.text_input("Email *", placeholder="user@company.com")
                new_name = st.text_input("Full Name", placeholder="Full Name")
            with uc2:
                new_pwd = st.text_input("Password *", type="password", placeholder="Min 8 characters")
                new_role = st.selectbox("Role", ["uploader", "approver", "accountant", "admin"])
            if st.form_submit_button("➕ Create User", use_container_width=True, type="primary"):
                with st.spinner("🔄 Creating user..."):
                    r = api("POST", "/admin/users", token=st.session_state.token,
                            json={"email": new_email, "password": new_pwd,
                                  "full_name": new_name, "role": new_role})
                if r.ok:
                    st.success(f"User {new_email} created!")
                    st.rerun()
                else:
                    st.error(r.json().get("detail", "Creation failed"))

        st.markdown("---")
        st.markdown("### Existing Users")
        with st.spinner("🔄 Loading users..."):
            r = api("GET", "/admin/users", token=st.session_state.token)
        users = r.json() if r.ok else []
        for u in users:
            st.markdown(f"""
            <div class="card">
              <strong>{u['email']}</strong> — {u.get('full_name') or '—'} —
              <span class="status s-Uploaded">{u['role'].upper()}</span>
            </div>
            """, unsafe_allow_html=True)

    with tab2:
        st.markdown("### All Invoices — Edit or Delete")
        status_filter = st.selectbox("Filter by status", ["All", "Uploaded", "Pending Approval",
            "Approved", "Rejected", "Sent to Accountant", "Payment Done"], key="admin_inv_filter")
        params = {"page_size": 100}
        if status_filter != "All":
            params["status"] = status_filter
        with st.spinner("🔄 Loading invoices..."):
            r = api("GET", "/invoices", token=st.session_state.token, params=params)
        data = r.json() if r.ok else {}
        invoices = data.get("invoices", []) if isinstance(data, dict) else data
        if not invoices:
            st.info("No invoices found")
        for inv in invoices:
            with st.expander(f"{inv['invoice_number']} — {inv['vendor_name']} — ₹{inv['amount']:,.2f}"):
                c1, c2 = st.columns([3, 1])
                with c1:
                    with st.form(f"edit_{inv['id']}"):
                        e_vendor = st.text_input("Vendor", value=inv['vendor_name'])
                        e_vendor_email = st.text_input("Vendor Email", value=inv.get('vendor_email') or '')
                        e_inv_no = st.text_input("Invoice #", value=inv['invoice_number'])
                        e_amount = st.number_input("Amount", value=float(inv['amount']), step=100.0)
                        e_gst = st.number_input("GST %", value=float(inv['gst_tax_percent']), step=0.5)
                        e_tds = st.number_input("TDS %", value=float(inv['tds_percent']), step=0.5)
                        e_notes = st.text_area("Notes", value=inv.get('notes') or '')
                        if st.form_submit_button("💾 Save Changes", type="primary"):
                            upd = {"vendor_name": e_vendor, "vendor_email": e_vendor_email or None,
                                   "invoice_number": e_inv_no, "amount": e_amount,
                                   "gst_tax_percent": e_gst, "tds_percent": e_tds,
                                   "notes": e_notes or None}
                            with st.spinner("🔄 Saving..."):
                                r2 = api("PUT", f"/admin/invoices/{inv['id']}",
                                         token=st.session_state.token, json=upd)
                            if r2.ok:
                                st.success("Updated!")
                                st.rerun()
                            else:
                                st.error(r2.json().get("detail", "Update failed"))
                with c2:
                    st.markdown("#### Delete")
                    st.warning("⚠️ Irreversible")
                    if st.button(f"🗑 Delete {inv['invoice_number']}", key=f"del_{inv['id']}", type="secondary"):
                        with st.spinner("🔄 Deleting..."):
                            r3 = api("DELETE", f"/admin/invoices/{inv['id']}", token=st.session_state.token)
                        if r3.ok:
                            st.success("Deleted!")
                            st.rerun()
                        else:
                            st.error(r3.json().get("detail", "Delete failed"))

    with tab3:
        st.markdown("### System Backup")
        st.info("Download a complete backup of the database, uploaded files, and generated vouchers.")
        if st.button("📥 Generate & Download Backup ZIP", use_container_width=True, type="primary"):
            with st.spinner("🔄 Compressing backup..."):
                r = api("GET", "/admin/backup", token=st.session_state.token)
            if r.ok:
                st.download_button("💾 Save Backup File", data=r.content,
                    file_name=f"invoiceflow_backup_{date.today().isoformat()}.zip",
                    mime="application/zip", use_container_width=True, type="primary")
            else:
                st.error("Backup generation failed")

    with tab4:
        st.markdown("### Email Integration Settings")
        st.info("Configure email notifications for invoice approvals, rejections, and payment processing.")
        st.markdown("""
#### Option 1: Gmail App Password (Easiest)
1. Enable 2-Factor Authentication on your Gmail account
2. Go to https://myaccount.google.com/apppasswords
3. Generate an App Password for "Mail" on "Windows Computer"
4. Copy the 16-character password

Edit `C:\\InvoiceFlow\\.env` and set:
```
SMTP_HOST="smtp.gmail.com"
SMTP_PORT=587
SMTP_USER="your-email@gmail.com"
SMTP_PASSWORD="your-16-char-app-password"
SMTP_FROM="your-email@gmail.com"
APPROVER_EMAILS="approver1@email.com,approver2@email.com"
ACCOUNTANT_EMAIL="accountant@email.com"
```

#### Option 2: Gmail OAuth (Send as any user)
Requires Google Cloud Project:
1. Go to https://console.cloud.google.com/apis/credentials
2. Create OAuth 2.0 Client ID (Web application)
3. Add redirect URI: `https://192.168.1.56:8000/auth/gmail/callback`
4. Set in `.env`:
```
GMAIL_CLIENT_ID="your-client-id"
GMAIL_CLIENT_SECRET="your-client-secret"
```
5. Users can click "Connect Gmail" in their profile to authorize

#### Option 3: Microsoft Outlook OAuth
Requires Azure AD app registration:
1. Register an app at https://portal.azure.com
2. Set redirect URI: `https://192.168.1.56:8000/auth/outlook/callback`
3. Set in `.env`:
```
OUTLOOK_CLIENT_ID="your-client-id"
OUTLOOK_CLIENT_SECRET="your-client-secret"
OUTLOOK_TENANT_ID="common"
```

> **Note:** The backend must be restarted after changing `.env` settings.
""")

        st.markdown("---")
        st.markdown("### 📬 Send Test Email")
        test_to = st.text_input("Recipient email", key="test_email_to", placeholder="test@example.com")
        if st.button("Send Test", use_container_width=True, type="primary") and test_to:
            with st.spinner("🔄 Sending..."):
                r = api("POST", "/admin/test-email", token=st.session_state.token, data={"to_email": test_to})
            try:
                resp = r.json()
                if r.ok and resp.get("ok"):
                    st.success(resp.get("message", "Email sent!"))
                else:
                    st.error(resp.get("message") or resp.get("detail") or "Email delivery failed")
            except Exception:
                st.error(f"Request failed (HTTP {r.status_code}). Check SMTP settings in .env.")

    brand_footer()


def vendor_master_page():
    brand_header("Vendor Master", "Manage vendors, documents, and bank details")

    tab1, tab2, tab3 = st.tabs(["📋 All Vendors", "➕ Add Vendor", "📄 Upload Document"])

    with tab1:
        st.markdown("### All Vendors")
        with st.spinner("🔄 Loading vendors..."):
            vr = api("GET", "/vendors?page_size=100", token=st.session_state.token)
        vdata = vr.json() if vr.ok else {}
        vendors = vdata.get("vendors", []) if isinstance(vdata, dict) else vdata
        if not vendors:
            st.info("No vendors found. Add your first vendor in the 'Add Vendor' tab.")
        for v in vendors:
            status_cls = "s-Approved" if v["is_active"] else "s-Rejected"
            status_text = "Active" if v["is_active"] else "Inactive"
            with st.expander(f"{v['vendor_code']} — {v['vendor_name']} [{status_text}]"):
                c1, c2 = st.columns(2)
                with c1:
                    st.write(f"**Email:** {v.get('vendor_email') or '—'}")
                    st.write(f"**Phone:** {v.get('vendor_phone') or '—'}")
                    st.write(f"**Address:** {v.get('vendor_address') or '—'}")
                    st.write(f"**GST:** {v.get('gst_number') or '—'}")
                    st.write(f"**PAN:** {v.get('pan_number') or '—'}")
                with c2:
                    st.write(f"**Bank Details:** {v.get('bank_details') or '—'}")
                    st.write(f"**Created By:** {v.get('created_by_name') or '—'}")
                    st.write(f"**Created:** {v['created_at'][:10]}")
                    st.markdown(f"**Status:** <span class='status {status_cls}'>{status_text}</span>", unsafe_allow_html=True)
                ec1, ec2, ec3 = st.columns(3)
                with ec1:
                    if v.get("document_path"):
                        with st.spinner("🔄 Loading document..."):
                            doc = api("GET", f"/vendors/{v['id']}/document", token=st.session_state.token)
                        if doc.ok:
                            st.download_button("📥 Download Document", data=doc.content,
                                               file_name=os.path.basename(v["document_path"]),
                                               key=f"vdoc_{v['id']}")
                with ec2:
                    if v["is_active"]:
                        if st.button("🔴 Deactivate", key=f"deact_{v['id']}", type="secondary"):
                            with st.spinner("🔄 Updating..."):
                                r = api("DELETE", f"/vendors/{v['id']}", token=st.session_state.token)
                            if r.ok:
                                st.success("Vendor deactivated")
                                st.rerun()
                    else:
                        if st.button("🟢 Activate", key=f"act_{v['id']}", type="primary"):
                            with st.spinner("🔄 Updating..."):
                                r = api("PUT", f"/vendors/{v['id']}", token=st.session_state.token, json={"is_active": True})
                            if r.ok:
                                st.success("Vendor activated")
                                st.rerun()
                with ec3:
                    with st.form(f"edit_vendor_{v['id']}"):
                        st.markdown("**Edit Vendor**")
                        e_name = st.text_input("Name", value=v["vendor_name"])
                        e_email = st.text_input("Email", value=v.get("vendor_email") or "")
                        e_phone = st.text_input("Phone", value=v.get("vendor_phone") or "")
                        e_address = st.text_area("Address", value=v.get("vendor_address") or "")
                        e_bank = st.text_area("Bank Details", value=v.get("bank_details") or "")
                        e_gst = st.text_input("GST #", value=v.get("gst_number") or "")
                        e_pan = st.text_input("PAN #", value=v.get("pan_number") or "")
                        if st.form_submit_button("💾 Save", type="primary"):
                            with st.spinner("🔄 Saving..."):
                                r = api("PUT", f"/vendors/{v['id']}", token=st.session_state.token,
                                        json={"vendor_name": e_name, "vendor_email": e_email or None,
                                              "vendor_phone": e_phone or None, "vendor_address": e_address or None,
                                              "bank_details": e_bank or None, "gst_number": e_gst or None,
                                              "pan_number": e_pan or None})
                            if r.ok:
                                st.success("Updated!")
                                st.rerun()
                            else:
                                st.error(r.json().get("detail", "Update failed"))

    with tab2:
        st.markdown("### Add New Vendor")
        with st.form("add_vendor_form"):
            ac1, ac2 = st.columns(2)
            with ac1:
                new_vname = st.text_input("Vendor Name *", placeholder="Company Name")
                new_vemail = st.text_input("Vendor Email", placeholder="vendor@company.com")
                new_vphone = st.text_input("Vendor Phone", placeholder="+91 98765 43210")
                new_vaddress = st.text_area("Vendor Address", placeholder="Full address...")
            with ac2:
                new_vbank = st.text_area("Bank Details", placeholder="Bank Name, A/C, IFSC...")
                new_vgst = st.text_input("GST Number", placeholder="22AAAAA0000A1Z5")
                new_vpan = st.text_input("PAN Number", placeholder="AAAAA0000A")
            if st.form_submit_button("➕ Add Vendor", use_container_width=True, type="primary"):
                if not new_vname:
                    st.error("Vendor name is required")
                else:
                    with st.spinner("🔄 Creating vendor..."):
                        r = api("POST", "/vendors", token=st.session_state.token,
                                json={"vendor_name": new_vname, "vendor_email": new_vemail or None,
                                      "vendor_phone": new_vphone or None, "vendor_address": new_vaddress or None,
                                      "bank_details": new_vbank or None, "gst_number": new_vgst or None,
                                      "pan_number": new_vpan or None})
                    if r.ok:
                        st.success(f"Vendor '{new_vname}' created! Code: {r.json()['vendor_code']}")
                        st.rerun()
                    else:
                        st.error(r.json().get("detail", "Creation failed"))

    with tab3:
        st.markdown("### Upload Vendor Document")
        with st.spinner("🔄 Loading vendors..."):
            vr = api("GET", "/vendors?page_size=100", token=st.session_state.token)
        vdata = vr.json() if vr.ok else {}
        vendors = vdata.get("vendors", []) if isinstance(vdata, dict) else vdata
        if not vendors:
            st.info("No vendors available. Add a vendor first.")
        else:
            with st.form("upload_vendor_doc"):
                doc_vendor = st.selectbox("Select Vendor", [v["vendor_name"] for v in vendors])
                doc_file = st.file_uploader("Upload Document", type=["pdf", "png", "jpg", "jpeg", "doc", "docx"])
                if st.form_submit_button("📤 Upload Document", use_container_width=True, type="primary"):
                    if not doc_file:
                        st.error("Please select a file")
                    else:
                        vendor_id = next(v["id"] for v in vendors if v["vendor_name"] == doc_vendor)
                        files = {"document": (doc_file.name, doc_file.getvalue(), doc_file.type)}
                        with st.spinner("🔄 Uploading..."):
                            r = api("POST", f"/vendors/{vendor_id}/upload-document",
                                    token=st.session_state.token, files=files)
                        if r.ok:
                            st.success("Document uploaded successfully!")
                        else:
                            st.error(r.json().get("detail", "Upload failed"))

    brand_footer()


def vendor_wise_report_page():
    brand_header("Vendor-Wise Report", "Analyze invoices by vendor")

    tab1, tab2 = st.tabs(["📅 Monthly Report", "📆 Date Range Report"])

    with tab1:
        vc1, vc2 = st.columns(2)
        with vc1:
            vw_year = st.selectbox("Year", range(date.today().year, 2019, -1), key="vw_year")
        with vc2:
            vw_month = st.selectbox("Month", list(range(1, 13)),
                                     format_func=lambda m: calendar.month_name[m], key="vw_month")

        if st.button("📊 Generate Vendor Report", use_container_width=True, type="primary", key="gen_vw"):
            with st.spinner("🔄 Generating report..."):
                r = api("GET", f"/reports/vendor-wise?year={vw_year}&month={vw_month}", token=st.session_state.token)
            if r.ok:
                rpt = r.json()
                st.markdown(f"### {rpt['month_name']} {rpt['year']} — Vendor Summary")

                c1, c2, c3, c4, c5, c6, c7 = st.columns(7)
                c1.metric("Total Invoices", rpt["total_invoices"])
                c2.metric("Invoice Amount", f"₹{rpt.get('total_invoice_amount', rpt.get('total_amount', 0)):,.2f}")
                c3.metric("GST Amount", f"₹{rpt.get('total_gst_amount', rpt.get('total_gst', 0)):,.2f}")
                c4.metric("Gross Amount", f"₹{rpt.get('total_gross_amount', 0):,.2f}")
                c5.metric("TDS Amount", f"₹{rpt.get('total_tds_amount', rpt.get('total_tds', 0)):,.2f}")
                c6.metric("Net Payable", f"₹{rpt.get('total_net_payable', 0):,.2f}")
                c7.metric("Paid", f"₹{rpt.get('total_paid', 0):,.2f}")

                if rpt.get("vendors"):
                    st.markdown("#### Vendor Details")
                    for vd in rpt["vendors"]:
                        with st.expander(f"**{vd['vendor_name']}** — {vd['total_invoices']} invoices — ₹{vd['total_amount']:,.2f}"):
                            rc1, rc2, rc3, rc4 = st.columns(4)
                            rc1.metric("Invoices", vd["total_invoices"])
                            rc2.metric("Amount", f"₹{vd['total_amount']:,.2f}")
                            rc3.metric("Paid", f"₹{vd['total_paid']:,.2f}")
                            rc4.metric("Pending", f"₹{vd['pending_amount']:,.2f}")
                            rc1, rc2, rc3 = st.columns(3)
                            rc1.metric("Approved", vd["approved_invoices"])
                            rc2.metric("Rejected", vd["rejected_invoices"])
                            rc3.metric("Pending", vd["pending_invoices"])

                st.markdown("---")
                ec1, ec2 = st.columns(2)
                with ec1:
                    with st.spinner("🔄 Preparing Excel..."):
                        xl = api("GET", f"/export/vendor-wise-excel?year={vw_year}&month={vw_month}", token=st.session_state.token).content
                    st.download_button("📥 Export Excel", data=xl,
                        file_name=f"Vendor_Wise_{calendar.month_name[vw_month]}_{vw_year}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
                with ec2:
                    with st.spinner("🔄 Preparing CSV..."):
                        csv_data = api("GET", f"/export/vendor-wise-csv?year={vw_year}&month={vw_month}", token=st.session_state.token).content
                    st.download_button("📥 Export CSV", data=csv_data,
                        file_name=f"Vendor_Wise_{calendar.month_name[vw_month]}_{vw_year}.csv", mime="text/csv")
            else:
                st.error("Failed to generate report")

    with tab2:
        st.markdown("### Date Range Vendor Report")
        dc1, dc2 = st.columns(2)
        with dc1:
            date_from = st.date_input("Start Date", value=date.today().replace(day=1), key="vw_df")
        with dc2:
            date_to = st.date_input("End Date", value=date.today(), key="vw_dt")

        if st.button("📊 Generate Date Range Report", use_container_width=True, type="primary", key="gen_vw_date"):
            with st.spinner("🔄 Generating report..."):
                r = api("GET", f"/reports/vendor-wise-date?date_from={date_from.isoformat()}&date_to={date_to.isoformat()}",
                        token=st.session_state.token)
            if r.ok:
                rpt = r.json()
                st.markdown(f"### {rpt['date_from']} to {rpt['date_to']} — Vendor Summary")

                c1, c2, c3, c4, c5, c6, c7 = st.columns(7)
                c1.metric("Total Invoices", rpt["total_invoices"])
                c2.metric("Invoice Amount", f"₹{rpt.get('total_invoice_amount', rpt.get('total_amount', 0)):,.2f}")
                c3.metric("GST Amount", f"₹{rpt.get('total_gst_amount', rpt.get('total_gst', 0)):,.2f}")
                c4.metric("Gross Amount", f"₹{rpt.get('total_gross_amount', 0):,.2f}")
                c5.metric("TDS Amount", f"₹{rpt.get('total_tds_amount', rpt.get('total_tds', 0)):,.2f}")
                c6.metric("Net Payable", f"₹{rpt.get('total_net_payable', 0):,.2f}")
                c7.metric("Paid", f"₹{rpt.get('total_paid', 0):,.2f}")

                if rpt.get("vendors"):
                    st.markdown("#### Vendor Details")
                    for vd in rpt["vendors"]:
                        with st.expander(f"**{vd['vendor_name']}** — {vd['total_invoices']} invoices — ₹{vd['total_amount']:,.2f}"):
                            rc1, rc2, rc3, rc4 = st.columns(4)
                            rc1.metric("Invoices", vd["total_invoices"])
                            rc2.metric("Amount", f"₹{vd['total_amount']:,.2f}")
                            rc3.metric("Paid", f"₹{vd['total_paid']:,.2f}")
                            rc4.metric("Pending", f"₹{vd['pending_amount']:,.2f}")
                            rc1, rc2, rc3 = st.columns(3)
                            rc1.metric("Approved", vd["approved_invoices"])
                            rc2.metric("Rejected", vd["rejected_invoices"])
                            rc3.metric("Pending", vd["pending_invoices"])
            else:
                st.error("Failed to generate report")
    brand_footer()


# ====================== Main ======================
oauth_result = st.query_params.get("oauth")
if oauth_result:
    st.session_state.oauth_message = f"✅ {oauth_result.replace('_', ' ').title()}! Sign out and back in to refresh your profile."
    st.query_params.clear()
    st.rerun()

if st.session_state.get("oauth_message"):
    msg = st.session_state.oauth_message
    if "error" in msg.lower():
        st.error(msg)
    else:
        st.success(msg)
    st.session_state.oauth_message = ""

if not st.session_state.token:
    login_page()
else:
    page = render_sidebar()
    routes = {
        "🏠 Dashboard": dashboard_page,
        "📤 Upload Invoice": upload_page,
        "🎯 Approvals": approver_review_page,
        "💼 Payments": accountant_page,
        "📋 All Invoices": all_invoices_page,
        "👥 Admin Panel": users_admin_page,
        "📈 Reports": reports_page,
        "📈 Monthly Report": monthly_report_page,
        "📊 Financial Year Report": fy_report_page,
        "👥 Vendor-Wise Report": vendor_wise_report_page,
        "📋 TDS Report": tds_report_page,
        "📄 Vouchers": vouchers_page,
        "🔍 Search Results": search_results_page,
        "🏢 Vendor Master": vendor_master_page,
    }
    routes.get(page, dashboard_page)()
