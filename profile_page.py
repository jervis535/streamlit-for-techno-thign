"""Profile page: change email, change password, delete account.

Each action asks for the current password again (see auth.reauthenticate).
"""
from __future__ import annotations

import streamlit as st

from auth import EMAIL_RE, MIN_PASSWORD_LEN, account_info, change_email, change_password, delete_account
from subscriptions import fmt_date, load

user = st.session_state["auth_user"]
is_admin = bool(user.get("is_admin"))
sub = None if is_admin else load()

st.title("👤 Profile")
if msg := st.session_state.pop("profile_flash", None):
    st.success(msg)

# ----------------------------------------------------------------------------
# Account summary
# ----------------------------------------------------------------------------
info = account_info()
with st.container(border=True):
    st.markdown(f"**Email:** {user['email']}")
    if is_admin:
        st.markdown("**Role:** Administrator")
    else:
        plan_txt = sub.plan.name
        if sub.plan.id != "free":
            plan_txt += f" until {fmt_date(sub.period_end)}" if sub.cancelling else f", renews {fmt_date(sub.period_end)}"
        st.markdown(f"**Plan:** {plan_txt}")
    if info.get("created_at"):
        st.caption(f"Member since {info['created_at']}")
    if info.get("new_email"):
        st.warning(f"An email change to **{info['new_email']}** is waiting for confirmation. "
                   "Click the link we emailed you to finish it.")
if not is_admin:
    st.page_link("subscription_page.py", label="Manage subscription", icon="💳")

t_email, t_pw, t_del = st.tabs(["Change email", "Change password", "Delete account"])

# ----------------------------------------------------------------------------
# Change email
# ----------------------------------------------------------------------------
with t_email:
    with st.form("email_form", clear_on_submit=True):
        new_email = st.text_input("New email address", key="pf_new_email", autocomplete="email")
        pw = st.text_input("Current password", type="password", key="pf_email_pw",
                           autocomplete="current-password")
        go = st.form_submit_button("Change email", type="primary")
    if go:
        new_email = new_email.strip().lower()
        if not EMAIL_RE.match(new_email):
            st.error("Enter a valid email address.")
        elif new_email == user["email"].lower():
            st.error("That is already your email address.")
        else:
            with st.spinner("Updating..."):
                err, pending = change_email(new_email, pw)
            if err:
                st.error(err)
            else:
                st.session_state["profile_flash"] = (
                    f"We sent a confirmation link to {new_email}. Your email changes once you click it "
                    f"(you may also be asked to confirm from your current address). Until then, keep logging "
                    f"in with {user['email']}."
                    if pending else f"Your email is now {new_email}."
                )
                st.rerun()

# ----------------------------------------------------------------------------
# Change password
# ----------------------------------------------------------------------------
with t_pw:
    with st.form("password_form", clear_on_submit=True):
        cur = st.text_input("Current password", type="password", key="pf_pw_cur",
                            autocomplete="current-password")
        new = st.text_input("New password", type="password", key="pf_pw_new", autocomplete="new-password",
                            help=f"At least {MIN_PASSWORD_LEN} characters.")
        conf = st.text_input("Confirm new password", type="password", key="pf_pw_conf",
                             autocomplete="new-password")
        go = st.form_submit_button("Change password", type="primary")
    if go:
        if len(new) < MIN_PASSWORD_LEN:
            st.error(f"New password must be at least {MIN_PASSWORD_LEN} characters.")
        elif new != conf:
            st.error("New passwords do not match.")
        elif new == cur:
            st.error("Your new password must be different from your current password.")
        else:
            with st.spinner("Updating..."):
                err = change_password(cur, new)
            if err:
                st.error(err)
            else:
                st.session_state["profile_flash"] = "Your password has been changed."
                st.rerun()

# ----------------------------------------------------------------------------
# Delete account
# ----------------------------------------------------------------------------
with t_del:
    st.warning("**This permanently deletes your account and cannot be undone.**")
    st.markdown(
        "- Your login and account data are removed.\n"
        + ("- Your administrator access is removed.\n" if is_admin else "")
        + (f"- Your **{sub.plan.name}** subscription ends immediately.\n" if sub and sub.plan.id != "free" else "")
        + "- You will need to register again to use the app."
    )
    with st.form("delete_form", clear_on_submit=True):
        pw = st.text_input("Current password", type="password", key="pf_del_pw",
                           autocomplete="current-password")
        phrase = st.text_input("Type DELETE to confirm", key="pf_del_phrase")
        go = st.form_submit_button("Permanently delete my account", type="primary")
    if go:
        if phrase.strip() != "DELETE":
            st.error("Type DELETE (in capitals) to confirm.")
        else:
            with st.spinner("Deleting..."):
                err = delete_account(pw)
            if err:
                st.error(err)
            else:
                st.rerun()  # back to the login page, which shows the "account deleted" notice