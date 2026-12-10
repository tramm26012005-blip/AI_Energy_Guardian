import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import src.database as db
import base64
import os

from html import escape
from src.dataset_stats import get_dataset_stats

try:
    stats = get_dataset_stats()
except (OSError, ValueError, pd.errors.ParserError) as error:
    st.error(f"Không thể đọc tập dữ liệu: {error}")
    st.stop()
baseline = stats["metrics"].iloc[0]
status_badge = "🟢"
status_title = "Đã đọc dữ liệu"
status_sub = f"{stats['evaluation_rows']:,} mẫu đánh giá"

# Cấu hình phong cách hiển thị Dashboard Admin chuẩn 100% Mockup
st.markdown("""
<style>
.dashboard-icon {
    display: inline-block;
    font: normal 1.25em / 1 "Material Symbols Rounded";
    font-feature-settings: "liga";
    font-variation-settings: "FILL" 0, "wght" 450;
    white-space: nowrap;
    vertical-align: middle;
}
.card-header-title .dashboard-icon {
    color: #078568;
    background: #e4f6ef;
    border-radius: 7px;
    padding: 4px;
}
.kpi-icon-circle { border-radius: 50% !important; }
.btn-bell-notif .dashboard-icon { color: #cf8500; }

/* CSS Tổng thể Admin Dashboard */
[data-testid="stAppViewContainer"] {
    background-color: #f4f7fb !important;
}

[data-testid="stMainBlockContainer"]:has(.admin-header) {
    padding-top: 0.5rem !important;
    margin-top: 0 !important;
    padding-bottom: 0.1rem !important;
    padding-left: 1.8rem !important;
    padding-right: 1.8rem !important;
    max-width: 1650px !important;
}

/* Header trên cùng */
.st-key-admin_account_menu {
    width: 210px;
    max-width: 100%;
    margin-left: auto;
}
.st-key-admin_account_menu button {
    border-radius: 999px !important;
    background: #ffffff !important;
    border: 1px solid #e2e8f0 !important;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.07);
    padding: 5px 10px !important;
    min-height: 46px;
    gap: 10px;
    color: #000000 !important;
    font-weight: 750;
    white-space: nowrap;
}
.st-key-admin_account_menu button > div {
    display: flex !important;
    align-items: center;
    justify-content: space-between;
    width: 100%;
    gap: 10px !important;
}
.st-key-admin_account_menu button > div > :first-child {
    flex: 1;
    min-width: 0;
}
.st-key-admin_account_menu button > div > :first-child > div {
    display: flex !important;
    align-items: center;
    justify-content: flex-start;
    gap: 10px !important;
}
.st-key-admin_account_menu button > div > :last-child {
    flex: 0 0 auto;
    margin: 0;
}
.st-key-admin_account_menu button [data-testid="stIconMaterial"] {
    background: transparent;
    color: #003d30 !important;
    font-size: 20px;
    width: auto;
    height: auto;
}
.st-key-admin_account_menu button > div > :first-child [data-testid="stIconMaterial"],
.st-key-admin_account_menu button > div > [data-testid="stIconMaterial"]:first-child {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    width: 36px;
    height: 36px;
    border-radius: 50%;
    background: #10b981;
    color: #003d30 !important;
    font-size: 24px;
}
.st-key-admin_account_menu button [data-testid="stMarkdownContainer"] {
    min-width: max-content;
    overflow: visible;
}
.st-key-admin_account_menu button [data-testid="stMarkdownContainer"] p {
    font-size: .92rem;
    white-space: nowrap;
}
.admin-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0;
    margin-top: 0;
}
[data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"]:has(.admin-header) {
    margin-bottom: -8px !important;
}
.admin-title-box h2 {
    font-size: 1.48rem;
    font-weight: 800;
    color: #000000;
    letter-spacing: -0.5px;
    margin: 0;
}
.admin-title-box p {
    font-size: 0.86rem;
    color: #000000;
    margin: 2px 0 0 0;
    font-weight: 500;
}
.admin-top-right {
    display: flex;
    align-items: center;
    gap: 12px;
}
.btn-bell-notif {
    background: #fef3c7;
    border: 1px solid #fde68a;
    border-radius: 50%;
    width: 44px;
    height: 44px;
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 2px 8px rgba(217, 119, 6, 0.12);
    position: relative;
    cursor: pointer;
    font-size: 1.25rem;
}
.notif-dot {
    position: absolute;
    top: 7px;
    right: 7px;
    width: 9px;
    height: 9px;
    background: #ef4444;
    border-radius: 50%;
    border: 2px solid #ffffff;
    box-shadow: 0 0 4px rgba(239, 68, 68, 0.6);
}
.admin-profile-pill {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 30px;
    padding: 5px 16px 5px 6px;
    display: flex;
    align-items: center;
    gap: 10px;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.05);
    cursor: pointer;
}
.admin-avatar {
    width: 34px;
    height: 34px;
    border-radius: 50%;
    background: #10b981;
    color: #000000;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.1rem;
    font-weight: 700;
}
.admin-name {
    font-weight: 700;
    font-size: 0.92rem;
    color: #000000;
}

/* 4 Thẻ KPI hàng 1 */
.kpi-card {
    border-radius: 16px;
    padding: 12px 16px;
    display: flex;
    align-items: center;
    gap: 14px;
    height: 100%;
    min-height: 88px;
    box-sizing: border-box;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.02);
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}
.kpi-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 18px rgba(15, 23, 42, 0.06);
}
.kpi-icon-circle {
    width: 46px;
    height: 46px;
    border-radius: 14px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.45rem;
    flex-shrink: 0;
}
.kpi-body {
    flex: 1;
    min-width: 0;
}
.kpi-title {
    font-size: 0.82rem;
    font-weight: 600;
    color: #000000;
    margin-bottom: 2px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.kpi-value {
    font-size: 1.22rem;
    font-weight: 800;
    color: #000000;
    letter-spacing: -0.3px;
    line-height: 1.2;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.kpi-sub {
    font-size: 0.78rem;
    color: #000000;
    margin-top: 2px;
    font-weight: 500;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}

/* Khung card chung cho các container có viền */
[class*="st-key-overview_card_"] {
    background: #ffffff !important;
    border-radius: 18px !important;
    border: 1px solid #e8eef5 !important;
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.03) !important;
    padding: 10px 14px !important;
}
.card-header-flex {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
    gap: 12px;
    flex-wrap: wrap;
}
.card-header-title {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 1.05rem;
    font-weight: 700;
    color: #000000;
    letter-spacing: -0.2px;
}

/* Badges */
.badge-soft-green {
    background: #dcfce7;
    color: #000000;
    padding: 4px 10px;
    border-radius: 12px;
    font-size: 0.78rem;
    font-weight: 700;
    display: inline-block;
}
.badge-soft-amber {
    background: #fef3c7;
    color: #000000;
    padding: 4px 10px;
    border-radius: 12px;
    font-size: 0.78rem;
    font-weight: 700;
    display: inline-block;
}
.badge-soft-gray {
    background: #f1f5f9;
    color: #000000;
    padding: 4px 10px;
    border-radius: 12px;
    font-size: 0.78rem;
    font-weight: 700;
    display: inline-block;
}

/* Bảng dữ liệu gần đây */
.admin-table-scroll { overflow-x: auto; }
.admin-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.8rem;
}
.admin-table th {
    text-align: left;
    padding: 5px 6px;
    color: #000000;
    font-weight: 600;
    border-bottom: 1px solid #e2e8f0;
    font-size: 0.74rem;
    white-space: nowrap;
}
.admin-table td {
    padding: 5px 6px;
    border-bottom: 1px solid #f1f5f9;
    color: #000000;
    font-size: 0.78rem;
    white-space: nowrap;
}
.admin-table tr:hover {
    background: #f8fafc;
}
</style>
""", unsafe_allow_html=True)

