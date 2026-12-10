import streamlit as st
import streamlit.components.v1 as components
import os
import base64
import src.database as db
from src.voice_assistant import get_voice_login_component_html

# 1. TỰ ĐỘNG HÓA: XỬ LÝ LỆNH GIỌNG NÓI TỪ QUERY PARAM VÀ ĐĂNG NHẬP VÀO PHÂN QUYỀN
theme_q = st.query_params.get("theme")
if theme_q in ["light", "dark"]:
    st.session_state["theme"] = theme_q
    st.query_params.clear()

if "theme" not in st.session_state:
    st.session_state["theme"] = "light"
is_dark = (st.session_state.get("theme") == "dark")

# Đọc ảnh nền D:\tiêu thụ điện\WEB\assets\login.png thành base64 để làm full background
bg_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "login.png")
bg_b64 = ""
if os.path.exists(bg_path):
    with open(bg_path, "rb") as f:
        bg_b64 = base64.b64encode(f.read()).decode()

# Tùy biến biến style động theo Chế độ Sáng / Tối (Light / Dark)
if is_dark:
    bg_overlay = "linear-gradient(rgba(10, 15, 30, 0.58), rgba(10, 15, 30, 0.72)), "
    card_bg = "rgba(15, 23, 42, 0.88)"
    card_border = "2.5px solid rgba(56, 189, 248, 0.85)"
    card_shadow = "0 35px 80px rgba(0, 0, 0, 0.9), 0 14px 32px rgba(0, 0, 0, 0.7), 0 4px 12px rgba(0, 0, 0, 0.4), 0 0 0 1.5px rgba(56, 189, 248, 0.6), 0 0 35px rgba(14, 165, 233, 0.6), 0 0 70px rgba(6, 182, 212, 0.4), inset 0 2px 5px rgba(255, 255, 255, 0.35), inset 0 -2px 5px rgba(56, 189, 248, 0.4)"
    logo_badge_bg = "#1e293b"
    logo_badge_border = "1px solid rgba(56, 189, 248, 0.35)"
    logo_badge_shadow = "0 2px 8px rgba(0, 0, 0, 0.4)"
    brand_name_color = "#38bdf8"
    welcome_color = "#f8fafc"
    desc_color = "#94a3b8"
    input_bg = "#1e293b"
    input_border = "1.5px solid rgba(148, 163, 184, 0.35)"
    input_focus_bg = "#0f172a"
    input_focus_border = "#38bdf8"
    input_focus_shadow = "0 0 0 2px rgba(56, 189, 248, 0.25)"
    input_text = "#f8fafc"
    input_placeholder = "#64748b"
    checkbox_text = "#cbd5e1"
    sub_btn_bg = "#1e293b"
    sub_btn_border = "1.5px solid rgba(148, 163, 184, 0.3)"
    sub_btn_text = "#f1f5f9"
    sub_btn_hover_bg = "#334155"
    sub_btn_hover_border = "#38bdf8"
    sub_btn_hover_text = "#38bdf8"
    reg_switch_color = "#38bdf8"
    reg_switch_hover_color = "#7dd3fc"
    divider_color = "#64748b"
    theme_sun_style = "opacity: 0.55 !important; background: transparent !important;"
    theme_sun_hover = "opacity: 1 !important; background: rgba(255, 255, 255, 0.12) !important; transform: scale(1.05) !important;"
    theme_moon_style = "background: rgba(56, 189, 248, 0.3) !important; box-shadow: 0 0 10px rgba(56, 189, 248, 0.8) !important; transform: scale(1.1) !important; opacity: 1 !important;"
    theme_moon_hover = "background: rgba(56, 189, 248, 0.4) !important;"
