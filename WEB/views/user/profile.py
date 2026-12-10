from pathlib import Path
import streamlit as st
import src.database as db

st.html("<style>" + (Path(__file__).resolve().parents[2] / "assets" / "profile.css").read_text(encoding="utf-8") + "</style>")
user = st.session_state.get("user", {})
username = user.get("username", "")

with st.container(key="profile_page"):
    st.html('''<header class="profile-heading">
        <div class="profile-heading-icon" aria-hidden="true"><svg viewBox="0 0 48 48" fill="white"><circle cx="24" cy="16" r="9"/><path d="M7 43v-5c0-10 8-15 17-15s17 5 17 15v5z"/></svg></div>
        <div><h1>Quản lý thông tin cá nhân</h1><p>Cập nhật thông tin hồ sơ và quản lý mật khẩu tài khoản của bạn.</p></div>
        <svg class="profile-heading-art" viewBox="0 0 280 150" aria-hidden="true"><rect x="15" y="12" width="210" height="120" rx="13" fill="#e7f8ed" stroke="#62c594" stroke-width="9"/><rect x="28" y="24" width="184" height="95" rx="7" fill="white"/><circle cx="72" cy="57" r="14" fill="#39b56a"/><path d="M48 96v-8c0-22 48-22 48 0v8z" fill="#39b56a"/><path d="M120 49h63M120 69h63M120 89h63" stroke="#b1e4c6" stroke-width="9" stroke-linecap="round"/><path d="M5 136h232" stroke="#39a975" stroke-width="12" stroke-linecap="round"/><path d="M225 36l42 15v36c0 26-42 48-42 48s-42-22-42-48V51z" fill="#219f44" stroke="#c0edcb" stroke-width="6"/><rect x="211" y="75" width="28" height="25" rx="4" fill="white"/><path d="M216 75V64a9 9 0 0118 0v11" fill="none" stroke="white" stroke-width="5"/></svg>
    </header>''')
    tab_info, tab_pwd = st.tabs(["👤 Thông tin hồ sơ", "🔒 Đổi mật khẩu"])

    with tab_info:
        with st.container(border=True, key="profile_identity"):
            st.subheader(":material/badge: Hồ sơ người dùng", anchor=False)
            col1, col2 = st.columns(2, gap="large")
            with col1:
                st.text_input("Tên tài khoản:", value=username, disabled=True)
                st.text_input("Vai trò:", value=f"Người dùng ({user.get('role', 'user').upper()})", disabled=True)
            with col2:
                st.text_input("Ngày tham gia:", value=user.get('created_at', ''), disabled=True)
                with st.container(key="profile_status"):
                    st.text_input("Trạng thái:", value=user.get('status', 'active').upper(), disabled=True)

        with st.container(key="profile_contact"):
            with st.form("update_profile_form"):
                st.subheader(":material/edit_square: Chỉnh sửa thông tin liên hệ", anchor=False)
                new_name = st.text_input("Họ và tên:", value=user.get("full_name", ""))
                new_email = st.text_input("Địa chỉ Email:", value=user.get("email", ""))
                new_phone = st.text_input("Số điện thoại:", value=user.get("phone", ""))
                btn_save = st.form_submit_button("CẬP NHẬT THÔNG TIN", icon=":material/save:", type="primary")
                if btn_save:
                    if not new_name or not new_email:
                        st.error("Họ tên và Email không được để trống!")
                    else:
                        db.update_user_profile(username, new_name.strip(), new_email.strip(), new_phone.strip())
                        st.session_state["user"]["full_name"] = new_name.strip()
                        st.session_state["user"]["email"] = new_email.strip()
                        st.session_state["user"]["phone"] = new_phone.strip()
                        st.success("✅ Cập nhật thông tin cá nhân thành công!")

    with tab_pwd:
        with st.container(key="profile_password"):
            with st.form("change_pwd_form"):
                st.subheader(":material/lock: Đổi mật khẩu tài khoản", anchor=False)
                old_pwd = st.text_input("Mật khẩu hiện tại (*):", type="password")
                new_pwd = st.text_input("Mật khẩu mới (*):", type="password")
                new_pwd_cf = st.text_input("Xác nhận lại mật khẩu mới (*):", type="password")
                btn_pwd = st.form_submit_button("LƯU MẬT KHẨU MỚI", icon=":material/save:", type="primary")
                if btn_pwd:
                    if not old_pwd or not new_pwd:
                        st.error("Vui lòng nhập đầy đủ các trường mật khẩu!")
                    elif len(new_pwd) < 6:
                        st.error("Mật khẩu mới phải có tối thiểu 6 ký tự!")
                    elif new_pwd != new_pwd_cf:
                        st.error("Mật khẩu mới và mật khẩu xác nhận không khớp!")
                    else:
                        ok, msg = db.change_password(username, old_pwd, new_pwd)
                        if ok:
                            st.success(msg)
                        else:
                            st.error(msg)
