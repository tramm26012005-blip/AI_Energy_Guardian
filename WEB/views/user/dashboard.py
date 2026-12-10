from html import escape
from pathlib import Path
import base64

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import src.database as db
from src.electricity_bill import calculate_evn_bill, estimate_daily_to_monthly
from src.user_appearance import apply_user_appearance


@st.cache_data(show_spinner=False, max_entries=2)
def _load_appliances_overview():
    csv_path = Path(__file__).resolve().parents[2] / "database" / "energydata_complete.csv"
    df = pd.read_csv(csv_path, usecols=["date", "Appliances"])
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date", "Appliances"])
    mean_wh = float(df["Appliances"].mean())
    median_wh = float(df["Appliances"].median())
    hourly = df.assign(hour=df["date"].dt.hour).groupby("hour")["Appliances"].mean().reindex(range(24), fill_value=0.0)
    is_weekend = df["date"].dt.dayofweek >= 5
    weekday_wh = float(df.loc[~is_weekend, "Appliances"].mean())
    weekend_wh = float(df.loc[is_weekend, "Appliances"].mean())
    return {
        "rows": int(len(df)),
        "start": df["date"].min().strftime("%d/%m/%Y"),
        "end": df["date"].max().strftime("%d/%m/%Y"),
        "mean_wh": mean_wh,
        "median_wh": median_wh,
        "hourly": [round(float(v), 2) for v in hourly.tolist()],
        "weekday_kwh_day": (weekday_wh * 144) / 1000.0,
        "weekend_kwh_day": (weekend_wh * 144) / 1000.0,
        "weekend_delta_pct": ((weekend_wh - weekday_wh) / weekday_wh * 100.0) if weekday_wh > 0 else 0.0,
    }


user = st.session_state.get("user") or {}
user_name = user.get("full_name", "Nguyễn Văn An")
banner_path = Path(__file__).resolve().parents[2] / "assets" / "user-home-background-hd.png"
banner_b64 = base64.b64encode(banner_path.read_bytes()).decode() if banner_path.exists() else ""
overview = _load_appliances_overview()
daily_kwh, monthly_kwh = estimate_daily_to_monthly(overview["mean_wh"])
vat_rate = float(db.get_all_settings().get("evn_vat_rate", 0.08))
bill_est = calculate_evn_bill(monthly_kwh, vat_rate=vat_rate)
peak_hour = int(pd.Series(overview["hourly"]).idxmax())
peak_val = overview["hourly"][peak_hour]
trough_hour = int(pd.Series(overview["hourly"]).idxmin())
trough_val = overview["hourly"][trough_hour]

apply_user_appearance()

