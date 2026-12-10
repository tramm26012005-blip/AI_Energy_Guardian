from pathlib import Path
from src.admin_appearance import apply_admin_appearance
import plotly.graph_objects as go
import streamlit as st

import src.database as db
from src.simulation import simulate_what_if

apply_admin_appearance()
st.html("<style>" + (Path(__file__).resolve().parents[2] / "assets" / "simulation.css").read_text(encoding="utf-8") + "</style>")

with st.container(key="sim_page", gap="small"):
    with st.container(key="sim_heading", gap="xsmall"):
        st.title(":material/eco: Mô phỏng tiết kiệm điện (What-If Simulator)", anchor=False)
        st.caption("Điều chỉnh kịch bản để ước tính lượng điện và chi phí tiết kiệm mỗi tháng.")

    controls, results = st.columns([1.08, 1], gap="medium")
    with controls.container(border=True, key="sim_controls", gap="small", height="stretch"):
        st.subheader(":material/tune: Thiết lập kịch bản can thiệp", anchor=False)
        st.caption("Điều chỉnh các yếu tố để mô phỏng mức tiêu thụ điện mới.")
        def scenario_slider(label, minimum, maximum, default, step, formatting, icon, value_format):
            with st.container(key=f"sim_row_{icon}"):
                description, control, reading = st.columns([1.05, 1.35, .3], gap="small", vertical_alignment="center")
                with description:
                    st.html(f'<div class="sim-control-label"><span class="sim-control-icon">{icon}</span><strong>{label}</strong></div>')
                with control:
                    value = st.slider(label, minimum, maximum, default, step=step, format=formatting, label_visibility="collapsed")
                with reading:
                    st.html(f'<div class="sim-control-reading">{value_format(value)}</div>')
                return value

        baseline = scenario_slider("Mức tiêu thụ hiện tại (kWh/tháng)", 100.0, 800.0, 320.0, 10.0, "%.0f kWh", "bolt", lambda value: f"{value:.0f}")
        light = scenario_slider("1. Điều chỉnh đèn chiếu sáng", 0, 100, 30, 5, "%d%%", "lightbulb", lambda value: f"{value}%")
        ac = scenario_slider("2. Tăng nhiệt độ điều hòa", 0.0, 5.0, 2.0, .5, "+%.1f °C", "air", lambda value: f"+{value:.1f}°C")
        peak = scenario_slider("3. Chuyển dịch giờ cao điểm", 0, 100, 25, 5, "%d%%", "schedule", lambda value: f"{value}%")
        st.caption("Đèn và điều hòa lần lượt được giả định chiếm 12% và 40% điện năng. Mỗi độ tăng giảm 7% điện điều hòa, tối đa 35%.")
        st.info("Chuyển giờ sử dụng với cùng số kWh cho cùng chi phí theo biểu giá bậc thang của dự án.")

    sim = simulate_what_if(
        baseline_monthly_kwh=baseline,
        light_reduction_pct=light,
        ac_temp_increase_deg=ac,
        peak_shift_pct=peak,
        vat_rate=float(db.get_all_settings().get("evn_vat_rate", 0.08)),
    )

    with results.container(border=True, key="sim_results", height="stretch"):
        st.subheader(":material/bar_chart: Kết quả ước tính", anchor=False)
        st.caption("So sánh mức tiêu thụ và chi phí điện trước và sau khi áp dụng kịch bản.")
        before, after = st.columns(2, gap="small")
        with before.container(key="sim_before_energy"):
            st.metric("Điện năng trước tiết kiệm", f"{sim['original_kwh']:,.1f} kWh/tháng")
        with after.container(key="sim_after_energy"):
            st.metric("Điện năng sau tiết kiệm", f"{sim['new_kwh']:,.1f} kWh/tháng", delta=f"-{sim['pct_kwh_saved']}%", delta_color="inverse")
        with before.container(key="sim_before_cost"):
            st.metric("Chi phí trước tiết kiệm", f"{sim['bill_before_vnd']:,.0f} VNĐ/tháng")
        with after.container(key="sim_after_cost"):
            st.metric("Chi phí sau tiết kiệm", f"{sim['bill_after_vnd']:,.0f} VNĐ/tháng", delta=f"-{sim['pct_money_saved']}%", delta_color="inverse")
        st.success(f"Tiết kiệm {sim['money_saved_vnd']:,.0f} VNĐ/tháng (≈ {sim['pct_money_saved']}%) so với thói quen hiện tại.")
        st.caption(f"Điện năng tiết kiệm: {sim['total_saved_kwh']:,.1f} kWh ({sim['pct_kwh_saved']}%). Nếu duy trì kịch bản trong 12 tháng, ước tính tiết kiệm {sim['money_saved_vnd'] * 12:,.0f} VNĐ/năm.")



    def comparison_chart(before, after, axis, unit, key):
        figure = go.Figure()
        for label, value, color in (
            ("Trước can thiệp", before, "#ed4542"),
            ("Sau can thiệp", after, "#2dbf66"),
        ):
            figure.add_bar(name=label, x=[label], y=[value], marker_color=color, width=.72, offsetgroup="comparison", text=[f"{value:,.1f} {unit}" if unit == "kWh" else f"{value:,.0f} {unit}"], textposition="inside", textfont=dict(color="white",size=14),
                           hovertemplate=f"%{{y:,.2f}} {unit}<extra>%{{fullData.name}}</extra>")
        figure.update_layout(
            font=dict(family="Segoe UI, Arial, sans-serif", size=12, color="#172031"),
            barmode="group", height=270, margin=dict(l=8, r=8, t=44, b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", bargap=0.2,
            legend=dict(orientation="v", x=1.01, y=.7),
            yaxis=dict(rangemode="tozero", tickformat=",~g", title=axis, gridcolor="#e6eeeb"),
        )
        decrease = (before - after) / before * 100 if before else 0
        figure.update_traces(
            hovertemplate=f"%{{fullData.name}}<br>%{{y:,.2f}} {unit}<br><b>Giảm {decrease:.1f}%</b><extra></extra>"
        )
        st.plotly_chart(figure, width="stretch", key=key, alt=f"So sánh {axis} trước và sau can thiệp")


    energy, cost = st.columns(2, gap="medium")
    with energy.container(border=True, key="sim_energy"):
        st.subheader(":material/bar_chart: So sánh mức tiêu thụ điện", anchor=False)
        st.caption("Điện năng tiêu thụ trước và sau can thiệp.")
        comparison_chart(sim["original_kwh"], sim["new_kwh"], "Điện năng (kWh)", "kWh", "sim_energy_plot")
    with cost.container(border=True, key="sim_cost"):
        st.subheader(":material/payments: So sánh chi phí điện", anchor=False)
        st.caption("Chi phí tiền điện trước và sau can thiệp.")
        comparison_chart(sim["bill_before_vnd"], sim["bill_after_vnd"], "Chi phí (VNĐ)", "VNĐ", "sim_cost_plot")
