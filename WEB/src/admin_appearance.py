"""Shared sizing for the admin pages, based on the overview dashboard."""
from pathlib import Path

import streamlit as st


def apply_admin_appearance():
    stylesheet = Path(__file__).resolve().parents[1] / "assets" / "admin_layout.css"
    st.html("<style>" + stylesheet.read_text(encoding="utf-8") + "</style>")
