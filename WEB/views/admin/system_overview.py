import json
from html import escape
from pathlib import Path
from datetime import date, timedelta
import plotly.graph_objects as go
import streamlit as st
from src import admin_services as services
from src import model_registry as registry
from src.admin_ui import admin_page,delta_text
from src.dataset_stats import get_dataset_stats

actor=admin_page('Xin chào, Quản trị viên 👋', show_title=False)
st.html('<style>' + (Path(__file__).resolve().parents[2] / 'assets/overview.css').read_text(encoding='utf-8') + '</style>')

def heading(icon, text):
    st.html(f'<div class="overview-heading"><span class="overview-symbol">{icon}</span>{escape(text)}</div>')

def table(data):
    if data.empty:
        st.html('<div class="overview-empty">Chưa có bản ghi trong khoảng thời gian này.</div>')
    else:
        st.html('<div class="overview-table">' + data.to_html(index=False, escape=True, border=0) + '</div>')

title, period, notifications, account = st.columns([5, 1.8, .65, 1.8], vertical_alignment='center')
with title:
    st.html('<div class="overview-welcome"><h1>Xin chào, Quản trị viên 👋</h1><p>Trung tâm quản trị hệ thống AI dự đoán tiêu thụ điện</p></div>')
with period:
    choice=st.selectbox('Khoảng thời gian',['7 ngày gần nhất','30 ngày gần nhất','Tùy chọn'],label_visibility='collapsed',key='overview_period')
today=date.today()
start,end=today-timedelta(days=6 if choice.startswith('7') else 29),today
if choice=='Tùy chọn':
    selected=st.date_input('Từ ngày – đến ngày',(start,end),key='overview_dates')
    if len(selected)!=2:
        st.info('Chọn đủ ngày bắt đầu và kết thúc.')
        st.stop()
    start,end=selected
    if start>end:
        st.error('Ngày bắt đầu phải trước ngày kết thúc.')
        st.stop()
with account:
    with st.popover('Quản trị viên',icon=':material/account_circle:',width='stretch'):
        st.write((st.session_state.get('user') or {}).get('full_name') or actor)
        st.page_link('views/admin/system_settings.py',label='Cấu hình hệ thống',icon=':material/settings:')
services.collect_health()
current,previous,delta=services.period_comparison(start,end)
stats=get_dataset_stats()
all_alerts=services.alerts_frame()
unread=all_alerts[all_alerts.state.eq('new')]
with notifications, st.popover('',icon=':material/notifications:',help=f'{len(unread)} cảnh báo chưa đọc'):
    if unread.empty:
        st.write('Không có cảnh báo mới.')
    else:
        st.dataframe(unread[['created_at','username','message']].head(10),hide_index=True,width='stretch')
    st.page_link('views/admin/alerts.py',label='Mở quản lý cảnh báo',icon=':material/notifications:')
health=services.health_frame(start,end)
latest=health.iloc[0] if not health.empty else None
healthy=latest is not None and bool(latest.database_ok and latest.dataset_ok and latest.model_ok)
cards=[
    ('group','Số tài khoản',f"{current['users']:,}",f"{current['new_users']} tài khoản mới trong kỳ",''),
    ('bolt','Lượt dự đoán',f"{current['predictions']:,}",delta_text(delta['predictions']),''),
    ('notifications','Cảnh báo bất thường',f"{current['alerts']:,}",delta_text(delta['alerts']),'amber'),
    ('database','Tổng bản ghi dữ liệu',f"{stats['rows']:,}",'Tập dữ liệu nguồn',''),
    ('memory','Trạng thái hệ thống','● Đang hoạt động' if healthy else '● Cần kiểm tra' if latest is not None else 'Chưa có mẫu','Theo lần kiểm tra mới nhất trong kỳ','status' if healthy else 'status review'),
]
for column,(icon,label,value,detail,kind) in zip(st.columns(5,gap='small'),cards):
    with column:
        st.html(f'<div class="overview-kpi {kind}"><span class="overview-symbol">{icon}</span><div><label>{escape(label)}</label><strong>{escape(value)}</strong><small>{escape(detail)}</small></div></div>')

