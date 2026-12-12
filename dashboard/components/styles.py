"""Apple Pro / Swiss Industrial Precision CSS tokens and hairline component styles."""

from __future__ import annotations

import streamlit as st

COMMAND_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

:root {
    --bg-canvas: #0B0C0E;
    --bg-surface: #141518;
    --bg-elevated: #1C1E22;
    --border-hairline: #262930;
    --border-hover: #383D47;
    --text-primary: #F4F4F5;
    --text-secondary: #8A8F98;
    --accent-blue: #0A84FF;
    --ease-apple: cubic-bezier(0.22, 1, 0.36, 1);
}

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'SF Pro Text', sans-serif;
    color: var(--text-primary);
    -webkit-font-smoothing: antialiased;
}

.stApp {
    background-color: var(--bg-canvas);
}

[data-testid="stHeader"] {
    background: rgba(11, 12, 14, 0.85) !important;
    backdrop-filter: blur(12px);
    border-bottom: 1px solid var(--border-hairline);
}

.block-container {
    padding-top: 3.15rem !important;
    padding-bottom: 2rem !important;
    max-width: 1480px;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background-color: #0F1013 !important;
    border-right: 1px solid var(--border-hairline) !important;
}

[data-testid="stSidebar"] .block-container {
    padding-top: 1.25rem !important;
}

/* Minimalist single-line masthead */
.cmd-header {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 1rem;
    padding: 0 0 0.85rem 0;
    margin-bottom: 0.95rem;
    border-bottom: 1px solid var(--border-hairline);
}

.cmd-title {
    font-size: 1.32rem;
    font-weight: 600;
    letter-spacing: -0.025em;
    color: var(--text-primary);
    line-height: 1.2;
    margin: 0;
}

.cmd-subtitle {
    font-size: 0.82rem;
    font-weight: 400;
    color: var(--text-secondary);
    margin: 0.15rem 0 0 0;
}

.cmd-meta {
    display: flex;
    align-items: center;
    gap: 0.55rem;
    font-size: 0.8125rem;
    font-weight: 500;
    color: var(--text-secondary);
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
}

.cmd-meta-live {
    color: var(--text-primary);
    font-weight: 600;
}

.cmd-sep {
    color: #3F444E;
}

/* 5-Card Hairline KPI Strip */
.kpi-grid {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 0.75rem;
    margin-bottom: 1rem;
}

@media (max-width: 1100px) {
    .kpi-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}

.kpi-card {
    background-color: var(--bg-surface);
    border: 1px solid var(--border-hairline);
    border-radius: 10px;
    padding: 0.85rem 1rem;
    transition: border-color 160ms var(--ease-apple), background-color 160ms var(--ease-apple);
}

.kpi-card:hover {
    border-color: var(--border-hover);
    background-color: var(--bg-elevated);
}

.kpi-label {
    font-size: 0.78rem;
    font-weight: 500;
    color: var(--text-secondary);
    margin-bottom: 0.35rem;
}

.kpi-value {
    font-size: 1.52rem;
    font-weight: 600;
    letter-spacing: -0.025em;
    color: var(--text-primary);
    font-variant-numeric: tabular-nums;
    line-height: 1.15;
}

.kpi-unit {
    font-size: 0.9rem;
    font-weight: 500;
    color: var(--text-secondary);
}

.kpi-foot {
    font-size: 0.76rem;
    color: var(--text-secondary);
    margin-top: 0.3rem;
    font-variant-numeric: tabular-nums;
}

/* Surface panel */
.surface-panel {
    background-color: var(--bg-surface);
    border: 1px solid var(--border-hairline);
    border-radius: 10px;
    padding: 0.9rem 1rem;
}

.panel-heading {
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 0.82rem;
    font-weight: 600;
    color: var(--text-secondary);
    letter-spacing: 0.02em;
    text-transform: uppercase;
    padding-bottom: 0.55rem;
    margin-bottom: 0.35rem;
    border-bottom: 1px solid var(--border-hairline);
}