# Header and account menu.
header_left, header_right = st.columns([3, 1], vertical_alignment="center")
with header_left:
    st.html("""
    <div class="admin-header">
        <div class="admin-title-box">
            <h2>Xin chào, Quản trị viên 👋</h2>
            <p>Trung tâm quản trị hệ thống dự đoán tiêu thụ điện</p>
        </div>
    </div>
    """)
with header_right:
    with st.popover("**Quản trị viên**", icon=":material/person:", width="stretch", key="admin_account_menu"):
        account = st.session_state.get("user") or {}
        st.text(account.get("full_name") or account.get("username") or "Quản trị viên")
        if account.get("email"):
            st.text(account["email"])
        if st.button("Cấu hình hệ thống", icon=":material/settings:", width="stretch", key="admin_account_settings"):
            st.switch_page("views/admin/system_settings.py")
        if st.button("Đăng xuất", icon=":material/logout:", width="stretch", key="admin_account_logout"):
            db.log_action(account.get("username", ""), "LOGOUT", "Đăng xuất từ menu tài khoản")
            st.session_state["logged_in"] = False
            st.session_state["user"] = None
            st.rerun()

# 2. HÀNG 1: 4 THẺ KPI TỔNG QUAN
col_k1, col_k2, col_k3, col_k4 = st.columns(4, gap="small")

