from datetime import date, timedelta
import streamlit as st
from src.admin_appearance import apply_admin_appearance
from src import admin_services as services
from src.security_utils import sanitize_csv_frame


def admin_page(title, *, show_title=True):
    account=st.session_state.get('user') or {}
    if account.get('role')!='admin':
        st.error('Chỉ quản trị viên được truy cập trang này.')
        st.stop()
    try:
        services.require_admin(account.get('username',''))
    except PermissionError as error:
        st.error(str(error))
        st.stop()
    services.init_admin_schema()
    apply_admin_appearance()
    if show_title:
        st.title(title)
    return account['username']


def date_filter(key):
    today=date.today()
    choice=st.selectbox('Khoảng thời gian',['7 ngày gần nhất','30 ngày gần nhất','Tùy chọn'],key=key+'_period')
    if choice=='Tùy chọn':
        selected=st.date_input('Từ ngày – đến ngày',(today-timedelta(days=6),today),key=key+'_dates')
        if len(selected)!=2:
            st.info('Chọn đủ ngày bắt đầu và ngày kết thúc.')
            st.stop()
        start,end=selected
    else:
        start,end=today-timedelta(days=6 if choice.startswith('7') else 29),today
    if start>end:
        st.error('Ngày bắt đầu phải trước ngày kết thúc.')
        st.stop()
    st.caption(f'Các bản ghi từ {start:%d/%m/%Y} đến {end:%d/%m/%Y}, bao gồm cả ngày kết thúc.')
    return start,end


def export_frame(frame,label,filename,key):
    safe_frame = sanitize_csv_frame(frame)
    st.download_button(label,safe_frame.to_csv(index=False).encode('utf-8-sig'),filename,'text/csv',key=key)


def delta_text(value):
    return f'{value:+.1f}% so với kỳ trước' if value is not None else 'Kỳ trước bằng 0; không tính %'
