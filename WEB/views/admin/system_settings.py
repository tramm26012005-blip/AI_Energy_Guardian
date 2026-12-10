from src.admin_appearance import apply_admin_appearance
import sqlite3

import streamlit as st
import src.database as db

admin = st.session_state.get("user") or {}
if admin.get("role") != "admin":
    st.error("Bạn cần tài khoản quản trị để chỉnh cấu hình hệ thống.")
    st.stop()
try:
    settings = db.get_all_settings()
except sqlite3.Error as error:
    st.error(f"Không thể đọc cấu hình: {error}")
    st.stop()

st.html("""
<style>
[data-testid="stMainBlockContainer"]:has(.st-key-settings_page) {
    max-width: none !important; margin-top: 0 !important; padding: 1rem 1rem 2rem !important;
}
.st-key-settings_page { gap: 16px !important; }
.settings-header { display: flex; align-items: center; gap: 16px; padding: 18px 20px; border-radius: 18px;
    background: radial-gradient(at top right, #bceccb, transparent 45%), linear-gradient(110deg, #fff, #f1fbf6); }
.settings-header h1 { font-size: clamp(1.6rem, 2.4vw, 2.2rem); margin: 0 0 8px; line-height: 1.2; color: #102336; }
.settings-header p { font-size: .94rem; color: #263c43; margin: 0; }
.settings-symbol { font: 30px "Material Symbols Rounded"; font-feature-settings: "liga"; color: #078c42; }
.settings-header .settings-symbol { font-size: 48px; }
.st-key-settings_page [data-testid="stForm"] { padding: 16px; background: #ffffff80;
    border: 1px solid #dce8ee; border-radius: 18px; box-shadow: 0 4px 14px #143b2510; }
.st-key-settings_tariff, .st-key-settings_alerts, .st-key-settings_operation {
    background: #fff; border: 1px solid #e1e9ee !important; border-radius: 16px !important;
    box-shadow: 0 3px 10px #143b250a;
}
.settings-section { display: flex; align-items: center; gap: 12px; padding: 12px 14px; border-radius: 12px; margin-bottom: 10px; }
.settings-section h2 { font-size: 1.3rem; color: #102336; margin: 0; line-height: 1.3; }
[data-testid="stAppViewContainer"]:has(.st-key-settings_page) { background: #eef4fc !important; }
.settings-art {
    display: grid; place-content: center; justify-items: center; gap: 3px;
    min-height: 126px; border-radius: 20px; color: #08713d;
    background: radial-gradient(ellipse at 73% 100%, #bcead0 0 48%, transparent 49%), #e6f6ef;
}
.settings-art .settings-symbol { font-size: clamp(38px, 5vw, 66px); text-shadow: 0 4px 8px #0f71352a; }
.settings-object { position: relative; width: 118px; height: 95px; }
.settings-vat::before { content: ""; position: absolute; inset: 51px 16px 14px 7px;
    transform: skewY(10deg); border-radius: 9px; background: #ddf8df;
    box-shadow: 0 8px #79c68d, 0 12px #c6efd2, 0 18px #3ba562; }
.settings-vat strong { position: absolute; top: 10px; left: 23px; padding: 9px 13px;
    transform: rotate(8deg); border-radius: 8px; color: white; font-size: 21px;
    background: linear-gradient(145deg,#65bb5c,#047436); box-shadow: 3px 4px #066b32; }
.settings-vat b { position: absolute; right: 0; bottom: 5px; border-radius: 50%;
    padding: 4px 10px; color: white; background: linear-gradient(145deg,#37b85e,#076833); font-size: 22px; }
.settings-siren::before { content: ""; position: absolute; inset: 28px 30px 14px;
    border-radius: 29px 29px 8px 8px; background: linear-gradient(105deg,#fff0a2,#ffc336 58%,#eb960f);
    box-shadow: inset 0 0 0 3px #ffd764; }
.settings-siren::after { content: ""; position: absolute; inset: auto 22px 9px; height: 13px;
    border-radius: 5px; background: linear-gradient(#36ab62,#065632); }
.settings-siren i { position: absolute; top: 7px; left: 57px; width: 4px; height: 13px;
    border-radius: 4px; background: #f6ad23; box-shadow: -23px 7px #f6ad23, 23px 7px #f6ad23; }
.settings-monitor { display: grid; place-items: center; }
.settings-monitor::before { content: ""; position: absolute; inset: 9px 8px 20px;
    border: 6px solid #128347; border-bottom-width: 10px; border-radius: 9px; background: #e2f9e5; }
.settings-monitor::after { content: ""; position: absolute; width: 46px; height: 12px;
    bottom: 8px; border-radius: 4px; background: #127b43; }
.settings-monitor .settings-symbol { position: relative; font-size: 42px; margin-bottom: 12px; }
@media(min-width: 769px) {
    .settings-art { margin-right: 15px; }
}
@media(max-width: 640px) {
    .settings-art { display: none; }
}
.st-key-settings_page label p { font-weight: 650; color: #102336; }
.st-key-settings_operation [data-testid="stAlert"] { border-radius: 10px; }
.st-key-settings_page [data-testid="stFormSubmitButton"] button {
    min-height: 54px; border-radius: 12px; background: linear-gradient(110deg, #10a94c, #008143);
    color: white; border: none;
}
.st-key-settings_page [data-testid="stFormSubmitButton"] button p { font-size: 1.05rem; font-weight: 750; }
</style>
""")

