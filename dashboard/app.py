"""Full-Bleed Spatial Command Center entry point for Real-Time Traffic & Transit Intelligence."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

DASHBOARD_DIR = Path(__file__).resolve().parent
if str(DASHBOARD_DIR) not in sys.path:
    sys.path.insert(0, str(DASHBOARD_DIR))

from components.spatial_app import build_spatial_payload, render_spatial_component  # noqa: E402
from config import load_settings  # noqa: E402
from data_layer import MockDataEngine, fetch_dashboard_data  # noqa: E402
from live_api import ensure_live_api  # noqa: E402

st.set_page_config(
    page_title="Egypt Traffic & Transit | Live Spatial Command",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Pin the spatial web app iframe to 100vw x 100vh with zero Streamlit chrome
st.markdown(
    """
    <style>
      #MainMenu, footer, [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stSidebar"] {
        display: none !important;
      }
      html, body, .stApp {
        background: #04070D !important;
      }
      .block-container {
        padding: 0 !important;
        margin: 0 !important;
        max-width: 100vw !important;
      }
      iframe[title="streamlit_components_v1.html_v1"],
      div[data-testid="stCustomComponentV1"] iframe,
      .element-container iframe {
        position: fixed !important;
        inset: 0 !important;
        width: 100vw !important;
        height: 100vh !important;
        border: none !important;
        z-index: 1000 !important;
      }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def _start_api(_settings) -> str:
    return ensure_live_api(_settings)


def main() -> None:
    settings = load_settings()
    api_url = _start_api(settings)
    if "mock_engine" not in st.session_state:
        st.session_state["mock_engine"] = MockDataEngine()

    mode_param = st.query_params.get("mode", "")
    if mode_param:
        use_mock = mode_param.lower() != "sql"
    else:
        use_mock = settings.use_mock_default

    bundle = fetch_dashboard_data(
        mock_engine=st.session_state["mock_engine"],
        settings=settings,
        use_mock=use_mock,
        simulate_jam=False,
    )
    payload = build_spatial_payload(bundle, default_style="Daylight 3D")
    payload["has_sql_credentials"] = settings.has_sql_credentials
    payload["api_url"] = api_url
    render_spatial_component(payload)


if __name__ == "__main__":
    main()
