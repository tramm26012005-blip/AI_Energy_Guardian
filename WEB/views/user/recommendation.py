from src.admin_appearance import apply_admin_appearance
from datetime import datetime
from html import escape

import streamlit as st

from src.recommendation import get_smart_recommendations

st.html("""
<style>
[data-testid="stMainBlockContainer"]:has(.st-key-rec_header) {
    max-width: 1680px !important; margin-top: 0 !important;
    padding: .75rem clamp(1rem, 2vw, 2rem) 1.5rem !important;
}
[data-testid="stAppViewContainer"]:has(.st-key-rec_header) { background: #f6f9f9 !important; }
.st-key-rec_header h1 { color: #102338; font-size: clamp(1.65rem, 3vw, 2.6rem); padding: 0; }
.st-key-rec_controls, .st-key-rec_advice, .st-key-rec_guide {
    background: #fff; border: 1px solid #dce9e3 !important;
    border-radius: 18px !important; padding: 16px 18px !important;
    box-shadow: 0 2px 5px #143c2110;
}
.st-key-rec_controls label { font-weight: 650; }
.rec-alert {
    display: flex; align-items: flex-start; gap: 14px; padding: 12px 18px;
    border-radius: 12px; color: #163f78; background: #e6f1fd;
}
.rec-alert.warning { background: #fff5d9; color: #943700; }
.rec-alert.danger { background: #fde9e9; color: #982a2a; }
.rec-alert.success { background: #e8f6e8; color: #17603a; }
.rec-alert-icon { flex: 0 0 2rem; font-size: 1.6rem; }
.rec-alert h4 { margin: 0 0 3px; padding: 0; color: inherit; font-size: 1.18rem; }
.rec-alert p { margin: 0; color: #15283a; }
.st-key-rec_fridge, .st-key-rec_ac, .st-key-rec_standby {
    background: linear-gradient(#e9f6e1 0 38px, #f9fcfa 38px);
    border: 1px solid #dce9df !important; border-radius: 12px !important;
    padding: 8px 14px !important;
}
.st-key-rec_guide strong { color: #145331; }
.st-key-rec_guide ul { margin-top: .65rem; margin-bottom: .1rem; }
</style>
""")

apply_admin_appearance()

with st.container(key="rec_page", gap="small"):
    with st.container(key="rec_header", gap="xsmall"):
        st.title("💡 Đề xuất tiết kiệm điện từ AI", anchor=False)
        st.caption("Khuyến nghị dựa trên khung giờ, loại ngày và mức tiêu thụ bạn chọn.")

    with st.container(border=True, key="rec_controls"):
        now = datetime.now()
        col1, col2 = st.columns(2)

        with col1:
            hour = st.slider("Khung giờ áp dụng:", 0, 23, now.hour)
            day_type = st.radio("Loại ngày:", ["Ngày làm việc (Thứ 2 - Thứ 6)", "Ngày nghỉ cuối tuần (Thứ 7 - Chủ Nhật)"], horizontal=True)
            is_weekend = ("cuối tuần" in day_type.lower())

        with col2:
            current_wh = st.slider("Mức tiêu thụ hiện tại (Wh):", 20.0, 500.0, 110.0, step=10.0)
            monthly_kwh = st.slider("Tổng điện năng đã dùng trong tháng (kWh):", 50.0, 600.0, 260.0, step=10.0)

    with st.container(border=True, key="rec_advice", gap="small"):
        st.subheader("📋 Lời khuyên dành riêng cho bạn", anchor=False)
        for recommendation in get_smart_recommendations(hour, is_weekend, current_wh, monthly_kwh):
            kind = recommendation["type"]
            tone = kind if kind in {"warning", "danger", "success"} else "info"
            st.html(f"""
            <article class="rec-alert {tone}">
                <span class="rec-alert-icon" aria-hidden="true">{escape(recommendation["icon"])}</span>
                <div>
                    <h4>{escape(recommendation["title"])}</h4>
                    <p>{escape(recommendation["content"])}</p>
                </div>
            </article>
            """)

    with st.container(border=True, key="rec_guide", gap="small"):
        st.subheader("📖 Cẩm nang tiết kiệm năng lượng", anchor=False)
        c1, c2, c3 = st.columns(3)
        c1.container(border=True, key="rec_fridge").markdown("""
        **1. Tủ Lạnh (15% điện gia đình):**
        - Đặt ngăn mát 3°C - 5°C, ngăn đá -18°C.
        - Để nguội thức ăn trước khi cho vào tủ.
        - Đảm bảo gioăng cửa đóng kín khít.
        """)
        c2.container(border=True, key="rec_ac").markdown("""
        **2. Điều Hòa (35 - 45% điện):**
        - Cài đặt 26°C - 27°C kèm bật quạt mát thoang thoảng.
        - Vệ sinh lưới lọc bụi 2 tuần/lần.
        - Kéo kín rèm cửa để tránh nắng chiếu trực tiếp.
        """)
        c3.container(border=True, key="rec_standby").markdown("""
        **3. Thiết Bị Nhiệt & Chế Độ Chờ:**
        - Rút phích cắm TV, sạc pin, máy tính khi không dùng.
        - Bật bình nóng lạnh 15 phút trước khi tắm rồi ngắt.
        - Cắm cơm trước giờ ăn 30 phút, không cắm hâm qua đêm.
        """)
