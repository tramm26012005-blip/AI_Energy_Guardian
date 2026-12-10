from datetime import datetime,timedelta
import json
import streamlit as st
from src import admin_services as services
from src.admin_ui import admin_page,date_filter,export_frame

actor = admin_page("Lịch sử dự đoán toàn hệ thống", show_title=False)
st.html("""
<style>
[data-testid="stMainBlockContainer"]:has(.st-key-admin_history_header) {
    margin-top: 0 !important; max-width: 1680px !important;
    padding: .85rem clamp(1rem, 2vw, 2rem) 1.5rem !important;
}
[data-testid="stAppViewContainer"]:has(.st-key-admin_history_header) { background: #f1f6fb !important; }
.st-key-admin_history_header h1 { color: #101e30; font-size: clamp(1.6rem, 2.5vw, 2.35rem); padding: 0; }
.st-key-admin_history_count {
    padding: 8px 16px !important; border: 1px solid #d7eadc !important;
    background: linear-gradient(105deg, #e3f3e7, #f4f9f4); border-radius: 12px !important;
}
.st-key-admin_history_count [data-testid="stMetric"] { color: #12532d; }
.st-key-admin_history_table { border-radius: 12px; box-shadow: 0 2px 6px #173d5310; }
.st-key-admin_history_export button { color: #155a31; border-color: #77b88e; }
.st-key-admin_history_details [data-testid="stExpander"] {
    background: #f8fbff; border-radius: 10px; box-shadow: 0 2px 5px #173d5310;
}
</style>
""")
with st.container(key="admin_history_header"):
    st.title(":material/schedule: Lịch sử dự đoán toàn hệ thống", anchor=False)
start,end=date_filter('admin_history')
frame=services.predictions_frame(start,end)
users=['Tất cả']+sorted(frame.username.unique().tolist())
statuses=['Tất cả']+sorted(frame.anomaly_status.dropna().unique().tolist())
left,right=st.columns(2)
selected_user=left.selectbox('Người dùng',users)
selected_status=right.selectbox('Trạng thái dự đoán',statuses)
if selected_user!='Tất cả':
    frame=frame[frame.username.eq(selected_user)]
if selected_status!='Tất cả':
    frame=frame[frame.anomaly_status.eq(selected_status)]
with st.container(border=True, key="admin_history_count"):
    st.metric(":material/database: Lượt dự đoán trong bộ lọc", len(frame))
display=frame.drop(columns=['features_json'],errors='ignore')


def status_color(value):
    status = str(value).strip().casefold()
    if status == "bình thường":
        return "background-color: #def4e3; color: #15552d; font-weight: 700"
    if "nguy hiểm" in status or "bất thường" in status:
        return "background-color: #fde5e4; color: #962620; font-weight: 700"
    if "cảnh báo" in status:
        return "background-color: #fff1ce; color: #78510b; font-weight: 700"
    return ""


with st.container(key="admin_history_table"):
    if display.empty:
        st.info("Không có lượt dự đoán khớp bộ lọc hiện tại.")
    st.dataframe(display.style.map(status_color, subset=["anomaly_status"]),
                 hide_index=True, width="stretch", alt="Lịch sử dự đoán theo bộ lọc")
with st.container(key="admin_history_export"):
    export_frame(display,'Tải lịch sử theo bộ lọc (CSV)','lich_su_du_doan.csv','history_export')
st.info('Các giá trị actual_wh cũ không tự được coi là đối soát. Chỉ số đo có kỳ đo và nguồn xác nhận mới được dùng tính sai số.',
        icon=":material/info:")
if not frame.empty:
    with st.container(key="admin_history_details"):
        selected=st.selectbox('Xem chi tiết lượt dự đoán',frame.id.tolist())
        record=frame.loc[frame.id.eq(selected)].iloc[0]
        with st.expander('Đặc trưng và thông tin đã lưu'):
            st.json(json.loads(record.features_json or '{}'))
        with st.expander('Đối soát với số đo thực tế',expanded=False):
            st.warning('Chỉ nhập điện năng thực tế đúng chu kỳ dự đoán 10 phút. Đơn vị Wh. Không dùng tổng ngày hoặc công suất W.')
            with st.form('reconcile_form'):
                actual=st.number_input('Điện năng thực tế (Wh / 10 phút)',min_value=0.0,step=1.0)
                day=st.date_input('Ngày bắt đầu chu kỳ đo',value=datetime.fromisoformat(record.timestamp).date())
                hour=st.time_input('Giờ bắt đầu chu kỳ đo',value=datetime.fromisoformat(record.timestamp).time())
                source=st.text_input('Nguồn số đo (công tơ/tệp/thiết bị)')
                note=st.text_area('Căn cứ xác nhận số đo thuộc đúng chu kỳ dự đoán')
                if st.form_submit_button('Lưu đối soát',type='primary'):
                    try:
                        period=datetime.combine(day,hour)
                        services.reconcile_prediction(selected,actual,period,period+timedelta(minutes=10),source,note,actor)
                        st.success('Đã lưu đối soát. Dữ liệu được dùng trong báo cáo sai số.')
                        st.rerun()
                    except (ValueError,PermissionError) as error:
                        st.error(str(error))