with col_k1:
    st.markdown(f"""<div class="kpi-card" style="background: linear-gradient(135deg, #f0fdf4 0%, #ecfdf5 100%); border: 1px solid #bbf7d0;">
    <div class="kpi-icon-circle" style="background: #dcfce7; color: #16a34a; border: 1px solid #86efac;">
        <span class="dashboard-icon" aria-hidden="true">database</span>
    </div>
    <div class="kpi-body">
        <div class="kpi-title">Tổng bản ghi dữ liệu</div>
        <div class="kpi-value">{stats['rows']:,}</div>
        <div class="kpi-sub">Điện hộ gia đình · theo phút</div>
    </div>
</div>""", unsafe_allow_html=True)

with col_k2:
    st.markdown(f"""<div class="kpi-card" style="background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%); border: 1px solid #bae6fd;">
    <div class="kpi-icon-circle" style="background: #e0f2fe; color: #0284c7; border: 1px solid #7dd3fc;">
        <span class="dashboard-icon" aria-hidden="true">deployed_code</span>
    </div>
    <div class="kpi-body">
        <div class="kpi-title">Mô hình đang sử dụng</div>
        <div class="kpi-value" style="font-size: 1.25rem;">Kỳ trước (1 phút)</div>
        <div class="kpi-sub">Phương pháp cơ sở · chưa huấn luyện</div>
    </div>
</div>""", unsafe_allow_html=True)

with col_k3:
    st.markdown(f"""<div class="kpi-card" style="background: linear-gradient(135deg, #fffbeb 0%, #fef3c7 100%); border: 1px solid #fde68a;">
    <div class="kpi-icon-circle" style="background: #fef3c7; color: #d97706; border: 1px solid #fcd34d;">
        <span class="dashboard-icon" aria-hidden="true">track_changes</span>
    </div>
    <div class="kpi-body">
        <div class="kpi-title">Đánh giá 20% cuối theo thời gian</div>
        <div class="kpi-value" style="font-size: 1.2rem;">MAE: {baseline['MAE (Wh/phút)']:.2f} Wh/phút</div>
        <div class="kpi-sub">RMSE: {baseline['RMSE (Wh/phút)']:.2f} | R²: {baseline['R²']:.3f}</div>
    </div>
</div>""", unsafe_allow_html=True)

with col_k4:
    st.markdown(f"""<div class="kpi-card" style="background: linear-gradient(135deg, #f0fdf4 0%, #dcfce7 100%); border: 1px solid #86efac;">
    <div class="kpi-icon-circle" style="background: #dcfce7; color: #16a34a; border: 1px solid #4ade80;">
        <span class="dashboard-icon" aria-hidden="true">monitor_heart</span>
    </div>
    <div class="kpi-body">
        <div class="kpi-title" style="white-space: nowrap;">Trạng thái hệ thống</div>
        <div class="kpi-value" style="font-size: 1.12rem; color: #000000; white-space: nowrap;">
            <span style="font-size: 0.85rem; vertical-align: middle;">{status_badge}</span> {status_title}
        </div>
        <div class="kpi-sub" style="white-space: nowrap;">{status_sub}</div>
    </div>
</div>""", unsafe_allow_html=True)