else:
    bg_overlay = ""
    card_bg = "rgba(255, 255, 255, 0.85)"
    card_border = "2.5px solid rgba(255, 255, 255, 1.0)"
    card_shadow = "0 35px 80px rgba(15, 23, 42, 0.32), 0 14px 32px rgba(15, 23, 42, 0.22), 0 4px 12px rgba(15, 23, 42, 0.12), 0 0 0 1.5px rgba(255, 255, 255, 0.9), 0 0 30px rgba(255, 255, 255, 0.95), 0 0 60px rgba(186, 230, 253, 0.6), inset 0 2px 5px rgba(255, 255, 255, 1.0), inset 0 -2px 5px rgba(255, 255, 255, 0.65)"
    logo_badge_bg = "#ffffff"
    logo_badge_border = "1px solid rgba(226, 232, 240, 0.85)"
    logo_badge_shadow = "0 2px 8px rgba(16, 185, 129, 0.12)"
    brand_name_color = "#0f2b48"
    welcome_color = "#0f172a"
    desc_color = "#475569"
    input_bg = "#f1f6fb"
    input_border = "1.5px solid #d2e4f5"
    input_focus_bg = "#ffffff"
    input_focus_border = "#0284c7"
    input_focus_shadow = "0 0 0 2px rgba(2, 132, 199, 0.2)"
    input_text = "#0f172a"
    input_placeholder = "#8da2b5"
    checkbox_text = "#475569"
    sub_btn_bg = "#ffffff"
    sub_btn_border = "1.5px solid #e2e8f0"
    sub_btn_text = "#1e293b"
    sub_btn_hover_bg = "#f0f9ff"
    sub_btn_hover_border = "#0ea5e9"
    sub_btn_hover_text = "#0284c7"
    reg_switch_color = "#0284c7"
    reg_switch_hover_color = "#0369a1"
    divider_color = "#94a3b8"
    theme_sun_style = "background: rgba(255, 255, 255, 0.25) !important; box-shadow: 0 0 10px rgba(251, 191, 36, 0.8) !important; transform: scale(1.1) !important; opacity: 1 !important;"
    theme_sun_hover = "background: rgba(255, 255, 255, 0.35) !important;"
    theme_moon_style = "opacity: 0.55 !important; background: transparent !important;"
    theme_moon_hover = "opacity: 1 !important; background: rgba(255, 255, 255, 0.12) !important; transform: scale(1.05) !important;"