left,right=st.columns([1.65,1],gap='small')
with left.container(border=True, key="overview_energy", height="stretch"):
    heading('trending_up','Điện năng đã đối soát theo thời gian')
    frame=services.predictions_frame(start,end)
    paired=frame.dropna(subset=['verified_actual_wh'])
    if paired.empty:
        st.info('Chưa có lượt đối soát trong kỳ. Mở Lịch sử dự đoán để xác nhận số đo thực tế.')
    else:
        # Show each event, not a sum that would double-count repeated predictions of one interval.
        plot=paired.sort_values('period_start')
        figure=go.Figure()
        for label,column,color in [('Dự đoán','predicted_wh','#008cce'),('Thực tế','verified_actual_wh','#0bb887')]:
            figure.add_scatter(x=plot.period_start,y=plot[column],name=label,mode='lines+markers',line=dict(color=color,width=3),marker=dict(size=7),fill='tozeroy' if label=='Dự đoán' else None,fillcolor='rgba(0,160,230,.09)')
        figure.update_layout(height=215,paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',yaxis_title='Wh / 10 phút',font=dict(family='Segoe UI',size=12),margin=dict(l=8,r=8,t=12,b=8))
        st.plotly_chart(figure,width='stretch')
with right.container(border=True, key="overview_models", height="stretch"):
    heading('bar_chart','Đánh giá mô hình trên dữ liệu nguồn')
    active=next((row for row in registry.list_versions() if row['domain']=='household' and row['active']),None)
    if active:
        metadata=json.loads(active['metadata_json'])
        values=metadata['evaluation']
        st.caption(f"{active['id']} · kiểm thử theo thời gian · Wh / 10 phút")
        scores=[values['mae'],values['rmse'],values['r2']]
        labels=['MAE (Wh / 10 phút)','RMSE (Wh / 10 phút)','R²']
    else:
        baseline=stats['metrics'].iloc[0]
        st.caption('Kỳ trước (1 phút), phương pháp cơ sở; không phải XGBoost.')
        scores=[baseline['MAE (Wh/phút)'],baseline['RMSE (Wh/phút)'],baseline['R²']]
        labels=['MAE (Wh/phút)','RMSE (Wh/phút)','R²']
    # Separate axes preserve the different units of error and R².
    for label,value,color in zip(labels,scores,['#10bf88','#82c6f7','#358df4']):
        row=go.Figure(go.Bar(x=[value if value is not None else 0],y=[label],orientation='h',marker_color=color,text=[f'{value:.3f}' if value is not None else 'Chưa đủ dữ liệu'],textposition='outside'))
        row.update_layout(height=58,margin=dict(l=0,r=64,t=0,b=0),paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',xaxis=dict(visible=False,rangemode='tozero'),yaxis=dict(tickfont=dict(size=12)),font=dict(color='#101827'),bargap=.35)
        st.plotly_chart(row,width='stretch',config={'displayModeBar':False})

measurements = stats["numeric_columns"]
measurement_groups = {
    "Công suất": sum(name.endswith("_power") for name in measurements),
    "Điện áp / Dòng": sum(name in {"Voltage", "Global_intensity"} for name in measurements),
    "Công tơ nhánh": sum(name.startswith("Sub_metering_") for name in measurements),
}
measurement_count = len(measurements)
total_rows = stats["rows"]
missing_rate = f"{stats['missing_cells'] / (total_rows * measurement_count):.2%}" if total_rows and measurement_count else "—"
complete_rate = f"{1 - stats['missing_rows'] / total_rows:.2%}" if total_rows else "—"

quality,groups,history=st.columns([1,1,1.45],gap='small')
with quality.container(border=True, key="overview_quality", height="stretch"):
    heading('database','Chất lượng dữ liệu')
    rows=[('Giá trị thiếu',missing_rate),('Dòng thiếu số đo',f"{stats['missing_rows']:,}"),('Cột đo lường',str(measurement_count)),('Dòng đủ số đo',complete_rate),('Mốc thời gian trùng',f"{stats['duplicates']:,}")]
    st.html('<div class="overview-quality">'+''.join(f'<div><span>{label}</span><b>{value}</b></div>' for label,value in rows)+'</div>')
    st.caption('Tỷ lệ hợp lệ toàn bộ chưa được xác nhận bằng quy tắc riêng cho từng cột.')
with groups.container(border=True, key="overview_groups", height="stretch"):
    heading('data_usage','Nhóm cột đo lường')
    pie=go.Figure(go.Pie(labels=list(measurement_groups),values=list(measurement_groups.values()),hole=.7,marker_colors=['#07996c','#23bc89','#83e1af']))
    pie.update_layout(height=210,margin=dict(l=0,r=0,t=0,b=0),paper_bgcolor='rgba(0,0,0,0)',font=dict(color='#101827'),legend=dict(orientation='v',x=1,y=.5,yanchor='middle'),annotations=[dict(text=f'{measurement_count}<br>cột đo',x=.5,y=.5,showarrow=False)])
    st.plotly_chart(pie,width='stretch')
    st.caption('Nhóm theo loại phép đo; không phải độ quan trọng đặc trưng của mô hình.')
with history.container(border=True, key="overview_history", height="stretch"):
    heading('schedule','Lịch sử dự đoán gần đây trong kỳ')
    table(frame[['timestamp','username','predicted_wh','anomaly_status']].head(5).rename(columns={'timestamp':'Thời gian','username':'Người dùng','predicted_wh':'Dự đoán (Wh)','anomaly_status':'Trạng thái'}))
    st.page_link('views/admin/prediction_history.py',label='Xem lịch sử và đối soát →')

activity,quick=st.columns([1,1.08],gap='small')
with activity.container(border=True, key="overview_activity", height="stretch"):
    heading('monitoring','Hoạt động gần đây trong kỳ')
    table(services.activity_frame(start,end)[['details','timestamp']].head(4).rename(columns={'details':'Hoạt động','timestamp':'Thời gian'}))
    st.page_link('views/admin/audit_logs.py',label='Xem nhật ký đầy đủ →')
with quick.container(border=True, key="overview_quick", height="stretch"):
    heading('bolt','Truy cập nhanh')
    shortcuts=[('user_management','Quản lý người dùng','group'),('data_management','Quản lý dữ liệu','database'),('model_versions','Quản lý mô hình','memory'),('alerts','Quản lý cảnh báo','notifications'),('reports','Báo cáo thống kê','bar_chart')]
    for column,(path,label,icon) in zip(st.columns(5,gap='small'),shortcuts):
        with column:
            st.page_link(f'views/admin/{path}.py',label=label,icon=f':material/{icon}:',width='stretch')
