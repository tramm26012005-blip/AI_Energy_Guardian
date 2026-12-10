"""Household source data and a separate library of uploaded data files."""
from pathlib import Path
from html import escape
from io import BytesIO
import hashlib
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from src.admin_appearance import apply_admin_appearance
from src.admin_services import require_admin
from src.dataset_stats import DATA_PATH, get_dataset_stats
from src.security_utils import sanitize_csv_frame
import src.database as db

account=st.session_state.get('user') or {}
try:
    require_admin(account.get('username',''))
except PermissionError as error:
    st.error(str(error))
    st.stop()
apply_admin_appearance()
st.html('<style>'+(Path(__file__).resolve().parents[2]/'assets/data_reference.css').read_text(encoding='utf-8')+'</style>')
LIBRARY=Path(__file__).resolve().parents[2]/'database'/'uploads'

def heading(icon,text):
    st.html(f'<div class="data-heading"><span class="data-symbol">{icon}</span><h2>{escape(text)}</h2></div>')

@st.cache_data(max_entries=20,show_spinner=False)
def read_file(path,modified):
    path=Path(path)
    return pd.read_excel(path) if path.suffix.lower()=='.xlsx' else pd.read_csv(path,sep=None,engine='python',na_values=['?'])

@st.dialog('Xem dữ liệu')
def preview(path):
    st.write(path.name)
    try:
        if path==DATA_PATH:
            frame=pd.read_csv(path,sep=';',nrows=100,na_values=['?'])
        else:
            frame=read_file(str(path),path.stat().st_mtime_ns).head(100)
        st.dataframe(frame,hide_index=True,width='stretch',alt='Một trăm dòng đầu của tệp dữ liệu đã chọn')
        st.caption('Hiển thị tối đa 100 dòng đầu.')
    except (OSError,ValueError,ImportError) as error:
        st.error(str(error))

@st.dialog('Xóa tệp dữ liệu')
def delete_file(path):
    st.write(f'Xóa tệp {path.name}?')
    st.caption('Tệp bị xóa không thể khôi phục từ ứng dụng.')
    if st.button('Xác nhận xóa',type='primary'):
        require_admin(account['username'])
        if path.resolve().parent!=LIBRARY.resolve():
            st.error('Không thể xóa dữ liệu nguồn.')
            st.stop()
        path.unlink(missing_ok=True)
        db.log_action(account['username'],'DELETE_DATA_FILE',f'Xóa tệp {path.name}')
        st.rerun()