/* Corridor 1px-divided list */
.corridor-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
    padding: 0.58rem 0.25rem;
    border-bottom: 1px solid #1E2026;
    transition: background-color 140ms var(--ease-apple);
}

.corridor-row:last-child {
    border-bottom: none;
}

.corridor-row:hover {
    background-color: rgba(255, 255, 255, 0.025);
}

.corridor-name {
    font-size: 0.86rem;
    font-weight: 500;
    color: var(--text-primary);
    line-height: 1.25;
}

.corridor-sub {
    font-size: 0.76rem;
    color: var(--text-secondary);
    font-variant-numeric: tabular-nums;
    margin-top: 0.12rem;
}

.status-cell {
    display: inline-flex;
    align-items: center;
    gap: 0.42rem;
    font-size: 0.78rem;
    font-weight: 600;
    white-space: nowrap;
}

.status-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    display: inline-block;
    flex-shrink: 0;
}

/* Alert feed items */
.alert-item {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 0.75rem;
    padding: 0.65rem 0.8rem;
    border-radius: 8px;
    background-color: var(--bg-surface);
    border: 1px solid var(--border-hairline);
    border-left: 3px solid #EF4444;
    margin-bottom: 0.45rem;
}

.alert-item.gridlock {
    border-left-color: #991B1B;
    background-color: rgba(153, 27, 27, 0.10);
}

.alert-title {
    font-size: 0.84rem;
    font-weight: 600;
    color: var(--text-primary);
}

.alert-meta {
    font-size: 0.75rem;
    color: var(--text-secondary);
    margin-top: 0.18rem;
    font-variant-numeric: tabular-nums;
}

.severity-tag {
    font-size: 0.70rem;
    font-weight: 600;
    padding: 0.18rem 0.5rem;
    border-radius: 5px;
    letter-spacing: 0.03em;
    white-space: nowrap;
}

/* Weather sidebar cards */
.weather-card {
    background-color: var(--bg-surface);
    border: 1px solid var(--border-hairline);
    border-radius: 10px;
    padding: 0.75rem 0.85rem;
    margin-bottom: 0.55rem;
}

.weather-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 0.28rem;
}

.weather-city-wrap {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    font-size: 0.88rem;
    font-weight: 600;
    color: var(--text-primary);
}

.weather-temp {
    font-size: 1.25rem;
    font-weight: 600;
    color: var(--text-primary);
    font-variant-numeric: tabular-nums;
}

.weather-metrics {
    font-size: 0.76rem;
    color: var(--text-secondary);
    line-height: 1.45;
    font-variant-numeric: tabular-nums;
}

/* Clean segmented tab bar */
.stTabs [data-baseweb="tab-list"] {
    gap: 0.25rem;
    background-color: var(--bg-surface);
    padding: 0.28rem;
    border-radius: 9px;
    border: 1px solid var(--border-hairline);
}

.stTabs [data-baseweb="tab"] {
    height: 34px;
    padding: 0 0.95rem;
    border-radius: 7px;
    font-size: 0.84rem;
    font-weight: 500;
    color: var(--text-secondary);
    border: none !important;
    background: transparent;
    transition: color 140ms var(--ease-apple), background-color 140ms var(--ease-apple);
}

.stTabs [data-baseweb="tab"]:hover {
    color: var(--text-primary);
}

.stTabs [aria-selected="true"] {
    background-color: var(--bg-elevated) !important;
    color: var(--text-primary) !important;
    font-weight: 600 !important;
}

@media (prefers-reduced-motion: reduce) {
    .kpi-card, .corridor-row, .stTabs [data-baseweb="tab"] {
        transition: none !important;
    }
}
</style>
"""


def inject_command_styles() -> None:
    """Inject the Apple Pro / Swiss neutral graphite stylesheet."""
    st.markdown(COMMAND_CSS, unsafe_allow_html=True)
