"""Placeholder ads. Replace the body of `_box` with a real ad tag / image when you have an ad provider."""
from __future__ import annotations

import streamlit as st

# Plans that see ads. Plus and Pro are ad-free.
ADS_FOR_PLANS = {"free"}

_CSS = """
<style>
.ad-box{display:flex;align-items:center;justify-content:center;border:1px dashed #8a97a0;border-radius:8px;
  background:rgba(128,140,150,.12);color:#6b7780;font-weight:600;letter-spacing:.08em;text-transform:uppercase}
.ad-banner{height:90px;margin:0 0 1rem}
.ad-rect{height:250px;margin:.5rem 0}
</style>
"""


def _box(kind: str) -> None:
    st.markdown(_CSS + f'<div class="ad-box ad-{kind}" role="complementary" aria-label="Advertisement">Ad</div>',
                unsafe_allow_html=True)


def show_ads_for(plan_id: str) -> bool:
    return plan_id in ADS_FOR_PLANS


def banner() -> None:
    """Wide strip at the top of a page."""
    _box("banner")


def sidebar_box() -> None:
    """Rectangle in the sidebar."""
    _box("rect")