apply_admin_appearance()


def settings_art(kind):
    artwork = {
        "vat": "<strong>VAT</strong><b>%</b>",
        "siren": "<i></i>",
        "monitor": '<span class="settings-symbol">settings</span>',
    }
    st.html(f'<div class="settings-art" aria-hidden="true"><div class="settings-object settings-{kind}">{artwork[kind]}</div></div>')


with st.container(key="settings_page"):
    st.html('<div class="settings-header"><span class="settings-symbol" aria-hidden="true">settings</span><div><h1>Cấu hình &amp; thông số hệ thống</h1><p>Điều chỉnh VAT mặc định, ngưỡng cảnh báo tiêu thụ và chế độ vận hành.</p></div></div>')
    with st.form("system_settings_form"):
        with st.container(border=True, key="settings_tariff"):
            illustration, content = st.columns([1, 5], gap="medium", vertical_alignment="center")
            with illustration:
                settings_art("vat")
            with content:
                st.html('<div class="settings-section green"><span class="settings-symbol" aria-hidden="true">bolt</span><h2>Cấu hình thuế tiền điện &amp; phiên bản mô hình</h2></div>')
                st.caption("Nhập VAT dưới dạng thập phân, ví dụ 0.08 = 8%. Mã phiên bản là nhãn quản lý của pipeline đang dùng.")
                vat_column, model_column = st.columns(2, gap="small")
                with vat_column:
                    vat = st.number_input("Thuế suất VAT mặc định", min_value=0.0, max_value=0.2,
                                          value=float(settings.get("evn_vat_rate", .08)), step=.01, format="%.2f", key="settings_vat")
                with model_column:
                    version = st.text_input("Mã phiên bản mô hình AI", value=settings.get("model_version", "XGBoost-v2.1"), key="settings_version")
        with st.container(border=True, key="settings_alerts"):
            illustration, content = st.columns([1, 5], gap="medium", vertical_alignment="center")
            with illustration:
                settings_art("siren")
            with content:
                st.html('<div class="settings-section blue"><span class="settings-symbol" aria-hidden="true">notifications</span><h2>Ngưỡng cảnh báo bất thường</h2></div>')
                night_column, surge_column = st.columns(2, gap="small")
                with night_column:
                    night = st.number_input("Tiêu thụ cao ban đêm (Wh / 10 phút)", min_value=100.0, max_value=1000.0,
                                            value=float(settings.get("anomaly_night_threshold", 250)), step=10.0, format="%.2f",
                                            help="Áp dụng trong khung giờ 00:00–05:59.", key="settings_night")
                with surge_column:
                    surge = st.number_input("Mức tiêu thụ cao (Wh / 10 phút)", min_value=300.0, max_value=1500.0,
                                            value=float(settings.get("anomaly_surge_threshold", 600)), step=20.0, format="%.2f",
                                            help="Ngưỡng tiêu thụ theo chu kỳ, không phải thông số chịu tải của đường dây.", key="settings_surge")
                st.caption("Các ngưỡng này áp dụng cho trang Phân tích bất thường và trạng thái của dự đoán mới sau khi lưu.")
        with st.container(border=True, key="settings_operation"):
            illustration, content = st.columns([1, 5], gap="medium", vertical_alignment="center")
            with illustration:
                settings_art("monitor")
            with content:
                st.html('<div class="settings-section purple"><span class="settings-symbol" aria-hidden="true">tune</span><h2>Vận hành hệ thống</h2></div>')
                maintenance = st.toggle("Bật chế độ bảo trì hệ thống", value=settings.get("maintenance_mode", "false").lower()=="true", key="settings_maintenance")
                st.info("Khi bật bảo trì, trang Dự đoán điện năng và Phân tích bất thường sẽ tạm dừng. Trang Cài đặt vẫn truy cập được để tắt bảo trì.", icon=":material/info:")
        if st.form_submit_button("Lưu cấu hình hệ thống", type="primary", icon=":material/save:", width="stretch"):
            if not version.strip():
                st.error("Vui lòng nhập mã phiên bản mô hình.")
            elif surge < night:
                st.error("Ngưỡng tiêu thụ cao cần lớn hơn hoặc bằng ngưỡng ban đêm.")
            else:
                values = {"evn_vat_rate": str(vat), "model_version": version.strip(),
                          "anomaly_night_threshold": str(night), "anomaly_surge_threshold": str(surge),
                          "maintenance_mode": "true" if maintenance else "false"}
                try:
                    db.update_settings(values, admin["username"])
                    st.success("Đã lưu cấu hình. Các trang sử dụng cấu hình mới khi được mở hoặc chạy lại.")
                except (sqlite3.Error, ValueError) as error:
                    st.error(f"Chưa lưu được cấu hình: {error}")
