import streamlit as st

from src import admin_services as services
from src.admin_ui import admin_page, date_filter, export_frame

actor = admin_page("Quản lý cảnh báo", show_title=False)
st.html("""
<style>
[data-testid="stMainBlockContainer"]:has(.st-key-alerts_header) {
    margin-top: 0 !important; max-width: 1680px !important;
    padding: .75rem clamp(1rem, 2vw, 2rem) 1.5rem !important;
}
[data-testid="stAppViewContainer"]:has(.st-key-alerts_header) { background: #f1f6fb !important; }
.st-key-alerts_header h1 { color: #101e30; font-size: clamp(1.65rem, 3vw, 2.55rem); padding: 0; }
.st-key-alerts_header h1 span[data-testid="stIconMaterial"] {
    color: #136433; background: #dff3e6; border-radius: 12px; padding: 8px;
}
.st-key-alerts_filters label, .st-key-alerts_processing label { font-weight: 700; }
.st-key-alerts_list, .st-key-alerts_processing {
    background: #fff; border: 1px solid #e2edf4 !important; border-radius: 18px !important;
    padding: 14px 16px !important; box-shadow: 0 3px 9px #143d5210;
}
.st-key-alerts_processing [data-testid="stForm"] {
    background: #ecf8f1; border: 1px solid #d9eee2; border-radius: 13px;
}
.st-key-alerts_processing [data-testid="stFormSubmitButton"] button {
    background: #098c4a; border-color: #098c4a; color: white;
}
.st-key-alerts_list [data-testid="stDownloadButton"] button {
    background: #f2fbf5; border-color: #6cb78b; color: #155832;
}
</style>
""")
with st.container(key="alerts_header"):
    st.title(":material/notifications: Quản lý cảnh báo", anchor=False)

states = {"Mới": "new", "Đã đọc": "read", "Đã xử lý": "resolved"}
with st.container(key="alerts_filters", gap="small"):
    start, end = date_filter("alerts")
    left, right = st.columns(2, gap="medium")
    state = left.selectbox("Trạng thái xử lý", ["Tất cả", *states])
    severity = right.selectbox("Mức độ", ["Tất cả", "warning", "critical"])

frame = services.alerts_frame(start, end)
if state != "Tất cả":
    frame = frame[frame.state.eq(states[state])]
if severity != "Tất cả":
    frame = frame[frame.severity.eq(severity)]

with st.container(border=True, key="alerts_list"):
    st.subheader(":material/grid_view: Danh sách cảnh báo", anchor=False)
    if frame.empty:
        st.info("Không có cảnh báo phù hợp bộ lọc.")
    st.dataframe(frame, hide_index=True, width="stretch", alt="Danh sách cảnh báo theo bộ lọc")
    export_frame(frame, "Tải cảnh báo theo bộ lọc (CSV)", "canh_bao.csv", "alerts_export")

if not frame.empty:
    with st.container(border=True, key="alerts_processing"):
        selected = st.selectbox("Cảnh báo cần xử lý", frame.id.tolist())
        with st.form("alert_action"):
            status_column, note_column = st.columns([1, 1.75], gap="medium")
            action = status_column.selectbox("Chuyển trạng thái", ["Đã đọc", "Đã xử lý"])
            note = note_column.text_area("Ghi chú xử lý", height=90)
            if st.form_submit_button("Lưu trạng thái", type="primary", icon=":material/save:"):
                try:
                    services.set_alert_state(selected, states[action], note, actor)
                    st.rerun()
                except (ValueError, PermissionError) as error:
                    st.error(str(error))
