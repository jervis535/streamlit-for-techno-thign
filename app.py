"""FX Forecaster - entry point / router.  Run with:  streamlit run app.py

Customer pages:  forecast_page.py, subscription_page.py, profile_page.py.
Admin pages:     admin_page.py, profile_page.py  (role is detected at login, see auth.py).
Everything is behind login (see auth.py).
"""
from __future__ import annotations

import streamlit as st

from auth import logout_button, require_login
from subscriptions import load as load_subscription

st.set_page_config(page_title="FX Forecaster", page_icon="💱", layout="wide")

# Everything below this line is only reachable by registered, logged-in users.
user = require_login()

if user.get("is_admin"):
    # Role detected automatically at login. Admins get the dashboard (+ their own profile), not the
    # customer pages; use a normal account to try the product itself.
    pages = [
        st.Page("admin_page.py", title="Admin dashboard", icon="🛠️", default=True),
        st.Page("profile_page.py", title="Profile", icon="👤"),
    ]
    badge = "Role: **Admin**"
else:
    sub = load_subscription()
    pages = [
        st.Page("forecast_page.py", title="Forecast", icon="📈", default=True),
        st.Page("subscription_page.py", title="Subscription", icon="💳"),
        st.Page("profile_page.py", title="Profile", icon="👤"),
    ]
    badge = f"Plan: **{sub.plan.name}**"
current = st.navigation(pages)

with st.sidebar:
    logout_button(user)
    st.caption(badge)
    st.divider()

current.run()