with st.container(key="user_home"):
    with st.container(key="user_hero_shell"):
        st.html(f'''<section class="user-hero-hd">
            <img class="user-hero-reference" src="data:image/png;base64,{banner_b64}" alt="Ngôi nhà có mái pin mặt trời trong khu vườn xanh">
            <div class="user-hero-hd-copy">
                <div class="user-hero-hd-badge">⚡ Trợ lý điện năng cho gia đình</div>
                <h1>Theo dõi – Dự đoán – Tối ưu<br>điện năng gia đình</h1>
                <p>Ứng dụng AI để phân tích thói quen sử dụng, dự đoán tiêu thụ<br>và đưa ra giải pháp tiết kiệm điện hiệu quả.</p>
            </div>
            <div class="user-hero-hd-benefits">
                <div><b>✓</b> Dự đoán chính xác</div>
                <div><b>✓</b> Phát hiện bất thường</div>
                <div><b>✓</b> Đề xuất tiết kiệm</div>
            </div>
        </section>''')
        with st.container(key="user_hero_cta", horizontal=True, gap="small"):
            if st.button("Bắt đầu ngay", icon=":material/play_arrow:", key="user_hero_predict", type="primary", width="stretch"):
                st.switch_page("views/user/prediction.py")
            with st.popover("Tìm hiểu thêm", key="user_hero_learn", width="stretch"):
                st.write("Theo dõi điện năng, dự đoán tiêu thụ, phát hiện bất thường và khám phá các giải pháp tiết kiệm điện cho gia đình.")

    columns = st.columns(4, gap="small")
    with columns[0]:
        st.html(f"""
    <div class="kpi-card user-home-kpi user-home-kpi-1">
        <div style="display: flex; justify-content: space-between; align-items: flex-start;">
            <div style="display: flex; align-items: center; gap: 12px;">
                <div class="kpi-icon-circle" style="background: #e8fdf5; color: #10b981;">⚡</div>
                <div>
                    <div class="kpi-label">Trung bình chu kỳ (UCI 374)</div>
                    <div class="kpi-value">{overview['mean_wh']:.1f} Wh</div>
                </div>
            </div>
            <div>
                <svg width="44" height="24" viewBox="0 0 50 25" fill="none">
                    <path d="M2 18 C 10 5, 20 22, 30 10 C 40 2, 45 15, 48 8" stroke="#10b981" stroke-width="2.5" stroke-linecap="round"/>
                </svg>
            </div>
        </div>
        <div class="kpi-trend" style="color: #10b981;">
            Trung vị {overview['median_wh']:.0f} Wh · {overview['rows']:,} mẫu
        </div>
    </div>
    """)
    with columns[1]:
        st.html(f"""
    <div class="kpi-card user-home-kpi user-home-kpi-2">
        <div style="display: flex; justify-content: space-between; align-items: flex-start;">
            <div style="display: flex; align-items: center; gap: 12px;">
                <div class="kpi-icon-circle" style="background: #e0f7fa; color: #06b6d4;">📅</div>
                <div>
                    <div class="kpi-label">Quy đổi trung bình ngày</div>
                    <div class="kpi-value">{daily_kwh:.2f} kWh</div>
                </div>
            </div>
            <div>
                <svg width="36" height="24" viewBox="0 0 40 25" fill="none">
                    <rect x="2" y="14" width="6" height="11" rx="2" fill="#06b6d4" fill-opacity="0.4"/>
                    <rect x="12" y="9" width="6" height="16" rx="2" fill="#06b6d4" fill-opacity="0.6"/>
                    <rect x="22" y="4" width="6" height="21" rx="2" fill="#06b6d4" fill-opacity="0.8"/>
                    <rect x="32" y="1" width="6" height="24" rx="2" fill="#06b6d4"/>
                </svg>
            </div>
        </div>
        <div class="kpi-trend" style="color: #0284c7;">
            144 chu kỳ × 10 phút/ngày
        </div>
    </div>
    """)
    with columns[2]:
        st.html(f"""
    <div class="kpi-card user-home-kpi user-home-kpi-3">
        <div style="display: flex; justify-content: space-between; align-items: flex-start;">
            <div style="display: flex; align-items: center; gap: 12px;">
                <div class="kpi-icon-circle" style="background: #fef3c7; color: #f59e0b;">📅</div>
                <div>
                    <div class="kpi-label">Quy đổi 30 ngày (tham chiếu)</div>
                    <div class="kpi-value">{monthly_kwh:.2f} kWh</div>
                </div>
            </div>
            <div>
                <svg width="36" height="24" viewBox="0 0 40 25" fill="none">
                    <rect x="2" y="16" width="6" height="9" rx="2" fill="#f59e0b" fill-opacity="0.4"/>
                    <rect x="12" y="11" width="6" height="14" rx="2" fill="#f59e0b" fill-opacity="0.6"/>
                    <rect x="22" y="6" width="6" height="19" rx="2" fill="#f59e0b" fill-opacity="0.8"/>
                    <rect x="32" y="2" width="6" height="23" rx="2" fill="#f59e0b"/>
                </svg>
            </div>
        </div>
        <div class="kpi-trend" style="color: #d97706;">
            {escape(bill_est['current_tier'])}
        </div>
    </div>
    """)
    with columns[3]:
        st.html(f"""
    <div class="kpi-card user-home-kpi user-home-kpi-4">
        <div style="display: flex; justify-content: space-between; align-items: flex-start;">
            <div style="display: flex; align-items: center; gap: 12px;">
                <div class="kpi-icon-circle" style="background: #f3e8ff; color: #8b5cf6;">👛</div>
                <div>
                    <div class="kpi-label">Ước tính hóa đơn EVN</div>
                    <div class="kpi-value">{bill_est['total_payment']:,.0f} đ</div>
                </div>
            </div>
            <div>
                <svg width="36" height="24" viewBox="0 0 40 25" fill="none">
                    <ellipse cx="20" cy="19" rx="14" ry="4" fill="#a855f7" fill-opacity="0.3"/>
                    <ellipse cx="20" cy="14" rx="14" ry="4" fill="#a855f7" fill-opacity="0.5"/>
                    <ellipse cx="20" cy="9" rx="14" ry="4" fill="#8b5cf6"/>
                </svg>
            </div>
        </div>
        <div class="kpi-trend" style="color: #7c3aed;">
            Biểu giá 6 bậc + VAT {vat_rate * 100:.0f}% (tham chiếu)
        </div>
    </div>
    """)

    chart_column, insights_column = st.columns([1.62, .98], gap="small")
    with chart_column:
        with st.container(border=True, key="user_day_chart"):
            st.html(f"""<div class="section-title-bar">
            <div class="section-title"><span class="user-symbol" aria-hidden="true">bar_chart</span><span>Biểu Đồ Tiêu Thụ Điện Trung Bình 24 Giờ (UCI Appliances)</span></div>
            <div class="pill-badge"><span class="user-symbol" aria-hidden="true">calendar_month</span>{overview['start']} – {overview['end']}</div></div>
            <p class="user-chart-description">Mức tiêu thụ trung bình theo giờ trong ngày trên {overview['rows']:,} mẫu thực đo (Wh / 10 phút)</p>""")
            hours_labels = [f"{hour:02d}" for hour in range(24)]
            vals_24h = overview["hourly"]
            bar_colors = ["#15803d" if value >= 150 else "#86efac" for value in vals_24h]
            fig_bar = go.Figure(go.Bar(x=hours_labels, y=vals_24h,
                marker=dict(color=bar_colors, line=dict(width=0), cornerradius=4), width=.68,
                hovertemplate="<b>Giờ %{x}:00</b><br>Trung bình: %{y:.2f} Wh<extra></extra>"))
            fig_bar.add_hline(y=150, line_dash="dash", line_color="#f59e0b", line_width=2,
                annotation_text="Ngưỡng cao điểm (150 Wh)", annotation_position="top right",
                annotation_font_color="#ffffff", annotation_bgcolor="#f59e0b", annotation_font_size=11,
                annotation_borderpad=4)
            fig_bar.update_layout(height=300, margin=dict(l=50, r=10, t=15, b=45),
                font=dict(family="Segoe UI, Arial, sans-serif", color="#12252e", size=12),
                plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                xaxis=dict(title="Giờ trong ngày", type="category", categoryorder="array", categoryarray=hours_labels,
                           tickmode="linear", dtick=1, tickfont=dict(size=10), showgrid=False, zeroline=False),
                yaxis=dict(title="Điện năng (Wh)", range=[0, max(215, peak_val * 1.15)], dtick=50, showgrid=True, gridcolor="#e9eff0"), bargap=.25)
            st.plotly_chart(fig_bar, width="stretch", theme=None, config={"displayModeBar": False})
    with insights_column:
        html_nhan_dinh = f"""
<div class="white-section-card">
<div class="section-title" style="margin-bottom: 14px;">
<span style="font-size: 1.25rem;">🎯</span>
<span>Nhận Định Tải Điện (Từ Dữ Liệu Thực)</span>
</div>
<div style="margin-bottom: 12px; display: flex; align-items: flex-start; gap: 10px;">
<span style="display: inline-flex; align-items: center; justify-content: center; width: 22px; height: 22px; border-radius: 50%; background: #dcfce7; color: #15803d; font-size: 0.8rem; font-weight: 800; flex-shrink: 0; margin-top: 2px;">✓</span>
<div style="font-size: 0.88rem; color: #334155; line-height: 1.45;">
<b>Thấp điểm đêm (00h – 05h):</b> ~48.2 – 52.8 Wh (đáy lúc {trough_hour:02d}:00 đạt {trough_val:.2f} Wh).
</div>
</div>
<div style="margin-bottom: 12px; display: flex; align-items: flex-start; gap: 10px;">
<span style="display: inline-flex; align-items: center; justify-content: center; width: 22px; height: 22px; border-radius: 50%; background: #dcfce7; color: #15803d; font-size: 0.8rem; font-weight: 800; flex-shrink: 0; margin-top: 2px;">✓</span>
<div style="font-size: 0.88rem; color: #334155; line-height: 1.45;">
<b>Cao điểm sáng (08h – 11h):</b> 106.1 – 133.1 Wh theo khung giờ sinh hoạt ban ngày.
</div>
</div>
<div style="display: flex; align-items: flex-start; gap: 10px;">
<span style="display: inline-flex; align-items: center; justify-content: center; width: 22px; height: 22px; border-radius: 50%; background: #dcfce7; color: #15803d; font-size: 0.8rem; font-weight: 800; flex-shrink: 0; margin-top: 2px;">✓</span>
<div style="font-size: 0.88rem; color: #334155; line-height: 1.45;">
<b>Đỉnh cao điểm tối ({peak_hour:02d}:00):</b> đạt {peak_val:.2f} Wh (17:00 đạt {overview['hourly'][17]:.2f} Wh).
</div>
</div>
</div>
"""
        st.html(html_nhan_dinh)
        html_so_sanh = f"""
<div class="white-section-card">
<div class="section-title" style="margin-bottom: 14px;">
<span style="font-size: 1.25rem;">📊</span>
<span>Ngày Thường vs Cuối Tuần (Quy đổi ngày)</span>
</div>
<div style="display: flex; align-items: center; justify-content: space-between;">
<div>
<div style="font-size: 0.82rem; color: #64748b; display: flex; align-items: center; gap: 6px;">
<span style="color: #0284c7;">📅</span> Ngày thường
</div>
<div style="font-size: 1.4rem; font-weight: 800; color: #0f172a; margin-top: 3px;">
{overview['weekday_kwh_day']:.2f} kWh
</div>
</div>
<div>
<div style="font-size: 0.82rem; color: #64748b; display: flex; align-items: center; gap: 6px;">
<span style="color: #f43f5e;">📅</span> Cuối tuần
</div>
<div style="font-size: 1.4rem; font-weight: 800; color: #0f172a; margin-top: 3px;">
{overview['weekend_kwh_day']:.2f} kWh
</div>
</div>
<div>
<div style="background: #dcfce7; border-radius: 12px; padding: 7px 15px; display: inline-flex; align-items: center; gap: 4px; color: #15803d; font-weight: 800; font-size: 0.96rem;">
<span>↑</span> {overview['weekend_delta_pct']:+.1f}%
</div>
</div>
</div>
</div>
"""
        st.html(html_so_sanh)
    st.caption("Các chỉ số trên được tính trực tiếp từ bộ dữ liệu tham chiếu UCI Appliances (energydata_complete.csv, 01–05/2016), không phải số đo công tơ thời gian thực.")