# Inject CSS tùy biến chính xác 100% theo Mockup Hình 2 người dùng cung cấp
st.markdown(f"""
<style>
/* Ẩn header, toolbar, sidebar và footer mặc định của Streamlit trên trang login */
header, [data-testid="stHeader"] {{display: none !important;}}
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {{display: none !important;}}
.stDeployButton {{display: none !important;}}
#MainMenu {{visibility: hidden !important;}}
footer {{visibility: hidden !important;}}

/* Giữ nền toàn màn hình, cho phép cuộn phần nội dung khi biểu mẫu dài. */
html, body, .stApp, [data-testid="stAppViewContainer"], section.main {{
    overflow: hidden !important;
    height: 100vh !important;
    max-height: 100vh !important;
    margin: 0 !important;
    padding: 0 !important;
}}

[data-testid="stAppViewContainer"] [data-testid="stMain"] {{
    overflow-x: hidden !important;
    overflow-y: auto !important;
}}

/* Background Image Full-Screen từ assets/login.png - Chuẩn tỉ lệ toàn màn hình */
.stApp, [data-testid="stAppViewContainer"] {{
    background-image: {bg_overlay}url("data:image/png;base64,{bg_b64}") !important;
    background-size: 100% 100% !important;
    background-position: center top !important;
    background-repeat: no-repeat !important;
    background-attachment: fixed !important;
    font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, sans-serif !important;
}}

/* Bỏ nền mặc định của Streamlit containers để lộ trọn vẹn hình nền */
section.main, .block-container, [data-testid="stVerticalBlock"] {{
    background: transparent !important;
}}

/* Căn lề vừa vặn màn hình */
.block-container {{
    padding-top: 1.2rem !important;
    padding-bottom: 0.5rem !important;
    padding-left: 2rem !important;
    padding-right: 2.5rem !important;
    max-width: 1650px !important;
    width: 100% !important;
    min-height: 100vh !important;
    height: auto !important;
    max-height: none !important;
    overflow: visible !important;
}}

/* NÚT CHUYỂN CHẾ ĐỘ SÁNG / TỐI (MẶT TRỜI VÀ MẶT TRĂNG BẤM ĐƯỢC 100% KHỚP HÌNH 2) */
div.st-key-top_theme_wrapper {{
    display: flex !important;
    justify-content: flex-end !important;
    align-items: center !important;
    margin-bottom: -10px !important;
    padding-right: 14px !important;
    z-index: 99 !important;
    position: relative !important;
}}

div.st-key-top_theme_wrapper div[data-testid="stHorizontalBlock"] {{
    background: #1e293b !important;
    border-radius: 20px !important;
    padding: 2px 4px !important;
    display: flex !important;
    flex-direction: row !important;
    flex-wrap: nowrap !important;
    align-items: center !important;
    justify-content: center !important;
    border: 1px solid rgba(255, 255, 255, 0.22) !important;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3) !important;
    width: 82px !important;
    min-width: 82px !important;
    max-width: 82px !important;
    height: 32px !important;
    min-height: 32px !important;
    max-height: 32px !important;
    margin-left: auto !important;
    gap: 2px !important;
}}

div.st-key-top_theme_wrapper div[data-testid="stColumn"] {{
    min-width: 0 !important;
    width: 36px !important;
    max-width: 36px !important;
    flex: 0 0 36px !important;
    padding: 0 !important;
    margin: 0 !important;
}}

div.st-key-top_theme_wrapper div[data-testid="stColumn"] > div {{
    min-width: 0 !important;
    width: 100% !important;
    padding: 0 !important;
    margin: 0 !important;
}}

div[data-testid="stColumn"]:nth-child(2) div.st-key-top_theme_wrapper div[data-testid="stButton"] > button,
div.st-key-top_theme_wrapper button {{
    background: transparent !important;
    border: none !important;
    border-radius: 14px !important;
    width: 36px !important;
    height: 26px !important;
    min-height: 26px !important;
    max-height: 26px !important;
    padding: 0 !important;
    margin: 0 !important;
    font-size: 0.95rem !important;
    line-height: 1 !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    cursor: pointer !important;
    box-shadow: none !important;
    color: #ffffff !important;
    transition: all 0.22s cubic-bezier(0.4, 0, 0.2, 1) !important;
}}

div.st-key-top_theme_wrapper button:focus {{
    outline: none !important;
    box-shadow: none !important;
}}

div.st-key-top_theme_wrapper div.st-key-theme_btn_light button {{
    {theme_sun_style}
}}
div.st-key-top_theme_wrapper div.st-key-theme_btn_light button:hover {{
    {theme_sun_hover}
}}
div.st-key-top_theme_wrapper div.st-key-theme_btn_dark button {{
    {theme_moon_style}
}}
div.st-key-top_theme_wrapper div.st-key-theme_btn_dark button:hover {{
    {theme_moon_hover}
}}

/* KHUNG LOGIN CARD BO TRÒN 32PX, TO RỘNG VÀ NHÍCH XUỐNG CHÍNH XÁC NHƯ HÌNH 2 */
div[data-testid="stVerticalBlockBorderWrapper"]:has(div.st-key-login_card),
div.st-key-login_card,
div[class*="st-key-login_card"],
div[data-testid="stColumn"]:nth-child(2) div[data-testid="stVerticalBlockBorderWrapper"] {{
    background: {card_bg} !important;
    backdrop-filter: blur(28px) saturate(180%) !important;
    -webkit-backdrop-filter: blur(28px) saturate(180%) !important;
    border-radius: 32px !important;
    border: {card_border} !important;
    box-shadow: {card_shadow} !important;
    padding: 18px 24px 14px 24px !important;
    width: 100% !important;
    max-width: 450px !important;
    margin-top: 18px !important; /* Nhích xuống vị trí đẹp cân đối khớp Hình 2 */
    margin-left: auto !important;
    margin-right: auto !important;
}}

/* Khử border bên trong wrapper */
div[data-testid="stColumn"]:nth-child(2) div[data-testid="stVerticalBlockBorderWrapper"] > div {{
    border: none !important;
    background: transparent !important;
    padding: 0 !important;
}}

/* Khử nền và border cho các cột con lồng bên trong Card (nút 2 cột, remember/forgot) */
div[data-testid="stColumn"]:nth-child(2) div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {{
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 0 !important;
}}

/* Form không viền, không padding thừa */
div[data-testid="stForm"] {{
    border: none !important;
    padding: 0 !important;
    background: transparent !important;
}}

/* Iframe Web Speech không viền */
iframe {{
    border: none !important;
}}

.card-brand {{
    display: flex;
    flex-direction: column;
    align-items: center;
    margin-bottom: 2px;
}}
.card-logo-badge {{
    background: {logo_badge_bg} !important;
    border-radius: 16px !important;
    padding: 4px 14px !important;
    display: inline-flex !important;
    align-items: center !important;
    gap: 6px !important;
    box-shadow: {logo_badge_shadow} !important;
    border: {logo_badge_border} !important;
}}
.card-brand-name {{
    font-size: 1.05rem !important;
    font-weight: 800 !important;
    color: {brand_name_color} !important;
    letter-spacing: -0.2px !important;
}}
.login-brand-mark {{
    display: inline-block; position: relative; width: 42px; height: 36px; flex-shrink: 0;
    background: #13425b;
    clip-path: polygon(50% 0, 100% 44%, 90% 44%, 90% 100%, 10% 100%, 10% 44%, 0 44%);
}}
.login-brand-mark::before {{
    content: ""; position: absolute; inset: 4px;
    background: #e7f8f0;
    clip-path: polygon(50% 0, 100% 43%, 87% 43%, 87% 100%, 13% 100%, 13% 43%, 0 43%);
}}
.login-brand-mark::after {{
    content: ""; position: absolute; inset: 7px 12px 3px;
    background: linear-gradient(135deg, #ffcc38, #ee9a0e);
    clip-path: polygon(52% 0, 96% 0, 65% 39%, 100% 39%, 27% 100%, 44% 57%, 7% 57%);
}}
.card-welcome {{
    font-size: 1.55rem !important;
    font-weight: 800 !important;
    color: {welcome_color} !important;
    margin: 3px 0 1px 0 !important;
    text-align: center !important;
    letter-spacing: -0.3px !important;
}}
.card-desc {{
    font-size: 0.82rem !important;
    color: {desc_color} !important;
    margin-bottom: 6px !important;
    text-align: center !important;
    font-weight: 500 !important;
}}

/* Style cho các ô input text dạng Pill bo tròn mượt mà chuẩn Hình 2 */
div[data-testid="stTextInputRootElement"],
div[data-baseweb="input"],
div[data-baseweb="base-input"] {{
    background-color: {input_bg} !important;
    border: {input_border} !important;
    border-radius: 22px !important;
    padding: 0 14px !important;
    height: 40px !important;
    box-shadow: inset 0 1px 2px rgba(0, 0, 0, 0.02) !important;
    transition: all 0.2s ease !important;
    margin-bottom: 2px !important;
}}

div[data-testid="stTextInputRootElement"]:focus-within,
div[data-baseweb="input"]:focus-within {{
    border-color: {input_focus_border} !important;
    background-color: {input_focus_bg} !important;
    box-shadow: {input_focus_shadow} !important;
}}

div[data-testid="stTextInputRootElement"] input,
div[data-baseweb="input"] input {{
    background-color: transparent !important;
    color: {input_text} !important;
    font-size: 0.92rem !important;
    font-weight: 500 !important;
}}

div[data-testid="stTextInputRootElement"] input::placeholder,
div[data-baseweb="input"] input::placeholder {{
    color: {input_placeholder} !important;
    font-weight: 400 !important;
}}

/* Style cho Checkbox ghi nhớ đăng nhập */
div[data-testid="stCheckbox"] {{
    margin-top: 1px !important;
    margin-bottom: 1px !important;
}}
div[data-testid="stCheckbox"] label p,
div[data-testid="stCheckbox"] label span {{
    color: {checkbox_text} !important;
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    white-space: nowrap !important;
}}

/* Nút Đăng nhập Gradient Xanh biển/Cyan bo tròn Pill khớp Hình 2 */
div[data-testid="stFormSubmitButton"] > button,
button[kind="primary"],
div.stButton > button[kind="primary"] {{
    background: linear-gradient(100deg, #08abc4 0%, #064be4 100%) !important;
    background-color: #0ea5e9 !important;
    border: 1px solid rgba(255, 255, 255, 0.45) !important;
    border-radius: 25px !important;
    color: #ffffff !important;
    font-weight: 700 !important;
    font-size: 1.02rem !important;
    height: 44px !important;
    box-shadow: 0 8px 25px rgba(14, 165, 233, 0.48), 0 2px 6px rgba(14, 165, 233, 0.3), inset 0 1px 2px rgba(255, 255, 255, 0.5) !important;
    transition: all 0.2s ease !important;
    margin-top: 2px !important;
}}

div[data-testid="stFormSubmitButton"] > button:hover,
button[kind="primary"]:hover {{
    transform: translateY(-2px) !important;
    box-shadow: 0 12px 30px rgba(14, 165, 233, 0.65), 0 0 18px rgba(6, 182, 212, 0.45), inset 0 1px 2px rgba(255, 255, 255, 0.7) !important;
}}

/* Nút phụ / Quick Login Pill Buttons trắng thanh lịch */
div[data-testid="stColumn"]:nth-child(2) div[data-testid="stButton"] > button {{
    background: {sub_btn_bg} !important;
    border: {sub_btn_border} !important;
    border-radius: 20px !important;
    color: {sub_btn_text} !important;
    font-weight: 600 !important;
    font-size: 0.84rem !important;
    height: 36px !important;
    box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04) !important;
    transition: all 0.2s ease !important;
}}

div[data-testid="stColumn"]:nth-child(2) div[data-testid="stButton"] > button:hover {{
    background: {sub_btn_hover_bg} !important;
    border-color: {sub_btn_hover_border} !important;
    color: {sub_btn_hover_text} !important;
    transform: translateY(-1px) !important;
}}

/* Nút chuyển đổi form đăng ký tinh tế */
.btn-reg-switch div[data-testid="stButton"] > button {{
    background: transparent !important;
    border: none !important;
    color: {reg_switch_color} !important;
    font-weight: 600 !important;
    font-size: 0.82rem !important;
    box-shadow: none !important;
    height: 24px !important;
    padding: 0 !important;
}}
.btn-reg-switch div[data-testid="stButton"] > button:hover {{
    background: rgba(2, 132, 199, 0.06) !important;
    border: none !important;
    color: {reg_switch_hover_color} !important;
}}

.forgot-pass {{
    color: {reg_switch_color} !important;
}}
.card-divider {{
    color: {divider_color} !important;
}}
.card-divider::before, .card-divider::after {{
    background: rgba(148, 163, 184, 0.25) !important;
}}
</style>
""", unsafe_allow_html=True)

