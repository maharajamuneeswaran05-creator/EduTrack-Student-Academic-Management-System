"""EduTrack Pro design tokens and centralized Streamlit stylesheet."""

from __future__ import annotations

import streamlit as st

# Core palette — Deep Navy Sidebar + Crisp Slate Canvas + Blue/Violet Accents
NAVY_950 = "#0B1120"
NAVY_900 = "#0F172A"
NAVY_800 = "#1E293B"
NAVY_700 = "#334155"

BLUE_600 = "#2563EB"
BLUE_500 = "#3B82F6"
INDIGO_600 = "#4F46E5"
VIOLET_600 = "#7C3AED"
VIOLET_500 = "#8B5CF6"

EMERALD_600 = "#059669"
AMBER_600 = "#D97706"
ROSE_600 = "#DC2626"

BG_CANVAS = "#F8FAFC"
SURFACE = "#FFFFFF"
BORDER_SUBTLE = "#E2E8F0"
TEXT_PRIMARY = "#0F172A"
TEXT_SECONDARY = "#475569"
TEXT_MUTED = "#64748B"

_PRO_STYLESHEET = f"""
<style>
/* Main canvas spacing and clean typography */
.stApp {{
    background-color: {BG_CANVAS};
    color: {TEXT_PRIMARY};
}}

.block-container {{
    padding-top: 1.5rem;
    padding-bottom: 2.5rem;
    max-width: 1400px;
}}

/* Deep navy SaaS sidebar */
[data-testid="stSidebar"] {{
    background: linear-gradient(180deg, {NAVY_950} 0%, {NAVY_900} 55%, #161E38 100%);
    border-right: 1px solid rgba(148, 163, 184, 0.16);
}}

[data-testid="stSidebar"] * {{
    color: #E2E8F0;
}}

[data-testid="stSidebar"] hr {{
    border-color: rgba(148, 163, 184, 0.18);
    margin: 0.9rem 0;
}}

/* Sidebar navigation pills */
[data-testid="stSidebar"] [data-testid="stRadio"] > div {{
    gap: 0.25rem;
}}

[data-testid="stSidebar"] [data-testid="stRadio"] label {{
    padding: 0.5rem 0.75rem;
    border-radius: 10px;
    border: 1px solid transparent;
    transition: background-color 0.15s ease, border-color 0.15s ease;
    margin-bottom: 0.1rem;
}}

[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {{
    background-color: rgba(59, 130, 246, 0.14);
    border-color: rgba(99, 102, 241, 0.28);
}}

[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {{
    background: linear-gradient(90deg, rgba(37, 99, 235, 0.28), rgba(124, 58, 237, 0.22));
    border: 1px solid rgba(96, 165, 250, 0.55);
    font-weight: 600;
}}

[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p {{
    color: #FFFFFF !important;
    font-weight: 600;
}}

/* Sidebar inputs & buttons readable on dark surface */
[data-testid="stSidebar"] input {{
    background-color: rgba(30, 41, 59, 0.92) !important;
    color: #F8FAFC !important;
    border: 1px solid rgba(148, 163, 184, 0.3) !important;
    border-radius: 8px !important;
}}

[data-testid="stSidebar"] [data-testid="stNumberInput"] button {{
    background-color: rgba(30, 41, 59, 0.92) !important;
    color: #F8FAFC !important;
    border-color: rgba(148, 163, 184, 0.3) !important;
}}

[data-testid="stSidebar"] .stButton > button {{
    background: linear-gradient(135deg, {BLUE_600}, {VIOLET_600});
    color: #FFFFFF !important;
    border: none;
    border-radius: 10px;
    font-weight: 600;
    padding: 0.45rem 0.9rem;
}}

[data-testid="stSidebar"] .stButton > button:hover {{
    filter: brightness(1.08);
}}

[data-testid="stSidebar"] [data-testid="stExpander"] {{
    background-color: rgba(30, 41, 59, 0.52);
    border: 1px solid rgba(148, 163, 184, 0.18);
    border-radius: 10px;
}}

/* Sidebar brand block */
.et-brand {{
    padding: 0.35rem 0.15rem 0.2rem 0.15rem;
}}

.et-brand-row {{
    display: flex;
    align-items: center;
    gap: 0.55rem;
}}

.et-brand-icon {{
    width: 34px;
    height: 34px;
    border-radius: 10px;
    background: linear-gradient(135deg, {BLUE_600}, {VIOLET_600});
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 1.05rem;
    font-weight: 700;
    color: #FFFFFF !important;
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.35);
}}

.et-brand-title {{
    font-size: 1.15rem;
    font-weight: 700;
    letter-spacing: -0.01em;
    color: #FFFFFF !important;
    line-height: 1.1;
}}

.et-pro-pill {{
    display: inline-block;
    font-size: 0.65rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    padding: 0.12rem 0.45rem;
    border-radius: 999px;
    background: linear-gradient(135deg, {BLUE_600}, {VIOLET_600});
    color: #FFFFFF !important;
    vertical-align: middle;
    margin-left: 0.3rem;
}}

.et-brand-sub {{
    font-size: 0.76rem;
    color: #94A3B8 !important;
    margin-top: 0.3rem;
}}

.et-nav-label {{
    font-size: 0.68rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.09em;
    color: #94A3B8 !important;
    margin: 0.25rem 0 0.35rem 0.25rem;
}}

/* Elevated white rounded cards & KPI metric cards */
[data-testid="stMetric"] {{
    background-color: {SURFACE};
    border: 1px solid {BORDER_SUBTLE};
    border-top: 3px solid {BLUE_600};
    border-radius: 12px;
    padding: 0.9rem 1.05rem;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05), 0 1px 2px rgba(15, 23, 42, 0.03);
}}

[data-testid="stMetricLabel"] p {{
    font-size: 0.78rem !important;
    font-weight: 600 !important;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: {TEXT_MUTED} !important;
}}

[data-testid="stMetricValue"] {{
    font-size: 1.65rem !important;
    font-weight: 700 !important;
    color: {TEXT_PRIMARY} !important;
}}

[data-testid="stVerticalBlockBorderWrapper"] {{
    background-color: {SURFACE};
    border-color: {BORDER_SUBTLE} !important;
    border-radius: 12px !important;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
}}

/* Hero header banner */
.et-hero {{
    background: linear-gradient(135deg, #FFFFFF 0%, #EEF2FF 58%, #F5F3FF 100%);
    border: 1px solid #DBEAFE;
    border-left: 4px solid {BLUE_600};
    border-radius: 14px;
    padding: 1.15rem 1.35rem;
    margin-bottom: 1.1rem;
    box-shadow: 0 2px 8px rgba(37, 99, 235, 0.06);
}}

.et-hero-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.5rem;
    margin-bottom: 0.25rem;
}}

.et-eyebrow {{
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: {INDIGO_600};
}}

.et-date-pill {{
    font-size: 0.76rem;
    font-weight: 600;
    color: {TEXT_SECONDARY};
    background-color: rgba(255, 255, 255, 0.85);
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 999px;
    padding: 0.2rem 0.7rem;
}}

.et-hero-title {{
    font-size: 1.55rem;
    font-weight: 700;
    color: {TEXT_PRIMARY};
    letter-spacing: -0.015em;
    margin: 0.1rem 0 0.25rem 0;
}}

.et-hero-sub {{
    font-size: 0.9rem;
    color: {TEXT_SECONDARY};
    margin: 0;
}}

/* Section headers */
.et-sec-hdr {{
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 0.4rem;
    margin: 0.35rem 0 0.55rem 0;
}}

.et-sec-title {{
    font-size: 1.05rem;
    font-weight: 700;
    color: {TEXT_PRIMARY};
    margin: 0;
}}

.et-sec-sub {{
    font-size: 0.82rem;
    color: {TEXT_MUTED};
    margin: 0.1rem 0 0 0;
}}

/* Semantic badges */
.et-badge-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem;
    margin: 0.25rem 0 0.5rem 0;
}}

.et-badge {{
    display: inline-block;
    font-size: 0.74rem;
    font-weight: 600;
    padding: 0.18rem 0.6rem;
    border-radius: 999px;
    border: 1px solid transparent;
}}

.et-badge-success {{ background: #ECFDF5; color: #047857; border-color: #A7F3D0; }}
.et-badge-warning {{ background: #FFFBEB; color: #B45309; border-color: #FDE68A; }}
.et-badge-danger  {{ background: #FEF2F2; color: #B91C1C; border-color: #FECACA; }}
.et-badge-info    {{ background: #EFF6FF; color: #1D4ED8; border-color: #BFDBFE; }}
.et-badge-violet  {{ background: #F5F3FF; color: #6D28D9; border-color: #DDD6FE; }}
.et-badge-neutral {{ background: #F1F5F9; color: #334155; border-color: #CBD5E1; }}

/* Empty state & alert callouts */
.et-empty {{
    background-color: {SURFACE};
    border: 1px dashed #CBD5E1;
    border-radius: 12px;
    padding: 1.35rem 1.25rem;
    text-align: center;
    margin: 0.5rem 0;
}}

.et-empty-title {{
    font-size: 0.98rem;
    font-weight: 700;
    color: {TEXT_PRIMARY};
    margin-bottom: 0.25rem;
}}

.et-empty-desc {{
    font-size: 0.85rem;
    color: {TEXT_SECONDARY};
    margin: 0;
}}

.et-alert {{
    background: #FFFBEB;
    border: 1px solid #FDE68A;
    border-left: 4px solid {AMBER_600};
    border-radius: 10px;
    padding: 0.75rem 1rem;
    margin: 0.4rem 0 0.8rem 0;
}}

.et-alert-danger {{
    background: #FEF2F2;
    border: 1px solid #FECACA;
    border-left: 4px solid {ROSE_600};
}}

.et-alert-title {{
    font-size: 0.86rem;
    font-weight: 700;
    color: {TEXT_PRIMARY};
    margin-bottom: 0.15rem;
}}

.et-alert-body {{
    font-size: 0.83rem;
    color: {TEXT_SECONDARY};
    margin: 0;
}}

/* Refined tabs and primary buttons in main area */
.stTabs [data-baseweb="tab-list"] {{
    gap: 0.35rem;
    border-bottom: 1px solid {BORDER_SUBTLE};
}}

.stTabs [data-baseweb="tab"] {{
    border-radius: 8px 8px 0 0;
    padding: 0.45rem 0.95rem;
    font-weight: 600;
    color: {TEXT_SECONDARY};
}}

.stTabs [aria-selected="true"] {{
    color: {BLUE_600} !important;
    background-color: #EFF6FF;
}}

.stButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primary"] {{
    background: linear-gradient(135deg, {BLUE_600}, {INDIGO_600});
    border: none;
    border-radius: 9px;
    font-weight: 600;
}}

.stDownloadButton > button {{
    border-radius: 9px;
    border: 1px solid #CBD5E1;
    font-weight: 600;
}}

/* Activity feed item */
.et-activity-item {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.55rem 0.25rem;
    border-bottom: 1px solid #F1F5F9;
    gap: 0.75rem;
}}

.et-activity-item:last-child {{
    border-bottom: none;
}}

.et-activity-main {{
    font-size: 0.86rem;
    color: {TEXT_PRIMARY};
}}

.et-activity-date {{
    font-size: 0.76rem;
    font-weight: 600;
    color: {TEXT_MUTED};
    white-space: nowrap;
}}
</style>
"""


def inject_pro_theme() -> None:
    """Inject EduTrack Pro CSS once per render cycle."""
    st.markdown(_PRO_STYLESHEET, unsafe_allow_html=True)
