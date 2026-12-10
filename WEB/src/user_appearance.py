"""Presentation and existing-page shortcuts for the user workspace."""
import base64
from pathlib import Path

import streamlit as st
import src.database as db


def apply_user_appearance():
    stylesheet = Path(__file__).resolve().parents[1] / "assets" / "user_layout.css"
    st.html("<style>" + stylesheet.read_text(encoding="utf-8") + "</style>")


def apply_user_content_scale():
    """Apply the overview's spacing and type scale after page-specific styles."""
    stylesheet = Path(__file__).resolve().parents[1] / "assets" / "user_content_scale.css"
    st.html("<style>" + stylesheet.read_text(encoding="utf-8") + "</style>")


def render_user_topbar(menu, current_page, account):
    logo_path = Path(__file__).resolve().parents[1] / "assets" / "admin_brand_logo.png"
    logo = base64.b64encode(logo_path.read_bytes()).decode() if logo_path.exists() else ""
    with st.container(key="user_topbar"):
        brand, navigation, profile = st.columns([.8, 5.2, 1], gap="small", vertical_alignment="center")
        with brand:
            st.html(f'<div class="user-wordmark" aria-label="AI Energy Guardian"><span class="user-logo-crop" aria-hidden="true"><img src="data:image/png;base64,{logo}" alt=""></span><div>AI Energy<strong>Guardian</strong></div></div>')
        with navigation:
            with st.container(horizontal=True, gap="xsmall", wrap=False, key="user_navigation_row"):
                for page, label, icon in menu:
                    if page.url_path in ("upload_data", "history", "profile"):
                        continue
                    if page.url_path == current_page.url_path:
                        with st.container(key="user_topbar_active", width="content"):
                            st.page_link(page, label=label, icon=f":material/{icon}:", width="content")
                    else:
                        st.page_link(page, label=label, icon=f":material/{icon}:", width="content")
                with st.popover("Thêm", icon=":material/more_horiz:", key="user_more_navigation"):
                    for page, label, icon in menu:
                        if page.url_path in ("upload_data", "history", "profile"):
                            st.page_link(page, label=label, icon=f":material/{icon}:", width="stretch")
        with profile:
            name = account.get("full_name") or account.get("username", "")
            with st.popover(name, icon=":material/account_circle:", width="stretch", key="user_account_menu"):
                st.text(name)
                st.page_link("views/login.py", label="Mở nhanh theo tài khoản", icon=":material/login:")
                if st.button("Hồ sơ cá nhân", icon=":material/person:", key="user_top_profile", width="stretch"):
                    st.switch_page("views/user/profile.py")
                if st.button("Đăng xuất", icon=":material/logout:", key="user_top_logout", width="stretch"):
                    db.log_action(account.get("username", ""), "LOGOUT", "Người dùng đăng xuất khỏi hệ thống")
                    st.session_state["logged_in"] = False
                    st.session_state["user"] = None
                    st.rerun()
