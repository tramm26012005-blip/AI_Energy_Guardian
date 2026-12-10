import streamlit as st

from src import admin_services as services
from src.admin_ui import admin_page, date_filter, export_frame

admin_page("Giám sát hệ thống", show_title=False)
st.html("""
<style>
[data-testid="stMainBlockContainer"]:has(.st-key-health_heading) {
    margin-top: 0 !important; max-width: 1680px !important;
    padding: .85rem clamp(1rem, 2vw, 2rem) 1.5rem !important;
}
[data-testid="stAppViewContainer"]:has(.st-key-health_heading) {
    background: radial-gradient(ellipse at 95% 0%, #d7eee1, transparent 34%), #f4f6f9 !important;
}
.st-key-health_heading h1 { color: #192b3d; font-size: clamp(1.65rem, 2.6vw, 2.4rem); padding: 0; }
.st-key-health_refresh button { background: #118448; border-color: #118448; color: white; }
.st-key-health_summary, .st-key-health_log {
    border-radius: 13px !important; padding: 10px 16px !important;
    box-shadow: 0 2px 6px #153e2710;
}
.health-kpi {
    display: flex; align-items: center; gap: clamp(10px, 1.2vw, 18px); min-height: 100px;
    height: 100%; box-sizing: border-box; padding: 12px 16px;
    border: 1px solid var(--edge); border-radius: 22px;
    background: linear-gradient(120deg, #fff, var(--surface)); box-shadow: 0 3px 7px #143b2510;
}
.health-kpi.database_ok { --surface: #e1fae7; --edge: #bee9cd; --badge: #d0f2d6; --ink: #08752e; }
.health-kpi.dataset_ok { --surface: #e3f2fc; --edge: #bcdffc; --badge: #d4eafb; --ink: #006dcd; }
.health-kpi.model_ok { --surface: #fff6df; --edge: #f4dfad; --badge: #ffefc5; --ink: #a86300; }
.health-kpi.review { --surface: #ffe6eb; --edge: #fac8d3; --badge: #ffd7df; --ink: #b91e3d; }
.health-kpi-icon {
    display: grid; place-items: center; flex: 0 0 clamp(38px, 4vw, 66px);
    aspect-ratio: 1; border-radius: 50%; background: var(--badge); color: var(--ink);
    font: clamp(24px, 2.4vw, 39px) "Material Symbols Rounded"; font-feature-settings: "liga";
}
.health-kpi-label { font-size: .9rem; font-weight: 750; color: #111d30; }
.health-kpi strong { display: block; font-size: clamp(21px, 2vw, 32px); line-height: 1.2; color: #101c2c; }
.health-kpi.review strong { color: var(--ink); }
.st-key-health_summary { background: linear-gradient(100deg, #fafcfd, #eaf6ef); }
.st-key-health_log { background: white; }
.st-key-health_export button { border-color: #65a982; color: #155b32; }
</style>
""")
with st.container(key="health_heading"):
    st.title(":material/monitor_heart: Giám sát hệ thống", anchor=False)

start, end = date_filter("health")
with st.container(key="health_refresh", gap="small"):
    force_check = st.button("Kiểm tra ngay", type="primary", icon=":material/refresh:")
    services.collect_health(force=force_check)
    st.caption("Tỷ lệ bên dưới tính trên các lần kiểm tra đã ghi nhận trong khoảng đã chọn.")

frame = services.health_frame(start, end)
checks = [
    ("database_ok", "Database", "database"),
    ("dataset_ok", "Tệp dữ liệu nguồn", "description"),
    ("model_ok", "Checksum mô hình", "layers"),
]
if not frame.empty:
    latest = frame.iloc[0]
    for column, (key, label, icon) in zip(st.columns(3, gap="small"), checks):
        passed = bool(latest[key])
        tone = "pass" if passed else "review"
        status = "Đạt" if passed else "Cần kiểm tra"
        column.html(f"""
            <div class="health-kpi {key} {tone}">
                <span class="health-kpi-icon" aria-hidden="true">{icon if passed else "warning"}</span>
                <div><div class="health-kpi-label">{label}</div><strong>{status}</strong></div>
            </div>
        """)
    with st.container(border=True, key="health_summary"):
        checked, rate = st.columns([1, 1.25], vertical_alignment="center")
        checked.markdown(f":material/calendar_today: Lần kiểm tra mới nhất **{latest.checked_at}**")
        passed_rate = frame[[key for key, _, _ in checks]].all(axis=1).mean()
        rate.metric("Tỷ lệ lần kiểm tra đạt cả 3 điều kiện", f"{passed_rate:.1%}")
    st.caption(f":material/info: {len(frame)} mẫu trong khoảng đã chọn. Có thể chạy monitor_health.py độc lập để lấy mẫu định kỳ.")
else:
    st.info("Chưa có mẫu kiểm tra trong khoảng thời gian đã chọn.")

with st.container(border=True, key="health_log"):
    st.dataframe(frame, hide_index=True, width="stretch", alt="Lịch sử kiểm tra hệ thống")
with st.container(key="health_export"):
    export_frame(frame, "Tải lịch sử kiểm tra (CSV)", "kiem_tra_he_thong.csv", "health_export_csv")
