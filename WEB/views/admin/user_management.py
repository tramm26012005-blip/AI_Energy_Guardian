from src.admin_appearance import apply_admin_appearance
from html import escape
import sqlite3
from pathlib import Path
import math

import streamlit as st
import src.database as db

admin = st.session_state.get("user") or {}
if admin.get("role") != "admin":
    st.error("Bạn cần đăng nhập bằng tài khoản quản trị để mở trang này.")
    st.stop()
admin_username = admin["username"]
try:
    users = db.get_all_users()
except sqlite3.Error as error:
    st.error(f"Không thể tải danh sách tài khoản: {error}")
    st.stop()

if st.session_state.pop("users_clear_add", False):
    for name in ("username", "password", "name", "email", "phone"):
        st.session_state[f"users_add_{name}"] = ""
clear_reset = st.session_state.pop("users_clear_reset", None)
if clear_reset:
    st.session_state[f"users_reset_{clear_reset}"] = ""
    st.session_state[f"users_reset_confirm_{clear_reset}"] = ""

st.html("""
<style>
[data-testid="stMainBlockContainer"]:has(.st-key-users_page) {
    max-width: none !important; margin-top: 0 !important; padding: 1rem 1rem 2rem !important;
}
.st-key-users_page { gap: 18px !important; }
.users-header { display: flex; align-items: center; gap: 16px; padding: 18px 20px; border-radius: 18px;
    background: radial-gradient(at right top, #bdeecb, transparent 45%), linear-gradient(110deg, #fff, #f0fbf4); }
.users-header h1 { color: #102336; font-size: clamp(1.6rem, 2.3vw, 2.15rem); margin: 0 0 8px; line-height: 1.2; }
.users-header p { color: #263b42; font-size: .95rem; margin: 0; }
.users-symbol { font: 28px "Material Symbols Rounded"; font-feature-settings: "liga"; color: #058635; vertical-align: middle; }
.users-header .users-symbol { font-size: 48px; }
.st-key-users_page [role="tablist"] {
    gap: 10px;
    border-bottom: none;
    padding-bottom: 8px;
}
.st-key-users_page [role="tablist"]::after,
.st-key-users_page .react-aria-SelectionIndicator {
    display: none !important;
}
.st-key-users_page [role="tab"] { border: 1px solid #e0eae6; padding: 12px 22px; border-radius: 10px;
    background: #fff; min-height: 48px; box-shadow: 0 2px 7px #163b2510; }
.st-key-users_page [role="tab"] p { font-size: 1rem; font-weight: 750; }
.st-key-users_page [role="tab"][aria-selected="true"] { background: #078829; color: #fff; border-color: #078829; }
.st-key-users_list, .st-key-users_actions, .st-key-users_add {
    background: #fff; border: 1px solid #e0eae6 !important; border-radius: 18px !important;
    box-shadow: 0 4px 16px #163b2510;
}
.st-key-users_filters { padding: 10px 12px; border-radius: 12px;
    background: linear-gradient(100deg, #f2f8ff, #eff8f3); margin-bottom: 8px; }
.users-table-scroll { overflow-x: auto; border: 1px solid #dfebe4; border-radius: 10px; }
.users-table { width: 100%; border-collapse: collapse; font-size: .88rem; color: #102336; }
.users-table th { background: linear-gradient(#eefbec, #d6f1db); padding: 12px; white-space: nowrap;
    text-align: left; border-bottom: 1px solid #d1e4d7; font-weight: 750; }
.users-table td { padding: 12px; border-bottom: 1px solid #e8eef0; white-space: nowrap; }
.users-table tbody tr:nth-child(even) { background: #f7fafc; }
.users-table tbody tr:last-child td { border-bottom: none; }
.users-badge { display: inline-block; padding: 4px 12px; border-radius: 999px; font-size: .83rem; font-weight: 750; }
.users-badge.admin { background: #eee1ff; color: #6524a1; }
.users-badge.user { background: #dff2ff; color: #12629b; }
.users-badge.active { background: #dcf8df; color: #15732e; }
.users-badge.locked { background: #ffe1e1; color: #b4232b; }
.users-action-title { display: flex; align-items: center; gap: 10px; padding: 12px;
    border-radius: 12px; margin-bottom: 14px; background: linear-gradient(100deg, #f0faf4, #def3e9); }
.users-action-title h2 { font-size: 1.3rem; margin: 0; padding: 0; color: #102336; }
.users-account-summary { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; padding: 12px 0; color: #102336; }
.st-key-users_lock button { border: 1px solid #e85059; color: #b4232b; background: #fff4f4; border-radius: 10px; min-height: 45px; }
.st-key-users_page [data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"] {
    background: #078829; border-color: #078829; color: white; min-height: 44px; border-radius: 10px;
}
</style>
""")

