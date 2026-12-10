"""Forecast with a trained household model using only prior complete source intervals."""
import pandas as pd
import streamlit as st
from src import database as db
from src import model_registry as registry
from src.dataset_stats import get_anomaly_dataset


def render_household_prediction():
    st.title('Dự đoán từ dữ liệu điện hộ gia đình')
    versions=registry.list_versions()
    active=next((row for row in versions if row['domain']=='household' and row['active']),None)
    if not active:
        st.info('Quản trị viên cần huấn luyện và kích hoạt một phiên bản Household trước khi sử dụng.')
        return
    st.caption(f"Phiên bản đang dùng: {active['id']} · Wh / 10 phút")
    periods=get_anomaly_dataset()
    next_period=periods.index.max()+pd.Timedelta(minutes=10)
    expanded=periods.reindex(periods.index.union(pd.DatetimeIndex([next_period])))
    candidates=registry.household_features(expanded,require_target=False)
    if candidates.empty:
        st.warning('Không đủ các chu kỳ liên tục để tạo đặc trưng quá khứ.')
        return
    st.info('Dữ liệu nguồn là lưu trữ 2006–2010. Kết quả này không phải dự báo thời gian thực của nhà bạn hôm nay. Chưa có kết nối công tơ trực tiếp.')
    choices=candidates.index[-1000:]
    target=st.selectbox('Chu kỳ đích (10 phút)',choices,index=len(choices)-1,format_func=lambda value:value.strftime('%d/%m/%Y %H:%M'))
    sample=candidates.loc[target]
    with st.expander('Đầu vào được lấy tự động từ lịch sử trước chu kỳ đích'):
        st.dataframe(sample[registry.FEATURES].rename('Giá trị'),width='stretch')
    if st.button('Dự đoán và lưu vào lịch sử',type='primary',key='household_predict'):
        predicted=registry.predict_household(active['id'],sample)
        settings=db.get_all_settings()
        status='Bình thường'
        if predicted>=float(settings.get('anomaly_surge_threshold',600)):
            status='Bất thường: Tiêu thụ cao'
        elif target.hour<6 and predicted>=float(settings.get('anomaly_night_threshold',250)):
            status='Cảnh báo: Tiêu thụ cao ban đêm'
        account=st.session_state.get('user') or {}
        metadata={key:float(sample[key]) for key in registry.FEATURES}
        metadata.update(horizon_minutes=10,target_period=str(target),model_version=active['id'],domain='household')
        identifier=db.save_prediction(account['username'],target.hour,0,predicted,actual_wh=None,anomaly_status=status,features=metadata)
        st.metric('Điện năng dự đoán',f'{predicted:.2f} Wh / 10 phút')
        st.success(f'Đã lưu lượt #{identifier}. {status}')
        if pd.notna(sample.target):
            st.caption(f'Số đo trong nguồn lưu trữ: {sample.target:.2f} Wh. Chưa tự đối soát; quản trị viên phải xác nhận kỳ và nguồn đo.')