st.markdown("<div style='margin-top: 8px;'></div>", unsafe_allow_html=True)

# 3. HÀNG 2: 2 BIỂU ĐỒ CHÍNH (TIÊU THỤ ĐIỆN & SO SÁNH MÔ HÌNH)
col_chart_left, col_chart_right = st.columns([1.45, 1.0], gap="small")

with col_chart_left:
    with st.container(border=True, height="stretch", key="overview_card_energy"):
        st.markdown("""<div class="card-header-flex">
    <div class="card-header-title">
        <span class="dashboard-icon" aria-hidden="true">trending_up</span>
        <span>Điện năng trên các phút có đủ dữ liệu</span>
    </div>
    <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 20px; padding: 4px 12px; font-size: 0.8rem; font-weight: 600; color: #000000; display: flex; align-items: center; gap: 6px;">
        <span><span class="dashboard-icon" aria-hidden="true">calendar_month</span> 7 ngày cuối tập kiểm thử</span>
        <span style="font-size: 0.7rem; color: #000000;">⌄</span>
    </div>
</div>""", unsafe_allow_html=True)
        

        # Biểu đồ đường kép (Thực tế và Dự đoán)
        paired = stats["paired"].tail(7)
        df_line = pd.DataFrame({"Ngày": paired.index.strftime("%d/%m/%Y"),
                                "Thực tế": paired["actual_kwh"].values,
                                "Dự đoán": paired["predicted_kwh"].values})
        fig_line = go.Figure()
        # Vùng diện tích mờ dưới đường dự đoán
        fig_line.add_trace(go.Scatter(
            x=df_line["Ngày"],
            y=df_line["Dự đoán"],
            mode="lines+markers",
            name="Kỳ trước (1 phút)",
            line=dict(color="#0284c7", width=2.5, dash="dash"),
            marker=dict(size=7, color="#ffffff", line=dict(color="#0284c7", width=2)),
            fill='tozeroy',
            fillcolor='rgba(14, 165, 233, 0.12)'
        ))
        # Đường thực tế màu xanh lá
        fig_line.add_trace(go.Scatter(
            x=df_line["Ngày"],
            y=df_line["Thực tế"],
            mode="lines+markers",
            name="Thực tế",
            line=dict(color="#10b981", width=3),
            marker=dict(size=8, color="#10b981", line=dict(color="#ffffff", width=2))
        ))
        fig_line.update_layout(
            font=dict(color="#000000", family="Segoe UI, Arial, sans-serif"),
            margin=dict(l=72, r=15, t=10, b=64),
            height=223,
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            yaxis=dict(
                automargin=True,
                title=dict(text="Điện năng (kWh/ngày)", standoff=12, font=dict(size=11, color="#000000", family="Segoe UI")),
                rangemode="tozero",
                showgrid=True,
                gridcolor="#d6e1e9",
                gridwidth=1,
                griddash="dot",
                ticks="outside",
                ticklen=4,
                tickcolor="#94a3b8",
                tickfont=dict(weight=650, color="#000000"),
                zeroline=True,
                zerolinecolor="#a8bac8"
            ),
            xaxis=dict(automargin=True, showgrid=False, ticks="outside", ticklen=4, tickcolor="#94a3b8",
                       tickfont=dict(weight=650, color="#000000")),
            legend=dict(
                orientation="h",
                yanchor="top",
                y=-0.26,
                xanchor="center",
                x=0.5,
                font=dict(size=12, color="#000000", weight=650)
            ),
            hovermode="x unified"
        )
        st.plotly_chart(fig_line, width="stretch", theme=None, config={"displayModeBar": False})

