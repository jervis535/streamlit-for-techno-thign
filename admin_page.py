"""Admin dashboard: registered users and subscriptions sold. Administrators only.

The numbers come from the database function admin_overview(), which re-checks on the server that
the caller is an admin. The check below only keeps this page tidy for everybody else.
"""
from __future__ import annotations

import time

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from auth import get_client
from subscriptions import PLANS

PLAN_COLORS = {"plus": "#1565c0", "pro": "#ef6c00"}
CACHE_SECONDS = 60

user = st.session_state["auth_user"]
if not user.get("is_admin"):
    st.error("This page is for administrators only.")
    st.stop()

st.title("🛠️ Admin dashboard")


def fetch(days: int) -> dict:
    c = st.session_state.get("admin_cache")
    if c and c["days"] == days and time.monotonic() - c["t"] < CACHE_SECONDS:
        return c["data"]
    data = get_client().rpc("admin_overview", {"p_days": days}).execute().data
    st.session_state["admin_cache"] = {"days": days, "t": time.monotonic(), "data": data}
    return data


f1, f2, _ = st.columns([1, 1, 4])
days = f1.selectbox("Period", [7, 30, 90, 365], index=1, format_func=lambda d: f"Last {d} days",
                    label_visibility="collapsed")
if f2.button("↻ Refresh"):
    st.session_state.pop("admin_cache", None)

try:
    with st.spinner("Loading..."):
        d = fetch(days)
except Exception as e:
    low = str(e).lower()
    if "forbidden" in low:  # admin rights were removed while this session was open
        user["is_admin"] = False
        st.session_state.pop("admin_cache", None)
        st.rerun()
    if "could not find the function" in low or "schema cache" in low:
        st.error("Admin statistics are not set up in the database yet. "
                 "Run supabase/schema.sql in the Supabase SQL editor, then refresh.")
    else:
        st.error(f"Could not load the statistics: {str(e)[:200]}")
    st.stop()

active = d.get("subs_active", {})
sold_total, sold_period = d.get("sales_total", {}), d.get("sales_period", {})
n_users = int(d.get("users_total", 0))
n_active = sum(active.values())
mrr = sum(n * PLANS[p].price for p, n in active.items() if p in PLANS)

# ----------------------------------------------------------------------------
st.subheader("Users")
u = st.columns(4)
u[0].metric("Registered users", f"{n_users:,}", help="Admin accounts are not counted.")
u[1].metric("New, last 7 days", f"{d.get('users_new_7d', 0):,}")
u[2].metric("New, last 30 days", f"{d.get('users_new_30d', 0):,}")
u[3].metric("Email confirmed", f"{d.get('users_confirmed', 0):,}")

st.subheader("Subscriptions")
s = st.columns(5)
s[0].metric("Active paid subscriptions", f"{n_active:,}")
s[1].metric("Plus", f"{active.get('plus', 0):,}")
s[2].metric("Pro", f"{active.get('pro', 0):,}")
s[3].metric("Won't renew", f"{d.get('subs_cancelling', 0):,}", help="Cancelled, but still active until the paid period ends.")
s[4].metric("Paid share of users", f"{(n_active / n_users if n_users else 0):.1%}")
m = st.columns(5)
m[0].metric("Est. monthly revenue", f"${mrr:,.2f}",
            help="Active subscriptions x list price. Payments are not enabled yet, so no money has been collected.")
m[1].metric("Lapsed (period ended)", f"{d.get('subs_expired', 0):,}")

st.subheader(f"Sales, last {d.get('days', days)} days")
t = st.columns(5)
t[0].metric("Subscriptions sold", f"{sum(sold_period.values()):,}",
            help="New subscriptions, plan switches and renewals.")
t[1].metric("Plus", f"{sold_period.get('plus', 0):,}")
t[2].metric("Pro", f"{sold_period.get('pro', 0):,}")
t[3].metric("Cancellations", f"{d.get('cancellations_period', 0):,}")
t[4].metric("Sold, all time", f"{sum(sold_total.values()):,}",
            help=f"Plus {sold_total.get('plus', 0):,} · Pro {sold_total.get('pro', 0):,}")

# ----------------------------------------------------------------------------
# Charts (every day in the period is shown, including days with zero)
# ----------------------------------------------------------------------------
n_days = int(d.get("days", days))
idx = pd.date_range(end=pd.Timestamp.now(tz="UTC").tz_localize(None).normalize(), periods=n_days, freq="D")

su = pd.Series({pd.Timestamp(r["day"]): r["n"] for r in d.get("signups_by_day", [])}, dtype=float)
su = su.reindex(idx, fill_value=0)
fig1 = go.Figure(go.Bar(x=su.index, y=su.values, marker_color="#1565c0", name="New users"))
fig1.update_layout(title="New registrations per day", height=300, margin=dict(l=10, r=10, t=40, b=10),
                   yaxis=dict(rangemode="tozero", dtick=1 if su.max() <= 6 else None), bargap=0.2)
st.plotly_chart(fig1, width="stretch")

sb = pd.DataFrame(d.get("sales_by_day", []), columns=["day", "plan", "n"])
fig2 = go.Figure()
for plan_id in ("plus", "pro"):
    part = sb[sb["plan"] == plan_id]
    ser = pd.Series(part["n"].values, index=pd.to_datetime(part["day"]), dtype=float)
    ser = ser.reindex(idx, fill_value=0)
    fig2.add_trace(go.Bar(x=ser.index, y=ser.values, name=PLANS[plan_id].name, marker_color=PLAN_COLORS[plan_id]))
fig2.update_layout(barmode="stack", title="Subscriptions sold per day", height=300,
                   margin=dict(l=10, r=10, t=40, b=10), yaxis=dict(rangemode="tozero"), bargap=0.2,
                   legend=dict(orientation="h", y=-0.2))
st.plotly_chart(fig2, width="stretch")

# ----------------------------------------------------------------------------
with st.expander("Administrator accounts"):
    st.caption("Admins can only be added or removed in the Supabase SQL editor (see README).")
    for email in d.get("admins", []):
        st.markdown(f"- {email}")

st.caption(
    "Days are in UTC. Admin accounts are excluded from user counts. Payments are not enabled yet, so "
    "\"sold\" counts plan activations and revenue is an estimate. "
    f"Updated {str(d.get('generated_at', ''))[:19].replace('T', ' ')} UTC (cached for {CACHE_SECONDS}s)."
)