# 2 CỘT CHÍNH: Cột trái 64% & Cột phải 36% (Chứa khung login bo tròn và nút theme khớp Hình 2)
col_spacer, col_card = st.columns([1.88, 1.12], gap="large")

with col_spacer:
    # Spacer container - Hình nền phía sau chứa trọn vẹn toàn bộ đồ họa Nhà thông minh, Thiết bị, Tiêu đề
    st.markdown("<div style='min-height: 10px;'></div>", unsafe_allow_html=True)

with col_card:
    # Nút chuyển chế độ sáng/tối (Mặt trời & Mặt trăng trong khung đen) BẤM ĐƯỢC 100% khớp Hình 2
    with st.container(key="top_theme_wrapper"):
        t1, t2 = st.columns([1, 1], gap=0)
        with t1:
            if st.button("☀️", key="theme_btn_light", help="Chuyển sang Chế độ Sáng (Ban ngày)"):
                st.session_state["theme"] = "light"
                st.rerun()
        with t2:
            if st.button("🌙", key="theme_btn_dark", help="Chuyển sang Chế độ Tối (Ban đêm)"):
                st.session_state["theme"] = "dark"
                st.rerun()

    if "auth_mode" not in st.session_state:
        st.session_state["auth_mode"] = "login"

    # Toàn bộ nội dung Card được gói trong container có border và key="login_card"
    with st.container(border=True, key="login_card", gap="small"):
        # Header logo badge của Card
        st.markdown("""
        <div class="card-brand">
            <div class="card-logo-badge">
                <span class="login-brand-mark" aria-hidden="true"></span>
                <span class="card-brand-name">AI Energy Guardian</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # CẢNH BÁO NẾU AI CHƯA NGHE RÕ GIỌNG NÓI
        if "voice_error" in st.session_state:
            st.warning(st.session_state.pop("voice_error"))

        if st.session_state["auth_mode"] == "login":
            st.html("""
            <style>
            [data-testid="stMain"]:has(.login-scroll-lock) {
                overflow-y: hidden !important;
            }
            [data-testid="stMainBlockContainer"]:has(.login-scroll-lock) {
                zoom: clamp(.25, tan(atan2(100dvh, 790px)), .94);
            }
            div.st-key-login_card:has(.login-scroll-lock),
            div[data-testid="stVerticalBlockBorderWrapper"]:has(div.st-key-login_card .login-scroll-lock) {
                max-width: 410px !important;
                padding: 14px 19px 12px !important;
            }
            </style>
            <span class="login-scroll-lock" hidden></span>
            """)
            st.markdown("""
            <div class="card-welcome">Chào mừng trở lại!</div>
            <div class="card-desc">Mở nhanh theo vai trò hoặc đăng nhập bằng tài khoản</div>
            """, unsafe_allow_html=True)

            st.iframe(get_voice_login_component_html(is_dark=is_dark, account_only=True), height=132)
            col_v1, col_v2 = st.columns(2, gap="small")
            admin_requested = col_v1.button('👑 Lệnh giọng: "Admin"', width="stretch", key="quick_open_admin")
            user_requested = col_v2.button('👤 Lệnh giọng: "User 1"', width="stretch", key="quick_open_user")
            if admin_requested or user_requested:
                requested_role = "admin" if admin_requested else "user"
                account = st.session_state.get("user") or {}
                if st.session_state.get("logged_in") and account.get("role") == requested_role:
                    st.switch_page("views/admin/system_overview.py" if admin_requested else "views/user/dashboard.py")
                st.info("Chưa có phiên đăng nhập đúng vai trò. Hãy đăng nhập bằng tài khoản tương ứng.")

            st.markdown(f"<div class='card-divider' style='text-align: center; font-size: 0.74rem; margin: 4px 0 6px 0; font-weight: 500;'>Hoặc đăng nhập thủ công bằng tài khoản</div>", unsafe_allow_html=True)

            # 3. FORM ĐĂNG NHẬP THỦ CÔNG
            with st.form("form_login_styled"):
                username_input = st.text_input(
                    "Tên đăng nhập / Email:",
                    key="login_account",
                    placeholder="👤  Tên đăng nhập hoặc Email",
                    label_visibility="collapsed"
                )
                password_input = st.text_input(
                    "Mật khẩu:",
                    type="password",
                    placeholder="🔒  Mật khẩu",
                    label_visibility="collapsed"
                )

                # Checkbox Ghi nhớ & Quên mật khẩu
                c_remember, c_forgot = st.columns([1.3, 0.85])
                with c_remember:
                    remember_me = st.checkbox("Ghi nhớ đăng nhập", value=True)
                with c_forgot:
                    st.markdown(f"<div style='text-align: right; padding-top: 1px;'><a href='#' class='forgot-pass' style='text-decoration: none; font-size: 0.8rem; font-weight: 500;'>Quên mật khẩu?</a></div>", unsafe_allow_html=True)

                btn_login = st.form_submit_button("➔   Đăng nhập", type="primary", use_container_width=True)

                if btn_login:
                    if not username_input or not password_input:
                        st.error("Vui lòng nhập tên đăng nhập/email và mật khẩu!")
                    else:
                        success, user, message = db.authenticate_user(username_input.strip(), password_input)
                        if not success:
                            st.error(message)
                        else:
                            st.session_state["logged_in"] = True
                            st.session_state["user"] = user
                            st.success("Đăng nhập thành công! Đang chuyển hướng...")
                            st.rerun()

            # Nút chuyển sang form Đăng ký
            st.markdown("<div class='btn-reg-switch' style='text-align: center; margin-top: 2px;'>", unsafe_allow_html=True)
            if st.button("👤  Chưa có tài khoản? Đăng ký ngay >", use_container_width=True):
                st.session_state["auth_mode"] = "register"
                st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

        else:
            # GIAO DIỆN ĐĂNG KÝ TÀI KHOẢN MỚI
            st.markdown("""
            <div class="card-welcome">Tạo Tài Khoản Mới</div>
            <div class="card-desc">Gia nhập cộng đồng sống xanh và quản lý điện thông minh</div>
            """, unsafe_allow_html=True)

            with st.form("form_register_styled"):
                r_username = st.text_input("Tên đăng nhập:", placeholder="👤 Tên đăng nhập mới (*)")
                r_name = st.text_input("Họ và tên:", placeholder="Họ và tên của bạn (*)")
                r_email = st.text_input("Email:", placeholder="✉️ Email liên hệ (*)")
                r_phone = st.text_input("Số điện thoại:", placeholder="📞 Số điện thoại")
                r_pwd = st.text_input("Mật khẩu:", type="password", placeholder="🔒 Mật khẩu (tối thiểu 8 ký tự: Hoa, Thường, Số, @#$...) (*)")
                r_pwd_cf = st.text_input("Xác nhận mật khẩu:", type="password", placeholder="🔒 Nhập lại mật khẩu (*)")
                st.caption("🛡️ **Chính sách mật khẩu:** Tối thiểu 8 ký tự, gồm ít nhất 1 chữ hoa, 1 chữ thường, 1 chữ số và 1 ký tự đặc biệt.")

                btn_reg = st.form_submit_button("➔   Đăng Ký Tài Khoản", type="primary", use_container_width=True)

                if btn_reg:
                    if not r_username or not r_name or not r_email or not r_pwd:
                        st.error("Vui lòng điền đủ các thông tin có dấu (*)")
                    elif r_pwd != r_pwd_cf:
                        st.error("Mật khẩu xác nhận không trùng khớp!")
                    else:
                        ok, msg = db.register_user(r_username.strip(), r_pwd, r_name.strip(), r_email.strip(), r_phone.strip())
                        if ok:
                            st.success(msg)
                            st.session_state["auth_mode"] = "login"
                            st.rerun()
                        else:
                            st.error(msg)

            st.markdown("<div class='btn-reg-switch' style='text-align: center; margin-top: 2px;'>", unsafe_allow_html=True)
            if st.button("⬅️  Quay lại màn hình Đăng nhập", use_container_width=True):
                st.session_state["auth_mode"] = "login"
                st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)