with col_chart_right:
    with st.container(border=True, height="stretch", key="overview_card_models"):
        st.markdown("""<div class="card-header-flex">
    <div class="card-header-title">
        <span class="dashboard-icon" aria-hidden="true">bar_chart</span>
        <span>So sánh dự báo cơ sở</span>
    </div>
</div>""", unsafe_allow_html=True)
        
        # Biểu đồ cột so sánh MAE
        df_bar = stats["metrics"].rename(columns={"MAE (Wh/phút)": "MAE"}).copy()
        df_bar["Color"] = ["#10b981", "#60a5fa"]
        fig_bar = go.Figure(go.Bar(
            x=df_bar["Mô hình"],
            y=df_bar["MAE"],
            marker=dict(color=df_bar["Color"], cornerradius=6),
            text=df_bar["MAE"].apply(lambda v: f"{v:.2f}"),
            textposition="outside",
            textfont=dict(size=12, color="#000000", family="Segoe UI", weight=650),
            width=0.6
        ))
        fig_bar.update_layout(
            font=dict(color="#000000", family="Segoe UI, Arial, sans-serif"),
            margin=dict(l=72, r=15, t=18, b=54),
            height=223,
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            yaxis=dict(
                automargin=True,
                title=dict(text="MAE (Wh/phút)", standoff=12, font=dict(size=11, color="#000000", family="Segoe UI")),
                rangemode="tozero",
                showgrid=True,
                gridcolor="#d6e1e9",
                gridwidth=1,
                griddash="dot",
                ticks="outside",
                ticklen=4,
                tickcolor="#94a3b8",
                tickfont=dict(weight=650, color="#000000"),
                zeroline=True,
                zerolinecolor="#a8bac8"
            ),
            xaxis=dict(automargin=True, showgrid=False, ticks="outside", ticklen=4, tickcolor="#94a3b8",
                       tickfont=dict(weight=650, color="#000000"))
        )
        st.plotly_chart(fig_bar, width="stretch", theme=None, config={"displayModeBar": False})


st.markdown("<div style='margin-top: 8px;'></div>", unsafe_allow_html=True)

# 4. HÀNG 3: 3 KHỐI BÁO CÁO (CHẤT LƯỢNG DỮ LIỆU, PHÂN BỐ ĐẶC TRƯNG, LỊCH SỬ DỰ ĐOÁN GẦN ĐÂY)
col_b1, col_b2, col_b3 = st.columns([1.05, 1.05, 1.7], gap="small")

with col_b1:
    with st.container(border=True, height="stretch", key="overview_card_quality"):
        st.markdown(f"""<div class="card-header-flex">
    <div class="card-header-title">
        <span class="dashboard-icon" aria-hidden="true">database</span>
        <span>Chất lượng dữ liệu</span>
    </div>
</div>
<div style="display: flex; flex-direction: column; gap: 5px; margin-top: 2px;">
    <div style="display: flex; justify-content: space-between; align-items: center; padding: 2px 0; border-bottom: 1px solid #f8fafc;">
        <span style="font-size: 0.84rem; color: #000000; font-weight: 500;">Giá trị thiếu</span>
        <span class="badge-soft-green">{stats['missing_cells'] / (stats['rows'] * 7):.2%}</span>
    </div>
    <div style="display: flex; justify-content: space-between; align-items: center; padding: 2px 0; border-bottom: 1px solid #f8fafc;">
        <span style="font-size: 0.84rem; color: #000000; font-weight: 500;">Dòng thiếu dữ liệu</span>
        <span class="badge-soft-amber">{stats['missing_rows']:,}</span>
    </div>
    <div style="display: flex; justify-content: space-between; align-items: center; padding: 2px 0; border-bottom: 1px solid #f8fafc;">
        <span style="font-size: 0.84rem; color: #000000; font-weight: 500;">Cột đo lường</span>
        <span class="badge-soft-gray">{len(stats['numeric_columns'])}</span>
    </div>
    <div style="display: flex; justify-content: space-between; align-items: center; padding: 2px 0; border-bottom: 1px solid #f8fafc;">
        <span style="font-size: 0.84rem; color: #000000; font-weight: 500;">Phần đầu tham chiếu</span>
        <span class="badge-soft-green" style="white-space: nowrap; font-size: 0.74rem;">80% ({stats['split']:,} dòng)</span>
    </div>
    <div style="display: flex; justify-content: space-between; align-items: center; padding: 2px 0;">
        <span style="font-size: 0.84rem; color: #000000; font-weight: 500;">Phần cuối đánh giá</span>
        <span class="badge-soft-green" style="white-space: nowrap; font-size: 0.74rem;">20% ({stats['test_rows']:,} dòng)</span>
    </div>
</div>""", unsafe_allow_html=True)

