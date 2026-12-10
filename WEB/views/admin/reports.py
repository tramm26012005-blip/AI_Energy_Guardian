import pandas as pd
import streamlit as st

from src import admin_services as services
from src.admin_ui import admin_page, date_filter, delta_text, export_frame

admin_page("Báo cáo thống kê", show_title=False)
st.html("""
<style>
[data-testid="stMainBlockContainer"]:has(.st-key-reports_title) {
    margin-top: 0 !important; max-width: 1680px !important;
    padding: .8rem clamp(1rem, 2vw, 2rem) 1.5rem !important;
}
[data-testid="stAppViewContainer"]:has(.st-key-reports_title) { background: #eff5fc !important; }
.st-key-reports_title h1 { color: #101e30; font-size: clamp(1.6rem, 2.5vw, 2.4rem); padding: 0; }
.st-key-reports_chart, .st-key-reports_table, .st-key-reports_errors {
    background: #fff; border: 1px solid #dfeaf3 !important; border-radius: 15px !important;
    padding: 12px 16px !important; box-shadow: 0 2px 5px #152d4510;
}
.st-key-reports_new_users, .st-key-reports_predictions, .st-key-reports_alerts {
    border: 1px solid #d7e9e3 !important; border-radius: 17px !important;
    padding: 12px !important; box-shadow: 0 3px 8px #163b2810;
}
.st-key-reports_new_users, .st-key-reports_predictions { background: linear-gradient(135deg, #fff, #effdf4); }
.st-key-reports_alerts { background: linear-gradient(130deg, #fffef9, #fff7d7); border-color: #f2e8bf !important; }
.report-kpi { display: flex; align-items: flex-start; gap: 12px; min-height: 64px; text-align: left; }
.report-kpi-icon {
    display: grid; place-items: center; flex: 0 0 44px; height: 44px; border-radius: 50%;
    font: 26px "Material Symbols Rounded"; font-feature-settings: "liga";
    color: #117045; background: #d7efdf;
}
.st-key-reports_alerts .report-kpi-icon { color: #995509; background: #ffe8bd; }
.report-kpi-label { font-size: 1.1rem; font-weight: 750; color: #142538; }
.report-kpi strong { display: block; font-size: clamp(21px, 2vw, 30px); line-height: 1.35; color: #074d11; }
.report-kpi small { color: #087529; font-size: .77rem; }
.st-key-reports_alerts .report-kpi strong { color: #111; }
.st-key-reports_alerts .report-kpi small { color: #a65d0a; }
</style>
""")
with st.container(key="reports_title"):
    st.title(":material/bar_chart: Báo cáo thống kê", anchor=False)

start, end = date_filter("reports")
current, previous, delta = services.period_comparison(start, end)
frame = services.predictions_frame(start, end)
metrics = services.reconciliation_metrics(frame)

cards = [
    ("new_users", "Tài khoản mới", "group_add"),
    ("predictions", "Tổng số dự đoán", "bolt"),
    ("alerts", "Cảnh báo phát sinh", "notifications"),
]
for column, (key, label, icon) in zip(st.columns(3, gap="small"), cards):
    with column.container(border=True, key=f"reports_{key}", gap="xsmall"):
        st.html(f"""
        <div class="report-kpi">
            <span class="report-kpi-icon" aria-hidden="true">{icon}</span>
            <div>
                <div class="report-kpi-label">{label}</div>
                <strong>{current[key]:,}</strong>
                <small>{delta_text(delta[key])}</small>
            </div>
        </div>
        """)

if not frame.empty:
    days = pd.date_range(start, end, freq="D")
    day_counts = pd.to_datetime(frame.timestamp).dt.normalize().value_counts()
    daily = day_counts.reindex(days, fill_value=0).rename("predictions").rename_axis("day").reset_index()
    with st.container(border=True, key="reports_chart", gap="small"):
        heading, controls = st.columns([3, 1])
        heading.subheader(":material/bar_chart: Lượt dự đoán theo ngày", anchor=False)
        chart_type = controls.segmented_control("Kiểu biểu đồ", ["Cột", "Đường"], default="Cột",
                                                label_visibility="collapsed")
        chart = st.line_chart if chart_type == "Đường" else st.bar_chart
        chart(daily, x="day", y="predictions", x_label="Ngày", y_label="Số lượt dự đoán",
              color="#246bfa", height=225, alt="Số lượt dự đoán theo ngày trong khoảng đã chọn")
    by_user = frame.groupby("username").agg(predictions=("id", "count")).reset_index()
    with st.container(border=True, key="reports_table", gap="small"):
        st.dataframe(by_user, hide_index=True, width="stretch", alt="Số lượt dự đoán theo người dùng",
                     column_config={"username": "Người dùng", "predictions": "Lượt dự đoán"})
        with st.container(horizontal=True, gap="small"):
            export_frame(daily, "Tải báo cáo theo ngày", "bao_cao_ngay.csv", "daily_report")
            export_frame(by_user, "Tải báo cáo người dùng", "bao_cao_nguoi_dung.csv", "user_report")
else:
    st.info("Không có lượt dự đoán trong khoảng đã chọn.")

with st.container(border=True, key="reports_errors", gap="small"):
    st.subheader(":material/warning: Sai số trên các lượt đã đối soát", anchor=False)
    st.write(f"Số lượt đã xác nhận chu kỳ và nguồn đo **{metrics['samples']}**")
    if metrics["samples"]:
        for column, key, label in zip(st.columns(3), ["mae", "rmse", "r2"],
                                      ["MAE (Wh / 10 phút)", "RMSE (Wh / 10 phút)", "R²"]):
            value = metrics[key]
            column.metric(label, f"{value:.4f}" if value is not None else "Chưa đủ dữ liệu")
    else:
        st.info("Chưa có số đo thực tế được đối soát để tính sai số.")
    summary = pd.DataFrame([dict(period="current", **current), dict(period="previous", **previous)])
    with st.container(horizontal=True, gap="small"):
        if st.button("Cập nhật số liệu", icon=":material/refresh:"):
            st.rerun()
        export_frame(summary, "Tải bảng so sánh kỳ", "so_sanh_ky.csv", "period_report")
    st.caption("Số lượt dự đoán thống kê theo sự kiện. Sai số chỉ dùng các lượt đã đối soát.")
