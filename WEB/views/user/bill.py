from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

import src.database as db
from src.admin_appearance import apply_admin_appearance
from src.electricity_bill import EVN_TIERS, calculate_evn_bill

apply_admin_appearance()
st.html("<style>" + (Path(__file__).resolve().parents[2] / "assets" / "bill.css").read_text(encoding="utf-8") + "</style>")

with st.container(key="bill_page", gap="small"):
    with st.container(key="bill_header", gap="small"):
        st.html('''<header class="bill-masthead">
            <div class="bill-calculator-mark" aria-hidden="true">
                <svg viewBox="0 0 32 38" fill="none"><rect x="3" y="2" width="26" height="34" rx="3" stroke="white" stroke-width="2.5"/><rect x="7" y="6" width="18" height="7" rx="1" fill="white"/><g fill="white"><circle cx="9" cy="19" r="2"/><circle cx="16" cy="19" r="2"/><circle cx="23" cy="19" r="2"/><circle cx="9" cy="26" r="2"/><circle cx="16" cy="26" r="2"/><circle cx="23" cy="26" r="2"/><circle cx="9" cy="32" r="2"/><circle cx="16" cy="32" r="2"/><circle cx="23" cy="32" r="2"/></g></svg>
            </div>
            <div class="bill-masthead-copy"><h1>Ước tính hóa đơn tiền điện EVN</h1>
                <p>Ước tính theo bảng giá 6 bậc được cấu hình trong dự án. Chưa xác nhận là biểu giá hiện hành.</p>
            </div>
            <div class="bill-masthead-invoice" aria-hidden="true"><strong><span>✧</span> EVN</strong><i></i><i></i><i></i><i></i><b>ϟ</b></div>
        </header>''')

    inputs, summary = st.columns([1, 2.2], gap="medium")
    st.session_state.setdefault("bill_kwh", 280.0)
    with inputs.container(border=True, key="bill_inputs"):
        st.subheader(":material/bolt: Thông tin tính toán", anchor=False)
        kwh = st.number_input("Tổng sản lượng điện trong tháng (kWh)", 0.0, 2500.0, step=10.0, key="bill_kwh")
        vat_default = float(db.get_all_settings().get("evn_vat_rate", 0.08))
        vat = st.number_input(
            "Thuế suất VAT (tỷ lệ thập phân)", 0.0, 0.2, vat_default, 0.01,
            format="%.2f", help="Mặc định lấy từ Cài đặt hệ thống. 0.08 tương đương 8%.",
        )

    def set_usage(value):
        st.session_state["bill_kwh"] = value


    with inputs.container(border=True, key="bill_presets"):
        st.subheader(":material/bolt: Chọn nhanh mức dùng", anchor=False)
        preset_columns = st.columns(3, gap="small")
        for column, (label, value, icon) in zip(preset_columns, (("Phòng trọ", 120.0, "home"), ("Gia đình", 280.0, "groups"), ("Dùng máy lạnh", 450.0, "ac_unit"))):
            column.button(f"{label}\n\n~ {value:.0f} kWh", icon=f":material/{icon}:", on_click=set_usage, args=(value,), width="stretch", type="primary" if kwh == value else "secondary")


    bill = calculate_evn_bill(kwh, vat_rate=vat)
    with summary.container(border=True, key="bill_summary"):
        st.subheader(":material/receipt_long: Chi tiết hóa đơn", anchor=False)
        usage, subtotal, total = st.columns(3, gap="small")
        usage.metric("Tổng điện tiêu thụ", f"{bill['kwh_total']:,.2f} kWh")
        subtotal.metric("Tiền điện trước thuế", f"{bill['total_pre_tax']:,.0f} VNĐ")
        with total.container(key="bill_total_payment"):
            st.metric("Tổng thanh toán (gồm VAT)", f"{bill['total_payment']:,.0f} VNĐ")
            st.caption(bill["current_tier"] if kwh > 0 else "Chưa phát sinh tiêu thụ")


    cost_column = "Thành tiền (VNĐ)"
    active_tiers = pd.DataFrame(bill["tier_details"])
    with summary.container(border=True, key="bill_chart"):
        st.subheader(":material/bar_chart: Chi phí theo từng bậc", anchor=False)
        if kwh > 0:
            figure = px.bar(
                active_tiers, x="Bậc", y=cost_column, color="Bậc", text_auto=",.0f",
                color_discrete_sequence=["#008326", "#2da438", "#4bb449", "#8bc840", "#327966", "#18584c"],
            )
            figure.update_traces(textposition="inside", textfont=dict(size=16, color="white"), marker_line_width=0, hovertemplate="%{x}<br>%{y:,.0f} VNĐ<extra></extra>")
            figure.update_layout(font=dict(family="Segoe UI, Arial, sans-serif", size=12, color="#000000"), height=250, margin=dict(l=0, r=6, t=10, b=0), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", bargap=0.18, showlegend=False)
            figure.update_xaxes(showgrid=False, title_text="Bậc", tickfont=dict(color="#10172b", size=12))
            figure.update_yaxes(gridcolor="#e8eef0", zerolinecolor="#dce5e9", title_text="Thành tiền (VNĐ)", tickformat="~s")
            st.plotly_chart(figure, width="stretch", alt="Chi phí thực tế tính theo từng bậc từ mức điện đã nhập")
        else:
            st.info("Nhập sản lượng lớn hơn 0 kWh để xem chi phí theo từng bậc.")

    rows_by_tier = {row["Bậc"]: row for row in bill["tier_details"]}
    rows = [
        rows_by_tier.get(tier["name"], {
            "Bậc": tier["name"], "Đơn giá (đ/kWh)": tier["rate"],
            "Điện sử dụng (kWh)": 0.0, cost_column: 0.0, "Ghi chú": tier["desc"],
        })
        for tier in EVN_TIERS
    ]
    with st.container(border=True, key="bill_table"):
        st.subheader(":material/table_chart: Bảng kê chi tiết 6 bậc thang", anchor=False)
        st.dataframe(pd.DataFrame(rows).style.format({"Đơn giá (đ/kWh)": "{:,.0f}", "Điện sử dụng (kWh)": "{:,.2f}", cost_column: "{:,.0f}"}), hide_index=True, width="stretch", alt="Đơn giá, điện đã dùng và thành tiền theo sáu bậc")