with col_b2:
    with st.container(border=True, height="stretch", key="overview_card_features"):
        st.markdown("""<div class="card-header-flex">
    <div class="card-header-title">
        <span class="dashboard-icon" aria-hidden="true">donut_small</span>
        <span>Nhóm cột đo lường</span>
    </div>
</div>""", unsafe_allow_html=True)
        
        # Biểu đồ Donut Nhóm cột đo lường
        labels_pie = ["Công suất (2)", "Điện áp / Dòng (2)", "Công tơ nhánh (3)"]
        values_pie = [2, 2, 3]
        colors_pie = ["#059669", "#10b981", "#6ee7b7", "#bbf7d0"]

        fig_pie = go.Figure(go.Pie(
            labels=labels_pie,
            values=values_pie,
            hole=0.68,
            marker=dict(colors=colors_pie),
            textinfo="none",
            direction="clockwise",
            sort=False,
            domain=dict(x=[0, 0.60], y=[0, 1])
        ))
        fig_pie.update_layout(
            font=dict(color="#000000", family="Segoe UI, Arial, sans-serif"),
            margin=dict(l=5, r=5, t=5, b=5),
            height=175,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            showlegend=True,
            legend=dict(
                orientation="v",
                yanchor="middle",
                y=0.5,
                xanchor="left",
                x=0.63,
                font=dict(size=11, color="#000000")
            ),
            annotations=[dict(
                text=f"<b style='font-size:19px; color: #000000;'>{len(stats['numeric_columns'])}</b><br><span style='font-size:10px; color: #000000;'>cột đo</span>",
                x=0.30, y=0.5,
                xref="paper", yref="paper",
                xanchor="center", yanchor="middle",
                showarrow=False
            )]
        )
        st.plotly_chart(fig_pie, width="stretch", theme=None, config={"displayModeBar": False})

with col_b3:
    with st.container(border=True, height="stretch", key="overview_card_history"):
        table_rows_html = ""
        for row in db.get_all_predictions()[:5]:
            table_rows_html += f"""<tr>
<td>{escape(str(row['timestamp']))}</td>
<td>{row['hour']:02d}:00 · Đèn {row['lights']:g} Wh</td>
<td style="text-align:right;font-weight:700">{row['predicted_wh']:.2f}</td>
<td>Chưa đối soát</td></tr>"""
        if not table_rows_html:
            table_rows_html = '<tr><td colspan="4">Chưa có dự đoán được lưu.</td></tr>'

        st.html(f"""<div class="card-header-flex">
    <div class="card-header-title">
        <span class="dashboard-icon" aria-hidden="true">schedule</span>
        <span>Lịch sử dự đoán gần đây</span>
    </div>

</div>
<div class="admin-table-scroll">
<table class="admin-table">
    <thead>
        <tr>
            <th>Thời gian</th>
            <th>Đầu vào chính</th>
            <th style="text-align: right;">Kết quả (Wh)</th>
            <th>Đối soát</th>
        </tr>
    </thead>
    <tbody>
{table_rows_html}
    </tbody>
</table>
</div>""")

st.caption(f"Dữ liệu từ {stats['start']} đến {stats['end']}. Wh/phút = kW × 1000/60. "
           "Đánh giá trên 20% dòng cuối theo thời gian, chỉ lấy các cặp phút liên tiếp có đủ dữ liệu. "
           "Biểu đồ ngày cộng điện năng trên cùng các phút hợp lệ, không bù dữ liệu thiếu. "
           "Mô hình XGBoost hiện có yêu cầu bộ Appliances 15 đặc trưng nên chưa được đánh giá bằng tập này. "
           "Lịch sử là kết quả đã lưu từ ứng dụng, chưa phải nhãn thực đo để tính sai số.")
