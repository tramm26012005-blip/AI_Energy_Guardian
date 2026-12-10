import streamlit as st
import streamlit.components.v1 as components
import src.database as db
import os
import base64
from pathlib import Path

# Khởi tạo cấu hình trang tổng thể
st.set_page_config(
    page_title="AI Energy Guardian - Dự Đoán Tiêu Thụ Điện",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Khởi tạo Cơ sở dữ liệu SQLite
db.init_database()
from src.admin_services import init_admin_schema
init_admin_schema()

# Kiểm tra trạng thái đăng nhập
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False
if "user" not in st.session_state:
    st.session_state["user"] = None
if "theme" not in st.session_state:
    st.session_state["theme"] = "light"

# Định nghĩa các trang
p_login = st.Page("views/login.py", title="Đăng Nhập / Đăng Ký", icon="🔐", default=True)

# 1. Nhóm trang cho Người Dùng (Khớp 100% Mockup)
p_user_dash = st.Page("views/user/dashboard.py", title="Tổng quan điện năng", icon="🏠", default=True)
p_user_upload = st.Page("views/user/upload_data.py", title="Tải Dữ Liệu", icon="📁", url_path="upload_data")
p_user_predict = st.Page("views/user/prediction.py", title="Dự Đoán Điện Năng", icon="⚡", url_path="prediction")
p_user_anomaly = st.Page("views/user/anomaly.py", title="Phân Tích Bất Thường", icon="🚨", url_path="anomaly")
p_user_bill = st.Page("views/user/bill.py", title="Ước Tính Hóa Đơn", icon="🧾", url_path="bill")
p_user_sim = st.Page("views/user/simulation.py", title="Mô Phỏng Tiết Kiệm", icon="🎛️", url_path="simulation")
p_user_recom = st.Page("views/user/recommendation.py", title="Nhận Đề Xuất Từ AI", icon="💡", url_path="recommendation")
p_user_history = st.Page("views/user/history.py", title="Lịch Sử Phân Tích", icon="🕒", url_path="history")
p_user_profile = st.Page("views/user/profile.py", title="Hồ sơ cá nhân", icon="⚙️", url_path="profile")

# 2. Nhóm trang Quản Trị Hệ Thống (Khớp 100% Mockup Admin media_1795210694236_32861e87.png)
p_adm_dash = st.Page("views/admin/system_overview.py", title="Tổng quan hệ thống", icon="🏠", url_path="admin_overview", default=True)
p_adm_users = st.Page("views/admin/user_management.py", title="Quản lý người dùng", icon=":material/group:", url_path="admin_users")
p_adm_data = st.Page("views/admin/data_management.py", title="Quản lý dữ liệu", icon=":material/database:", url_path="admin_data")
p_adm_model = st.Page("views/admin/model_management.py", title="Đánh giá mô hình", icon=":material/monitoring:", url_path="admin_model")
p_adm_audit = st.Page("views/admin/audit_logs.py", title="Nhật ký hoạt động", icon=":material/history:", url_path="admin_audit")
p_adm_settings = st.Page("views/admin/system_settings.py", title="Cấu hình hệ thống", icon="⚙️", url_path="admin_settings")
p_adm_versions = st.Page("views/admin/model_versions.py", title="Quản lý mô hình AI", icon=":material/memory:", url_path="admin_models")
p_adm_history = st.Page("views/admin/prediction_history.py", title="Lịch sử dự đoán", icon=":material/history:", url_path="admin_history")
p_adm_alerts = st.Page("views/admin/alerts.py", title="Quản lý cảnh báo", icon=":material/notifications:", url_path="admin_alerts")
p_adm_reports = st.Page("views/admin/reports.py", title="Báo cáo thống kê", icon=":material/bar_chart:", url_path="admin_reports")
p_adm_health = st.Page("views/admin/system_health.py", title="Giám sát hệ thống", icon=":material/monitor_heart:", url_path="admin_health")

# Điều hướng phân quyền theo vai trò (Role-Based Access Control)
if not st.session_state["logged_in"]:
    pg = st.navigation([p_login])
else:
    user = st.session_state["user"]
    role = user.get("role", "user")
    
    # CSS Tùy biến Sidebar Emerald Gradient và Chữ Trắng Rõ Ràng Khớp Mockup
    st.markdown("""
    <style>
    /* Nền Sidebar Xanh Rừng Đậm Gradient */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #053f31 0%, #053f31 15%, #064e3b 55%, #022019 100%) !important;
        color: #ffffff !important;
        position: relative !important;
    }

    [data-testid="stSidebarHeader"] {
        display: none !important;
        height: 0px !important;
        padding: 0px !important;
        margin: 0px !important;
    }

    .sidebar-top-brand {
        position: absolute !important;
        top: 14px !important;
        left: 16px !important;
        right: 16px !important;
        width: auto !important;
        z-index: 99999 !important;
        pointer-events: none;
    }

    section[data-testid="stSidebar"] [data-testid="stSidebarNav"] {
        margin-top: 0px !important;
        padding-top: 0px !important;
    }
    section[data-testid="stSidebar"] > div:first-child {
        padding-top: 0rem !important;
    }
    /* Reserve space before navigation, including versions without stSidebarNav. */
    section[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
        position: relative !important;
        padding-top: 120px !important;
    }

    /* Ẩn hoàn toàn header mặc định, nút Deploy, logo ảnh nhỏ và Menu 3 chấm */
    header, 
    [data-testid="stHeader"], 
    .stDeployButton, 
    [data-testid="stDeployButton"], 
    [data-testid="stLogo"],
    img[data-testid="stLogo"],
    #MainMenu, 
    footer, 
    div[data-testid="stToolbar"], 
    div[data-testid="stDecoration"] {
        display: none !important;
        visibility: hidden !important;
        height: 0px !important;
        min-height: 0px !important;
    }

    /* Kéo toàn bộ nội dung lên sát mép đỉnh trên cùng */
    [data-testid="stMain"] .block-container {
        padding-top: 0.1rem !important;
        margin-top: -2.2rem !important;
    }
    
    /* Màu chữ các mục menu trong Sidebar */
    section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a span,
    section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a div,
    section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a p,
    section[data-testid="stSidebar"] [data-testid="stSidebarNav"] span {
        color: #e2e8f0 !important;
        font-weight: 500 !important;
        font-size: 0.9rem !important;
    }

    /* Tiêu đề nhóm navigation */
    section[data-testid="stSidebar"] [data-testid="stSidebarNav"] > div > span,
    section[data-testid="stSidebar"] [data-testid="stSidebarNav"] h2,
    section[data-testid="stSidebar"] [data-testid="stSidebarNav"] h3 {
        color: #94a3b8 !important;
        font-size: 0.78rem !important;
        font-weight: 700 !important;
        text-transform: uppercase !important;
        letter-spacing: 0.5px !important;
    }

    /* Đường link navigation */
    [data-testid="stSidebarNav"] li a,
    [data-testid="stSidebarNavItems"] li a {
        border-radius: 12px !important;
        margin: 1px 6px !important;
        padding: 5px 12px !important;
        transition: all 0.2s ease !important;
    }

    [data-testid="stSidebarNav"] li a:hover,
    [data-testid="stSidebarNavItems"] li a:hover {
        background: rgba(25, 92, 93, 0.35) !important;
        color: #ffffff !important;
    }

    /* Active Nav Item - Pill Xanh Xám Teal Khớp 100% Mockup */
    [data-testid="stSidebarNav"] li a[aria-current="page"],
    [data-testid="stSidebarNavItems"] li a[aria-current="page"] {
        background: #195c5d !important;
        color: #ffffff !important;
        font-weight: 700 !important;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.25) !important;
    }
    [data-testid="stSidebarNav"] li a[aria-current="page"] span,
    [data-testid="stSidebarNavItems"] li a[aria-current="page"] span {
        color: #ffffff !important;
        font-weight: 700 !important;
    }

    /* Khoảng cách phân nhóm các mục menu theo ảnh mẫu */
    [data-testid="stSidebarNavItems"] li:nth-child(2) a,
    [data-testid="stSidebarNavItems"] li:nth-child(4) a,
    [data-testid="stSidebarNavItems"] li:nth-child(7) a {
        margin-bottom: 10px !important;
    }

    /* Nút Đăng xuất ở cuối sidebar */
    section[data-testid="stSidebar"] div.stButton > button {
        background: rgba(255, 255, 255, 0.08) !important;
        border: 1px solid rgba(255, 255, 255, 0.18) !important;
        color: #f1f5f9 !important;
        border-radius: 14px !important;
        font-weight: 600 !important;
        transition: all 0.2s ease !important;
    }
    section[data-testid="stSidebar"] div.stButton > button:hover {
        background: rgba(239, 68, 68, 0.25) !important;
        border-color: #ef4444 !important;
        color: #ef4444 !important;
    }
    </style>
    """, unsafe_allow_html=True)

    # Chèn Tên Thương Hiệu chuẩn đồ họa Mockup vào đầu Sidebar
    brand_b64 = ""
    brand_path = os.path.join(os.path.dirname(__file__), "assets", "admin_brand_logo.png")
    if os.path.exists(brand_path):
        with open(brand_path, "rb") as f:
            brand_b64 = base64.b64encode(f.read()).decode()

    role_badge = "Quản trị viên (Admin)" if role == "admin" else "Người dùng (User)"
    # Phát âm thanh chào mừng AI Voice nếu vừa đăng nhập bằng giọng nói
    if "voice_welcome" in st.session_state:
        from src.voice_assistant import speak_audio
        welcome_msg = st.session_state.pop("voice_welcome")
        speak_audio(welcome_msg)
        st.toast(welcome_msg, icon="🤖")

    if role == "admin":
        menu = [
            (p_adm_dash, "Tổng quan hệ thống", "home"),
            (p_adm_users, "Quản lý người dùng", "group"),
            (p_adm_data, "Quản lý dữ liệu", "database"),
            (p_adm_versions, "Quản lý mô hình AI", "memory"),
            (p_adm_model, "Đánh giá mô hình", "monitoring"),
            (p_adm_history, "Lịch sử dự đoán", "history"),
            (p_adm_alerts, "Quản lý cảnh báo", "notifications"),
            (p_adm_reports, "Báo cáo thống kê", "bar_chart"),
            (p_adm_health, "Giám sát hệ thống", "monitor_heart"),
            (p_adm_audit, "Nhật ký hoạt động", "history"),
            (p_adm_settings, "Cấu hình hệ thống", "settings"),
        ]
    else:
        menu = [
            (p_user_dash, "Tổng quan điện năng", "home"),
            (p_user_upload, "Tải dữ liệu CSV / Excel", "upload_file"),
            (p_user_predict, "Dự đoán điện năng", "bolt"),
            (p_user_anomaly, "Phân tích bất thường", "analytics"),
            (p_user_bill, "Ước tính hóa đơn", "receipt_long"),
            (p_user_sim, "Mô phỏng tiết kiệm", "tune"),
            (p_user_recom, "Đề xuất tiết kiệm", "lightbulb"),
            (p_user_history, "Lịch sử của tôi", "schedule"),
            (p_user_profile, "Hồ sơ cá nhân", "person"),
        ]

    login_shortcuts = st.Page("views/login.py", title="Mở nhanh theo tài khoản", url_path="mo-nhanh")
    pg = st.navigation([page for page, _, _ in menu] + [login_shortcuts], position="hidden")
    if role == "admin" and pg.url_path != "mo-nhanh":
        stylesheet = Path(__file__).parent / "assets" / "admin_content.css"
        st.html(f"<style>{stylesheet.read_text(encoding='utf-8')}</style>")

    st.html("""
    <style>
    section[data-testid="stSidebar"]:has(.st-key-admin_sidebar) {
        width: min(250px, 100vw) !important;
        min-width: min(250px, 100vw) !important;
        max-width: min(250px, 100vw) !important;
    }
    section[data-testid="stSidebar"]:has(.st-key-admin_sidebar) [data-testid="stSidebarContent"] {
        padding-top: 0 !important;
    }
    section[data-testid="stSidebar"]:has(.st-key-admin_sidebar) [data-testid="stSidebarUserContent"] {
        padding: 14px 10px 8px !important;
    }
    .st-key-admin_sidebar .admin-brand { text-align: center; padding: 8px 0 18px; }
    .admin-brand-lockup {
        display: flex; align-items: center; justify-content: center; gap: 8px;
    }
    .admin-brand-name {
        display: block;
        color: #fff;
        font-size: 1.2rem;
        font-weight: 800;
        line-height: 1.15;
        text-align: left;
    }
    .admin-brand-name strong { display: block; color: #abed83; }
    .admin-brand-mark {
        display: block; width: 43px; height: 38px; overflow: hidden; flex-shrink: 0;
    }
    .admin-brand-mark img {
        display: block; width: 127px; max-width: none; height: 38px;
    }
    .st-key-admin_sidebar .admin-role {
        display: block; margin: 8px auto 0; width: min(85%, 240px); padding: 4px 8px;
        border-radius: 999px; background: #175848; color: white;
        border: 1px solid #398471; font-size: .78rem; font-weight: 750;
    }
    .st-key-admin_sidebar {
        width: 100%;
        max-width: 320px;
        min-height: calc(100dvh - 24px);
        margin-inline: auto;
        gap: 4px !important;
    }
    .st-key-admin_sidebar > :has(.st-key-admin_footer),
    .st-key-admin_sidebar > .st-key-admin_footer {
        margin-top: auto;
    }
    .st-key-admin_sidebar .st-key-admin_footer {
        padding: 16px 0 4px;
    }
    .st-key-admin_sidebar a {
        box-sizing: border-box;
        min-height: 44px !important;
        padding: 8px 12px !important;
        border-radius: 8px;
    }
    .st-key-admin_sidebar a,
    .st-key-admin_sidebar a * {
        color: #f1f5f9 !important;
    }
    .st-key-admin_sidebar .st-key-admin_active a,
    .st-key-admin_sidebar a:hover {
        background: #258650 !important;
    }
    .st-key-admin_footer button { width: 100%; min-height: 44px; }
    </style>
    """)

    with st.sidebar.container(key="admin_sidebar", gap=None):
        st.html(f"""
        <div class="admin-brand" data-workspace-role="{ 'admin' if role == 'admin' else 'user' }">
            <div class="admin-brand-lockup">
                <span class="admin-brand-mark" aria-hidden="true"><img src="data:image/png;base64,{brand_b64}" alt=""></span>
                <span class="admin-brand-name">AI Energy <strong>Guardian</strong></span>
            </div>
            <span class="admin-role">{role_badge}</span>
        </div>
        """)
        for page, label, icon in menu:
            if page.url_path == pg.url_path:
                with st.container(key="admin_active"):
                    st.page_link(page, label=label, icon=f":material/{icon}:", width="stretch")
            else:
                st.page_link(page, label=label, icon=f":material/{icon}:", width="stretch")

        with st.container(key="admin_footer", gap=None):
            if role == "admin":
                st.page_link(login_shortcuts, label="Mở nhanh theo tài khoản", icon=":material/login:")
            logout = st.button("Đăng xuất", icon=":material/logout:", width="stretch", key="btn_logout_sidebar")

    if logout:
        db.log_action(user.get("username"), "LOGOUT", f"{role_badge} đăng xuất khỏi hệ thống")
        st.session_state["logged_in"] = False
        st.session_state["user"] = None
        st.rerun()

if (st.session_state.get("logged_in")
        and (st.session_state.get("user") or {}).get("role") == "user"
        and pg.url_path != "mo-nhanh"):
    from src.user_appearance import apply_user_appearance, apply_user_content_scale, render_user_topbar

    apply_user_appearance()
    with st.container(key="user_workspace"):
        render_user_topbar(menu, pg, user)
        with st.container(key="user_page_content"):
            pg.run()
        apply_user_content_scale()
else:
    pg.run()
