import pandas as pd
import streamlit as st

import src.database as db
from src.admin_ui import admin_page, export_frame

admin_page("Nhật ký kiểm toán", show_title=False)
st.html("""
<style>
[data-testid="stMainBlockContainer"]:has(.st-key-audit_heading) {
    margin-top: 0 !important; max-width: 1680px !important;
    padding: .9rem clamp(1rem, 2vw, 2rem) 1.5rem !important;
}
[data-testid="stAppViewContainer"]:has(.st-key-audit_heading) {
    background: radial-gradient(ellipse at 96% 0%, #ccebd7, transparent 31%), #f4f6fa !important;
}
.st-key-audit_heading h1 { color: #142335; font-size: clamp(1.55rem, 2.35vw, 2.25rem); padding: 0; }
.st-key-audit_filters, .st-key-audit_table {
    background: #fbfcfd; border: 1px solid #dce7eb !important; border-radius: 14px !important;
    padding: 12px 16px !important; box-shadow: 0 3px 8px #173b4010;
}
.st-key-audit_filters { background: #edf7f1; }
.audit-kpi {
    display: flex; align-items: center; gap: 16px; min-height: 100px; padding: 12px 16px;
    border: 1px solid var(--edge); border-radius: 22px; box-sizing: border-box;
    background: linear-gradient(120deg, #fff, var(--surface)); box-shadow: 0 3px 7px #143b2510;
}
.audit-kpi.total { --surface: #e1fae7; --edge: #bee9cd; --badge: #d0f2d6; --ink: #08752e; }
.audit-kpi.info { --surface: #e3f2fc; --edge: #bcdffc; --badge: #d4eafb; --ink: #006dcd; }
.audit-kpi.warning { --surface: #fff6df; --edge: #f4dfad; --badge: #ffefc5; --ink: #c77700; }
.audit-kpi.critical { --surface: #ffe6eb; --edge: #fac8d3; --badge: #ffd7df; --ink: #df2547; }
.audit-kpi-icon {
    display: grid; place-items: center; flex: 0 0 clamp(38px, 4vw, 66px);
    aspect-ratio: 1; border-radius: 50%; background: var(--badge); color: var(--ink);
    font: clamp(24px, 2.4vw, 39px) "Material Symbols Rounded"; font-feature-settings: "liga";
}
.audit-kpi-label { font-size: .9rem; font-weight: 750; color: #111d30; }
.audit-kpi strong { display: block; font-size: clamp(22px, 2vw, 32px); line-height: 1.2; color: #101c2c; }
.audit-kpi.total strong { color: #084e24; }
@media (max-width: 1250px) { .audit-kpi { gap: 9px; padding: 10px; } }
.st-key-audit_download button { color: #145e35; border-color: #74b68e; font-weight: 700; }
</style>
""")
with st.container(key="audit_heading", gap="small"):
    st.title(":material/assignment: Trung tâm nhật ký kiểm toán & giám sát an ninh", anchor=False)
    st.caption("Xem các sự kiện đã ghi nhận, gồm đăng nhập, kiểm tra toàn vẹn mô hình và thao tác quản trị.")

logs = db.get_audit_logs(limit=300)
if not logs:
    st.info("Chưa có bản ghi hoạt động nào.")
    st.stop()

frame = pd.DataFrame(logs)
severity_counts = frame["severity"].value_counts()
cards = [
    ("total", "Tổng số sự kiện", "database", len(frame)),
    ("info", "Sự kiện thông thường", "verified_user", severity_counts.get("INFO", 0)),
    ("warning", "Cảnh báo (WARNING)", "warning", severity_counts.get("WARNING", 0)),
    ("critical", "Báo động (CRITICAL)", "notifications_active", severity_counts.get("CRITICAL", 0)),
]
for column, (key, label, icon, value) in zip(st.columns(4, gap="small"), cards):
    column.html(f"""
        <div class="audit-kpi {key}">
            <span class="audit-kpi-icon" aria-hidden="true">{icon}</span>
            <div><div class="audit-kpi-label">{label}</div><strong>{value:,}</strong></div>
        </div>
    """)
st.caption("Chỉ số và bộ lọc áp dụng cho tối đa 300 bản ghi mới nhất.")

filtered = frame
with st.container(border=True, key="audit_filters"):
    filters = [
        ("severity", "Mức độ bảo mật"),
        ("action", "Loại hành động"),
        ("username", "Tài khoản"),
    ]
    for column, (key, label) in zip(st.columns(3, gap="medium"), filters):
        choices = [None, *frame[key].dropna().unique().tolist()]
        selected = column.selectbox(label, choices, format_func=lambda value: "Tất cả" if value is None else str(value),
                                    key=f"audit_filter_{key}")
        if selected is not None:
            filtered = filtered[filtered[key].eq(selected)]

st.subheader(f":material/list: Danh sách {len(filtered):,} bản ghi kiểm toán", anchor=False)
colors = {
    "INFO": "background-color: #dff2df; color: #15572c",
    "WARNING": "background-color: #fff1d6; color: #814905",
    "CRITICAL": "background-color: #fbe2e5; color: #90232b",
}
with st.container(border=True, key="audit_table"):
    if filtered.empty:
        st.info("Không có bản ghi khớp bộ lọc.")
    st.dataframe(
        filtered.style.map(lambda value: colors.get(value, ""), subset=["severity"]),
        column_order=[key for key in ["id", "timestamp", "severity", "username", "action", "details", "ip_address"] if key in filtered],
        hide_index=True, width="stretch", height=380, alt="Nhật ký kiểm toán theo bộ lọc",
    )

with st.container(key="audit_download"):
    export_frame(filtered, "Tải báo cáo kiểm toán an ninh (CSV)", "security_audit_report.csv", "audit_export_csv")
