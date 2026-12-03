"""Shared branding bits."""
from __future__ import annotations

from pathlib import Path

import streamlit as st

LOGO = str(Path(__file__).parent / "assets" / "logo.png")


def brand_header(level: str = "title") -> None:
    """The logo image next to the app name (replaces the old 💱 emoji)."""
    icon, text = st.columns([1, 14], vertical_alignment="center", gap="small")
    icon.image(LOGO, width=44)
    if level == "title":
        text.title("FX Forecaster")
    else:
        text.markdown("## FX Forecaster")