apply_admin_appearance()
st.html("<style>" + (Path(__file__).resolve().parents[2] / "assets/users_reference.css").read_text(encoding="utf-8") + "</style>")

with st.container(key="users_page"):
    header, account = st.columns([5, 1], vertical_alignment="center")
    with account:
        with st.popover("Quản trị viên", icon=":material/account_circle:", width="stretch"):
            st.write(admin.get("full_name") or admin_username)
            st.page_link("views/admin/system_settings.py", label="Cấu hình hệ thống", icon=":material/settings:")
    header.html('<div class="users-header"><span class="users-symbol" aria-hidden="true">groups</span><div><h1>Quản lý tài khoản người dùng</h1><p>Xem danh sách, thêm tài khoản, cập nhật vai trò, khóa/mở khóa người dùng.</p></div></div>')
    flash = st.session_state.pop("users_flash", None)
    if flash:
        st.success(flash)
    tab_list, tab_add = st.tabs([":material/list: Danh sách tài khoản", ":material/add: Thêm tài khoản mới"])
    with tab_list:
        def clear_filters():
            st.session_state.update(users_search="", users_role_filter="Tất cả", users_status_filter="Tất cả", users_page_number=1)
        with st.container(border=True, key="users_filter_card"):
            filter_title, clear = st.columns([5,1],vertical_alignment="center")
            filter_title.html('<div class="users-action-title"><span class="users-symbol">filter_alt</span><h2>Bộ lọc tìm kiếm</h2></div>')
            clear.button("Xóa lọc",icon=":material/refresh:",on_click=clear_filters,key="users_clear_filter",width="stretch")
            search_column, role_column, status_column = st.columns([1.15,.9,1.1],vertical_alignment="bottom")
            search=search_column.text_input("Tìm kiếm tài khoản",placeholder="Tìm theo tên, username hoặc email...",icon=":material/search:",key="users_search",label_visibility="collapsed").strip().casefold()
            role=role_column.selectbox("Lọc theo vai trò",["Tất cả","admin","user"],key="users_role_filter",format_func=lambda v: {"admin":"Admin","user":"User"}.get(v,v))
            status=status_column.selectbox("Lọc theo trạng thái",["Tất cả","active","locked"],key="users_status_filter",format_func=lambda v: {"active":"Đang hoạt động","locked":"Đã khóa"}.get(v,v))
        filtered=[u for u in users if (role=="Tất cả" or u["role"]==role) and (status=="Tất cả" or u["status"]==status) and (not search or any(search in str(u.get(field) or "").casefold() for field in ("username","full_name","email")))]
        with st.container(border=True,key="users_list"):
            count=len(filtered)
            size=st.session_state.get("users_page_size",10)
            signature=(search,role,status,size)
            if st.session_state.get("users_filter_signature")!=signature:
                st.session_state["users_page_number"]=1
                st.session_state["users_filter_signature"]=signature
            pages=max(1,math.ceil(count/size))
            page=min(st.session_state.get("users_page_number",1),pages)
            offset=(page-1)*size
            visible=filtered[offset:offset+size]
            if not filtered:
                st.info("Không có tài khoản phù hợp với bộ lọc.")
            else:
                rows = []
                for index, user in enumerate(visible, offset+1):
                    role_badge = f'<span class="users-badge {user["role"]}">{user["role"].title()}</span>'
                    status_label = "Đang hoạt động" if user["status"] == "active" else "Đã khóa"
                    status_badge = f'<span class="users-badge {user["status"]}">● {status_label}</span>'
                    values = [index, user["username"], user["full_name"], user["email"], user.get("phone") or "—"]
                    cells = "".join(f"<td>{escape(str(value))}</td>" for value in values)
                    rows.append(f'<tr>{cells}<td>{role_badge}</td><td>{status_badge}</td><td>{user.get("prediction_count",0):,}</td><td>{escape(str(user["created_at"]))}</td></tr>')
                headings = ["#", "Username", "Họ và tên", "Email", "Điện thoại", "Vai trò", "Trạng thái", "Lượt dự đoán", "Ngày tạo"]
                headers = "".join(f'<th scope="col">{label}</th>' for label in headings)
                st.html(f'<div class="users-table-scroll"><table class="users-table"><thead><tr>{headers}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')
            total, per_page, prev, number, nxt=st.columns([5,2,.55,.55,.55],vertical_alignment="center")
            total.caption(f"Hiển thị {offset+1 if count else 0} – {min(offset+size,count)} trên {count} bản ghi")
            per_page.selectbox("Số bản ghi mỗi trang",[10,20,50],format_func=lambda n:f"{n} bản ghi/trang",key="users_page_size",label_visibility="collapsed")
            def change_page(step):
                st.session_state["users_page_number"]=page+step
            prev.button("",icon=":material/chevron_left:",disabled=page<=1,on_click=change_page,args=(-1,),key="users_prev")
            number.button(str(page),disabled=True,key="users_page_current")
            nxt.button("",icon=":material/chevron_right:",disabled=page>=pages,on_click=change_page,args=(1,),key="users_next")


        with st.container(border=True, key="users_actions"):
            st.html('<div class="users-action-title"><span class="users-symbol" aria-hidden="true">settings</span><h2>Thao tác nhanh trên tài khoản</h2></div>')
            targets = {u["username"]: u for u in users if u["username"] != admin_username}
            if not targets:
                st.info("Chưa có tài khoản nào khác để quản lý.")
            else:
                if st.session_state.get("users_target") not in targets:
                    st.session_state["users_target"] = next(iter(targets))
                selection, summary_status, summary_role=st.columns([2,1,1],vertical_alignment="bottom")
                def close_account_forms():
                    for name in ("users_open_password", "users_open_role", "users_open_delete"):
                        st.session_state[name] = False
                selected = selection.selectbox("Chọn tài khoản cần quản lý", list(targets), key="users_target", index=None, on_change=close_account_forms)
                target = targets[selected]
                summary_status.html(f'<div class="users-summary"><b>Trạng thái:</b><span class="users-badge {target["status"]}">● {"Đang hoạt động" if target["status"]=="active" else "Đã khóa"}</span></div>')
                summary_role.html(f'<div class="users-summary"><b>Vai trò:</b><span class="users-badge {target["role"]}">{target["role"].title()}</span></div>')
                reset_col,role_col,lock_col,delete_col=st.columns(4,gap="small")
                with reset_col.container(key="users_reset_action"):
                    if st.button("Đặt lại mật khẩu",icon=":material/key:",width="stretch"):
                        st.session_state["users_open_password"]=True
                with role_col.container(key="users_role_action"):
                    if st.button("Cập nhật vai trò",icon=":material/manage_accounts:",width="stretch",disabled=selected=="admin"):
                        st.session_state["users_open_role"]=True
                with delete_col.container(key="users_delete_action"):
                    if st.button("Xóa tài khoản",icon=":material/delete:",width="stretch",disabled=selected=="admin"):
                        st.session_state["users_open_delete"]=True
                actions, password_column = lock_col, st.container()
                if st.session_state.get("users_open_role"):
                    with st.form(f"users_role_form_{selected}"):
                        new_role=st.selectbox("Vai trò mới",["user","admin"],index=0 if target["role"]=="user" else 1)
                        if st.form_submit_button("Lưu vai trò"):
                            try:
                                from src.admin_services import require_admin
                                require_admin(admin_username)
                                with db.get_connection() as connection:
                                    connection.execute("UPDATE users SET role=? WHERE username=?",(new_role,selected))
                                db.log_action(admin_username,"UPDATE_ROLE",f"Cập nhật {selected} thành {new_role}")
                                st.session_state["users_open_role"]=False
                                st.session_state["users_flash"]=f"Đã cập nhật vai trò của {selected}."
                                st.rerun()
                            except (sqlite3.Error,PermissionError) as error:
                                st.error(str(error))
                if st.session_state.get("users_open_delete"):
                    with st.form(f"users_delete_form_{selected}"):
                        st.warning(f"Xóa tài khoản {selected}. Thao tác này không thể hoàn tác.")
                        confirm=st.text_input("Nhập tên tài khoản để xác nhận")
                        if st.form_submit_button("Xác nhận xóa tài khoản"):
                            if confirm!=selected:
                                st.error("Tên xác nhận chưa khớp.")
                            else:
                                try:
                                    from src.admin_services import require_admin
                                    require_admin(admin_username)
                                    ok, message = db.delete_user(selected,admin_username)
                                    if not ok:
                                        st.error(message)
                                        st.stop()
                                    st.session_state["users_open_delete"]=False
                                    st.session_state["users_flash"]=f"Đã xóa tài khoản {selected}."
                                    st.rerun()
                                except (sqlite3.Error,PermissionError) as error:
                                    st.error(str(error))
                with actions:
                    if target.get("failed_attempts", 0):
                        st.warning(f"Đã đăng nhập sai {target['failed_attempts']} lần.")
                    new_status = "locked" if target["status"] == "active" else "active"
                    label = "Khóa tài khoản" if new_status == "locked" else "Mở khóa tài khoản"
                    with st.container(key="users_lock"):
                        if st.button(label, icon=":material/lock:" if new_status == "locked" else ":material/lock_open:", key="users_toggle_status", width="stretch"):
                            try:
                                db.update_user_status(selected, new_status, admin_username)
                                st.session_state["users_flash"] = f"Đã cập nhật trạng thái tài khoản {selected}."
                                st.rerun()
                            except sqlite3.Error as error:
                                st.error(f"Không thể cập nhật tài khoản: {error}")
                with password_column:
                    with st.expander(f"Đặt lại mật khẩu cho {selected}", icon=":material/key:", expanded=st.session_state.get("users_open_password",False)):
                        with st.form(f"users_password_form_{selected}"):
                            password = st.text_input("Mật khẩu mới", type="password", key=f"users_reset_{selected}")
                            confirmation = st.text_input("Nhập lại mật khẩu", type="password", key=f"users_reset_confirm_{selected}")
                            if st.form_submit_button("Xác nhận đặt lại mật khẩu", width="stretch"):
                                if password != confirmation:
                                    st.error("Hai mật khẩu chưa khớp.")
                                else:
                                    try:
                                        ok, message = db.reset_user_password(selected, password, admin_username)
                                        if ok:
                                            st.session_state["users_flash"] = message
                                            st.session_state["users_clear_reset"] = selected
                                            st.rerun()
                                        else:
                                            st.error(message)
                                    except sqlite3.Error as error:
                                        st.error(f"Không thể đặt lại mật khẩu: {error}")
    with tab_add:
        with st.container(border=True, key="users_add"):
            st.subheader(":material/person_add: Tạo tài khoản mới")
            with st.form("admin_add_user_form"):
                left, right = st.columns(2)
                with left:
                    username = st.text_input("Tên đăng nhập *", key="users_add_username")
                    password = st.text_input("Mật khẩu ban đầu *", type="password", key="users_add_password")
                    full_name = st.text_input("Họ và tên *", key="users_add_name")
                with right:
                    email = st.text_input("Email *", key="users_add_email")
                    phone = st.text_input("Số điện thoại", key="users_add_phone")
                    role = st.selectbox("Vai trò", ["user", "admin"], key="users_add_role")
                    status = st.selectbox("Trạng thái", ["active", "locked"], key="users_add_status")
                if st.form_submit_button("Tạo tài khoản", type="primary", width="stretch"):
                    valid, message = db.validate_password_strength(password)
                    if not all(value.strip() for value in (username, password, full_name, email)):
                        st.error("Vui lòng điền đủ các trường bắt buộc.")
                    elif not valid:
                        st.error(message)
                    elif "@" not in email or "." not in email.split("@")[-1]:
                        st.error("Email chưa hợp lệ.")
                    else:
                        try:
                            ok, message = db.add_user_by_admin(username.strip(), password, full_name.strip(), email.strip(), phone.strip(), role, status, admin_username)
                            if ok:
                                st.session_state["users_flash"] = message
                                st.session_state["users_clear_add"] = True
                                st.rerun()
                            else:
                                st.error(message)
                        except sqlite3.Error as error:
                            st.error(f"Không thể tạo tài khoản: {error}")