with st.container(key='data_reference'):
    title,notifications,profile=st.columns([6,.55,1.4],vertical_alignment='center')
    title.html('<div class="data-title"><span class="data-symbol">database</span><div><h1>Quản lý dữ liệu điện hộ gia đình</h1><p>Xem, kiểm tra và quản lý các tệp dữ liệu phục vụ huấn luyện và dự đoán tiêu thụ điện.</p></div></div>')
    with notifications.popover('',icon=':material/notifications:'):
        st.page_link('views/admin/alerts.py',label='Quản lý cảnh báo',icon=':material/notifications:')
    with profile.popover('Quản trị viên',icon=':material/account_circle:',width='stretch'):
        st.write(account.get('full_name') or account['username'])
    try:
        stats=get_dataset_stats()
    except (OSError,ValueError,pd.errors.ParserError) as error:
        st.error(f'Không thể đọc dữ liệu: {error}')
        st.stop()
    files=[dict(path=DATA_PATH,rows=stats['rows'],missing=stats['missing_rows'],note='Dữ liệu nguồn · chỉ đọc',source=True)]
    if LIBRARY.exists():
        for path in sorted(LIBRARY.iterdir()):
            if path.is_file() and path.suffix.lower() in ('.csv','.xlsx'):
                try:
                    frame=read_file(str(path),path.stat().st_mtime_ns)
                    files.append(dict(path=path,rows=len(frame),missing=int(frame.isna().any(axis=1).sum()),note='Tệp tải lên · chưa đưa vào mô hình',source=False))
                except (OSError,ValueError,ImportError) as error:
                    files.append(dict(path=path,rows=0,missing=0,note=f'Không đọc được: {error}',source=False,error=True))
    # Counts concern the reference dataset; uploaded files may overlap it.
    total=stats['rows']
    missing=stats['missing_rows']
    cards=[('database','Tổng bản ghi dữ liệu',f'{total:,}','green'),('description','Số tệp dữ liệu',str(len(files)),'blue'),('stacks','Dòng đủ 7 số đo',f'{total-missing:,} <small>({(total-missing)/total:.1%})</small>','amber'),('warning','Dòng thiếu số đo',f'{missing:,} <small>({missing/total:.1%})</small>','red')]
    for col,(icon,label,value,color) in zip(st.columns(4,gap='small'),cards):
        col.html(f'<div class="data-kpi {color}"><span class="data-symbol">{icon}</span><div><label>{label}</label><strong>{value}</strong></div></div>')

    with st.container(border=True,key='data_files'):
        title,search,filters,upload=st.columns([3.3,2.5,.85,1.3],vertical_alignment='center')
        with title:
            heading('folder_open','Danh sách tệp dữ liệu')
        query=search.text_input('Tìm theo tên tệp',placeholder='Tìm theo tên tệp...',icon=':material/search:',label_visibility='collapsed',key='data_search')
        with filters.popover('Lọc',icon=':material/filter_alt:',width='stretch'):
            status=st.selectbox('Trạng thái',['Tất cả','Đủ số đo','Thiếu dữ liệu','Không đọc được'],key='data_status_filter')
        with upload.popover('Tải lên dữ liệu',icon=':material/add:',width='stretch'):
            uploaded=st.file_uploader('Chọn tệp CSV hoặc Excel',type=['csv','xlsx'],max_upload_size=30)
            st.caption('Tệp được lưu vào thư viện riêng; không tự thay dữ liệu nguồn hoặc huấn luyện mô hình.')
            if st.button('Lưu tệp',disabled=uploaded is None,key='data_save_upload'):
                try:
                    content=uploaded.getvalue()
                    frame=pd.read_excel(BytesIO(content)) if uploaded.name.lower().endswith('.xlsx') else pd.read_csv(BytesIO(content),sep=None,engine='python',na_values=['?'])
                    if frame.empty:
                        raise ValueError('Tệp không có dữ liệu.')
                    LIBRARY.mkdir(parents=True,exist_ok=True)
                    name=Path(uploaded.name).name
                    target=LIBRARY/name
                    if target.exists():
                        target=LIBRARY/(Path(name).stem+'_'+hashlib.sha256(content).hexdigest()[:8]+Path(name).suffix)
                    if target.exists():
                        st.info('Tệp này đã có trong thư viện.')
                    else:
                        target.write_bytes(content)
                        db.log_action(account['username'],'UPLOAD_DATA_FILE',f'Tải lên {target.name}: {len(frame)} dòng')
                        st.rerun()
                except (OSError,ValueError,ImportError) as error:
                    st.error(f'Không thể lưu tệp: {error}')
        widths=[.35,2.6,.7,.8,.95,1.35,2.3,1.25]
        with st.container(key='data_table_head'):
            for col,label in zip(st.columns(widths,gap='small'),['#','Tên tệp','Định dạng','Kích thước','Số bản ghi','Trạng thái','Ghi chú','Thao tác']):
                col.markdown(f'**{label}**')
        shown=0
        for item in files:
            path=item['path']
            label='Không đọc được' if item.get('error') else 'Thiếu dữ liệu' if item['missing'] else 'Đủ số đo'
            if query.casefold() not in path.name.casefold() or status not in ('Tất cả',label):
                continue
            shown+=1
            with st.container(key=f'data_file_{shown}'):
                cols=st.columns(widths,gap='small',vertical_alignment='center')
                for col,value in zip(cols[:5],[shown,path.name,path.suffix[1:].upper(),f'{path.stat().st_size/1024**2:.2f} MB',f"{item['rows']:,}"]):
                    col.write(str(value))
                kind='warning' if item['missing'] or item.get('error') else 'valid'
                cols[5].html(f'<span class="data-badge {kind}">{label}</span>')
                cols[6].caption(item['note'])
                with cols[7]:
                    view,download,delete=st.columns(3,gap=None)
                    if view.button('',icon=':material/visibility:',key=f'data_view_{shown}',help='Xem 100 dòng đầu'):
                        preview(path)
                    download.download_button('',data=lambda p=path:p.read_bytes(),file_name=path.name,icon=':material/download:',key=f'data_download_{shown}',help='Tải xuống tệp')
                    if delete.button('',icon=':material/delete:',key=f'data_delete_{shown}',disabled=item['source'],help='Dữ liệu nguồn được bảo vệ' if item['source'] else 'Xóa tệp'):
                        delete_file(path)
        if not shown:
            st.info('Không có tệp phù hợp với bộ lọc.')
        st.caption('Các chỉ số dòng phía trên tính trên dữ liệu nguồn. “Đủ số đo” là dòng không thiếu 7 phép đo, chưa xác nhận mọi quy tắc hợp lệ.')

    left,right=st.columns([1.7,1],gap='small')
    with left.container(border=True,key='data_chart'):
        title,period=st.columns([3,1],vertical_alignment='center')
        with title:
            heading('bar_chart','Thống kê dữ liệu theo thời gian')
        days=period.selectbox('Khoảng thời gian',[7,30,90],format_func=lambda v:f'{v} ngày cuối dữ liệu',label_visibility='collapsed',key='data_chart_days')
        st.caption('Số phút có công suất hợp lệ theo ngày trong dữ liệu nguồn; ngày thiếu số đo không được bù.')
        daily=stats['daily'].sort_index()
        dates=pd.date_range(daily.index.min(),daily.index.max(),freq='D')
        counts=daily['count'].reindex(dates,fill_value=0).tail(days)
        fig=go.Figure(go.Scatter(x=counts.index,y=counts.values,mode='lines+markers',line=dict(color='#078823',width=3),marker=dict(size=8,color='white',line=dict(color='#078823',width=3)),fill='tozeroy',fillcolor='rgba(70,203,84,.20)',hovertemplate='%{x|%d/%m/%Y}<br>%{y:,} phút<extra></extra>'))
        fig.update_layout(height=245,margin=dict(l=10,r=14,t=20,b=10),paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font=dict(color='#111827',family='Segoe UI'),xaxis=dict(tickformat='%d/%m',showgrid=False),yaxis=dict(title='Phút có dữ liệu',rangemode='tozero',gridcolor='#e8eef0'))
        st.plotly_chart(fig,width='stretch',config={'displayModeBar':False},alt='Số phút có công suất hợp lệ theo ngày trong dữ liệu nguồn')
    with right.container(border=True,key='data_summary'):
        heading('pie_chart','Tổng hợp dữ liệu')
        maximum,minimum=counts.idxmax(),counts.idxmin()
        summary=[('database','Tổng số bản ghi nguồn',f'{total:,}'),('calendar_month','Trung bình mỗi ngày',f'{counts.mean():,.0f} phút'),('trending_up','Cao nhất',f'{counts.max():,} ({maximum:%d/%m})'),('trending_down','Thấp nhất',f'{counts.min():,} ({minimum:%d/%m})')]
        st.html('<div class="data-summary">'+''.join(f'<div><span class="data-symbol">{icon}</span><label>{label}</label><strong>{value}</strong></div>' for icon,label,value in summary)+'</div>')
        st.caption(f'Trung bình, cao nhất và thấp nhất tính trên {days} ngày cuối dữ liệu nguồn.')
    with st.expander('Thông tin cột đo lường và tải tổng hợp theo ngày'):
        st.dataframe(pd.DataFrame({'Cột đo':stats['numeric_columns'],'Đơn vị':['kW','kVAr','V','A','Wh/phút','Wh/phút','Wh/phút']}),hide_index=True,width='stretch')
        st.write(f"Phạm vi dữ liệu: {stats['start']} – {stats['end']}")
        st.download_button('Tải dữ liệu ngày (CSV)',sanitize_csv_frame(stats['daily']).to_csv(index_label='Ngày').encode('utf-8-sig'),'dien_nang_theo_ngay.csv','text/csv',key='dataset_download')
