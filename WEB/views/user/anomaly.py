from src.admin_appearance import apply_admin_appearance
from html import escape
from datetime import datetime, time, timedelta, timezone

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.anomaly_detection import analyze_reading, classify_periods
from src.dataset_stats import get_anomaly_dataset
from src.security_utils import sanitize_csv_frame
import src.database as db

settings = db.get_all_settings()
if settings.get("maintenance_mode", "false").lower() == "true":
    st.info("Chức năng phân tích đang tạm dừng để bảo trì. Quản trị viên có thể tắt chế độ này trong Cài đặt.")
    st.stop()
night_threshold = float(settings.get("anomaly_night_threshold", 250))
surge_threshold = float(settings.get("anomaly_surge_threshold", 600))


LEVEL_NAMES = {"CRITICAL": "Bất thường ban đêm", "WARNING": "Tiêu thụ cao", "ALERT": "Tăng đột biến", "NORMAL": "Trong ngưỡng"}
LEVEL_COLORS = {"CRITICAL": "#dc2626", "WARNING": "#b45309", "ALERT": "#a16207", "NORMAL": "#07865f"}


def reset_inputs():
    for name, value in st.session_state["anomaly_defaults"].items():
        st.session_state[name] = value
    st.session_state.pop("anomaly_report", None)


st.html("""
<style>
[data-testid="stMainBlockContainer"]:has(.st-key-anomaly_page) {
    padding-top: 1rem !important; margin-top: 0 !important; max-width: none !important;
    padding-left: 1rem !important; padding-right: 1rem !important;
}
.st-key-anomaly_page { gap: 8px !important; color: #10201c; }
.st-key-anomaly_page h3 { font-size: 1.05rem; padding: 0 0 12px; color: #10201c; }
.anomaly-heading { padding: 16px 20px; border-radius: 18px;
    background: linear-gradient(110deg, #fff 30%, #e0f3e6); border: 1px solid #dbece3; }
.anomaly-heading h1 { font-size: clamp(1.5rem, 2.4vw, 2.15rem); color: #10201c; margin: 0 0 4px; line-height: 1.25; }
.anomaly-heading p { color: #263c35; font-size: .9rem; margin: 0; }
.anomaly-kpi { min-height: 108px; height: 100%; padding: 16px; border: 1px solid #dce9e5;
    border-radius: 16px; background: #fff; box-shadow: 0 3px 12px #163e2910;
    display: flex; gap: 12px; align-items: center; box-sizing: border-box; }
.anomaly-kpi .symbol { font: 30px "Material Symbols Rounded"; font-feature-settings: "liga";
    background: #e3f6eb; color: #07865f; border-radius: 50%; padding: 10px; }
.anomaly-kpi small { display: block; font-size: .8rem; color: #263c35; }
.anomaly-kpi strong { display: block; font-size: 1.3rem; color: #10201c; line-height: 1.4; }
.anomaly-kpi .detail { font-size: .75rem; color: #263c35; }
.st-key-anomaly_page [data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"] {
    background: linear-gradient(110deg, #20bc37, #008b23) !important;
    color: white !important; border: none; min-height: 46px; border-radius: 10px;
}
.st-key-anomaly_advice { background: linear-gradient(120deg, #fff, #edfbed) !important; }
.st-key-anomaly_page [data-testid="stAlert"] {
    border-radius: 12px;
    padding: 10px 14px;
    margin-block: 0 !important;
}
.anomaly-kpi:nth-child(1) { border-radius: 18px; }
.anomaly-kpi .status-value { display: inline-block; padding: 5px 12px; border-radius: 8px; font-size: 1.1rem; }
.st-key-anomaly_controls, .st-key-anomaly_chart, .st-key-anomaly_advice, .st-key-anomaly_history {
    border-radius: 16px !important; border: 1px solid #dce9e5 !important;
    background: #fff; box-shadow: 0 3px 12px #163e2910;
}
.st-key-anomaly_page [data-testid="stForm"] { border: 0; padding: 0; }
.anomaly-recommendation { display: flex; gap: 9px; margin-bottom: 10px; font-size: .88rem; color: #10201c; }
.anomaly-recommendation span { color: #059669; font-weight: 800; }
</style>
""")

apply_admin_appearance()

with st.container(key="anomaly_page"):
    st.html("""<div class="anomaly-heading">
    <h1>Phân tích &amp; cảnh báo tiêu thụ bất thường</h1>
    <p>Theo dõi dữ liệu thực tế, so sánh với kỳ liền trước và kiểm tra các tình huống sử dụng điện.</p>
    </div>""")
    kpi_slot = st.container()
    left, right = st.columns([1, 1.45], gap="small")
    with left:
        with st.container(border=True, height="stretch", key="anomaly_controls"):
            st.subheader(":material/science: Thử nghiệm kiểm tra bất thường")
            mode = st.radio("Chế độ phân tích", ["Dữ liệu trong source", "Thử nghiệm tùy chỉnh"], key="anomaly_mode", horizontal=True)
            manual = mode == "Thử nghiệm tùy chỉnh"
            now = datetime.now(timezone(timedelta(hours=7))).replace(tzinfo=None)
            latest = now.replace(minute=(now.minute // 10) * 10, second=0, microsecond=0) - timedelta(minutes=10)
            origin = "Dữ liệu nguồn Household"
            if manual:
                origin = st.radio("Nguồn số liệu nhập", ["Tình huống giả định", "Số đo thực nhập tay"], key="anomaly_input_origin")
                presets = {
                    "Tự nhập": (110.0, 105.0, None),
                    "Ban đêm · 02:00 · 380 Wh": (380.0, 52.0, 2),
                    "Tải cao · 18:00 · 720 Wh": (720.0, 190.0, 18),
                    "Thông thường · 10:00 · 110 Wh": (110.0, 105.0, 10),
                }
                scenario = "Tự nhập"
                if origin == "Tình huống giả định":
                    scenario = st.selectbox("Kịch bản kiểm tra nhanh", list(presets), key="anomaly_custom_scenario")
                actual, expected, preset_hour = presets[scenario]
                setup = (mode, origin, scenario)
                if st.session_state.get("anomaly_custom_setup") != setup:
                    st.session_state["anomaly_custom_setup"] = setup
                    st.session_state["anomaly_custom_date"] = latest.date()
                    st.session_state["anomaly_custom_hour"] = latest.hour if preset_hour is None else preset_hour
                    st.session_state["anomaly_custom_minute"] = latest.minute if preset_hour is None else 0
                    st.session_state["anomaly_actual"] = actual if origin == "Tình huống giả định" else 0.0
                    st.session_state["anomaly_expected"] = expected if origin == "Tình huống giả định" else 0.0
                    st.session_state.pop("anomaly_report", None)
                previous_clock = st.session_state.get("anomaly_custom_time", latest.time())
                st.session_state.setdefault("anomaly_custom_hour", previous_clock.hour)
                st.session_state.setdefault("anomaly_custom_minute", (previous_clock.minute // 10) * 10)
                date_column, hour_column, minute_column = st.columns([2, 1, 1], gap="small", vertical_alignment="bottom")
                with date_column:
                    day = st.date_input("Ngày bắt đầu chu kỳ", key="anomaly_custom_date", format="DD/MM/YYYY")
                with hour_column:
                    selected_hour = st.selectbox("Giờ", range(24), format_func=lambda value: f"{value:02d}", key="anomaly_custom_hour")
                with minute_column:
                    selected_minute = st.selectbox("Phút", [0, 10, 20, 30, 40, 50], format_func=lambda value: f"{value:02d}", key="anomaly_custom_minute")
                clock = time(selected_hour, selected_minute)
                period = pd.Timestamp(datetime.combine(day, clock))
                st.caption(f"Giờ Việt Nam · Chu kỳ: {period:%d/%m/%Y %H:%M} → {period + pd.Timedelta(minutes=10):%d/%m/%Y %H:%M}. Mặc định Tự nhập chọn chu kỳ vừa kết thúc.")
                expected_basis = st.selectbox("Cơ sở mức kỳ vọng", ["Giá trị giả định", "Số đo chu kỳ liền trước"] if origin == "Tình huống giả định" else ["Số đo chu kỳ liền trước", "Giá trị tham chiếu nhập tay"], key="anomaly_expected_basis")
                if origin == "Số đo thực nhập tay":
                    st.caption("Nhập điện năng Wh của đủ 10 phút đã kết thúc. Mức kỳ vọng cũng do bạn nhập; hệ thống chưa kết nối công tơ hoặc tự xác minh số đo.")
                else:
                    st.caption("Các giá trị dùng để thử quy tắc, không được coi là số đo thực tế.")
                defaults = {"anomaly_actual": actual if origin == "Tình huống giả định" else 0.0,
                            "anomaly_expected": expected if origin == "Tình huống giả định" else 0.0}
            else:
                st.session_state.pop("anomaly_custom_setup", None)
                try:
                    source = get_anomaly_dataset()
                except (OSError, ValueError, pd.errors.ParserError) as error:
                    st.error(f"Không thể đọc dữ liệu điện hộ gia đình: {error}")
                    st.stop()
                records = classify_periods(source, night_threshold, surge_threshold)
                if records.empty:
                    st.warning("Chưa có hai chu kỳ 10 phút đầy đủ, liên tiếp để phân tích.")
                    st.stop()
                dates = sorted(set(records.index.date))
                day = st.selectbox("Ngày dữ liệu", dates, index=len(dates)-1, format_func=lambda d: d.strftime("%d/%m/%Y"), key="anomaly_day")
                day_records = records.loc[records.index.date == day]
                if st.session_state.get("anomaly_period") not in day_records.index:
                    st.session_state["anomaly_period"] = day_records.index[-1]
                period = st.selectbox("Chu kỳ 10 phút", list(day_records.index), index=None,
                                      format_func=lambda t: t.strftime("%H:%M"), key="anomaly_period")
                reading = day_records.loc[period]
                defaults = {"anomaly_actual": float(reading["actual_wh"]), "anomaly_expected": float(reading["expected_wh"])}
                scenario = "Dữ liệu nguồn"
                expected_basis = "Số đo chu kỳ liền trước"
            selection = (str(period), mode, origin, scenario, expected_basis)
            st.session_state["anomaly_defaults"] = defaults
            if st.session_state.get("anomaly_selection") != selection:
                st.session_state["anomaly_selection"] = selection
                if not manual:
                    reset_inputs()
                else:
                    st.session_state.pop("anomaly_report", None)
            with st.form("anomaly_input_form", border=False):
                actual_column, expected_column = st.columns(2)
                with actual_column:
                    st.number_input("Thực tế (Wh/10 phút)" if origin != "Tình huống giả định" else "Điện năng giả định (Wh/10 phút)", min_value=0.0, step=10.0, key="anomaly_actual", disabled=not manual)
                with expected_column:
                    st.number_input("Kỳ vọng (Wh/10 phút)", min_value=0.0, step=10.0, key="anomaly_expected", disabled=not manual)
                buttons = st.columns(2)
                with buttons[0]:
                    submitted = st.form_submit_button("Phân tích ngay", type="primary", width="stretch")
                with buttons[1]:
                    st.form_submit_button("Đặt lại", on_click=reset_inputs, width="stretch")
            if submitted:
                if period.minute % 10 or period.second or period.microsecond:
                    st.error("Giờ bắt đầu phải ở mốc 10 phút: 00, 10, 20, 30, 40 hoặc 50.")
                    st.stop()
                if manual and origin == "Số đo thực nhập tay" and period + pd.Timedelta(minutes=10) > now:
                    st.error("Số đo thực phải thuộc chu kỳ 10 phút đã kết thúc. Hãy chọn lại ngày giờ hoặc dùng Tình huống giả định.")
                    st.stop()
            if submitted or (not manual and "anomaly_report" not in st.session_state):
                st.session_state["anomaly_report"] = {
                    "actual": st.session_state["anomaly_actual"], "expected": st.session_state["anomaly_expected"],
                    "hour": int(period.hour), "lights": 0.0, "period": str(period), "origin": origin,
                    "expected_basis": expected_basis}
            if "anomaly_report" not in st.session_state:
                st.info("Nhập số liệu rồi nhấn Phân tích ngay để xem kết quả.")
                st.stop()
            report = st.session_state["anomaly_report"]
            res = analyze_reading(report["actual"], report["expected"], report["hour"], report["lights"], night_threshold, surge_threshold)
            if manual and submitted:
                account = (st.session_state.get("user") or {}).get("username", "")
                entries = st.session_state.setdefault("anomaly_manual_entries", [])
                entries.append({"Tài khoản": account, "Thời điểm": period, "Nguồn": origin,
                                "Cơ sở kỳ vọng": expected_basis, "Thực tế / giả định (Wh)": report["actual"],
                                "Kỳ vọng (Wh)": report["expected"], "Lệch (Wh)": res["delta_wh"],
                                "Trạng thái": LEVEL_NAMES[res["level"]]})
                st.success("Đã phân tích và giữ kết quả trong phiên này. Bạn có thể tải CSV bên dưới.")
            st.caption(f"Nguồn: {report['origin']}. Kỳ vọng: {report['expected_basis']}. Phân loại theo luật, không đánh giá độ chính xác mô hình AI.")

    with kpi_slot:
        delta = res["delta_wh"]
        percent = res["delta_percent"]
        difference = f"{percent:+.2f}% so với kỳ vọng" if percent is not None else "Không tính % vì kỳ vọng bằng 0"
        cards = [
            ("bolt", "Tiêu thụ đang phân tích", f"{report['actual']:.2f} Wh", "Trong chu kỳ 10 phút"),
            ("bar_chart", "Mức kỳ vọng", f"{report['expected']:.2f} Wh", report["expected_basis"] if manual else "Chu kỳ đầy đủ liền trước"),
            ("difference", "Độ lệch", f"{delta:+.2f} Wh", difference),
            ("verified_user", "Trạng thái", LEVEL_NAMES[res["level"]], period.strftime("%d/%m/%Y %H:%M")),
        ]
        for column, (icon, title, value, detail) in zip(st.columns(4, gap="small"), cards):
            with column:
                is_status = title == "Trạng thái"
                color = LEVEL_COLORS[res["level"]] if is_status or title == "Độ lệch" else "#10201c"
                backgrounds = {"bolt": "#e9fae9", "bar_chart": "#e5f3ff", "difference": "#fff4da", "verified_user": "#e9fae9"}
                card_backgrounds = {"bolt": "#e4f6e9", "bar_chart": "#e4f2ff", "difference": "#fff4d8", "verified_user": "#e1f4ed"}
                card_borders = {"bolt": "#b5dfbf", "bar_chart": "#b9d9f4", "difference": "#ecd69b", "verified_user": "#afd8c8"}
                value_class = ' class="status-value"' if is_status else ""
                value_background = f"background:{color}18;" if is_status else ""
                st.html(f'<div class="anomaly-kpi" style="background:linear-gradient(120deg,#fff,{card_backgrounds[icon]});border-color:{card_borders[icon]}"><span class="symbol" style="background:{backgrounds[icon]}" aria-hidden="true">{icon}</span><div><small>{title}</small><strong{value_class} style="color:{color};{value_background}">{escape(value)}</strong><div class="detail">{escape(detail)}</div></div></div>')

    with right:
        with st.container(border=True, height="stretch", key="anomaly_chart"):
            st.subheader(":material/monitoring: Tiêu thụ thực tế và mức kỳ vọng")
            if manual:
                figure = go.Figure()
                figure.add_bar(x=["Kỳ vọng", "Điện năng nhập"], y=[report["expected"], report["actual"]],
                               text=[f"{report['expected']:.2f} Wh", f"{report['actual']:.2f} Wh"], textposition="auto")
                figure.update_layout(height=400, yaxis_title="Wh / 10 phút", yaxis_rangemode="tozero",
                                     title=f"{period:%d/%m/%Y %H:%M} · {origin}", showlegend=False)
                st.plotly_chart(figure, width="stretch", config={"displayModeBar": False},
                                alt="So sánh điện năng nhập tay với kỳ vọng của một chu kỳ 10 phút")
                st.caption("Chỉ hiển thị hai giá trị của chu kỳ nhập. Chưa có lịch sử đo mới; không ghép với dữ liệu Household cũ.")
            else:
                window = pd.date_range(end=period, periods=12, freq="10min")
                chart = source.reindex(window).copy()
                figure = go.Figure()
                figure.add_scatter(x=chart.index, y=chart["actual_wh"], name="Thực tế",
                                   mode="lines+markers", line=dict(color="#079647", width=2.5),
                                   fill="tozeroy", fillcolor="rgba(34,197,94,.10)", connectgaps=False)
                figure.add_scatter(x=chart.index, y=chart["expected_wh"], name="Kỳ vọng (kỳ trước)",
                                   mode="lines+markers", line=dict(color="#2196f3", width=2, dash="dash"), connectgaps=False)
                figure.add_scatter(x=[period], y=[report["actual"]], name="Đang phân tích", mode="markers",
                                   marker=dict(size=12, color=LEVEL_COLORS[res["level"]], line=dict(color="white", width=2)), showlegend=False)
                figure.update_layout(height=400, margin=dict(l=66, r=16, t=16, b=65),
                                     font=dict(family="Segoe UI, Arial, sans-serif", size=12, color="#10201c"),
                                     paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                                     yaxis=dict(title="Wh / 10 phút", rangemode="tozero", gridcolor="#e1e9ed", automargin=True),
                                     xaxis=dict(tickformat="%H:%M", title=None, showgrid=False),
                                     legend=dict(orientation="h", x=.5, xanchor="center", y=-.18), hovermode="x unified")
                st.plotly_chart(figure, width="stretch", theme=None, config={"displayModeBar": False}, alt="Điện năng nguồn và kỳ vọng trong 12 chu kỳ gần thời điểm chọn")
                st.caption("12 chu kỳ gần thời điểm chọn. Khoảng trống biểu thị chu kỳ không đủ dữ liệu. Kỳ vọng được cập nhật sau từng chu kỳ.")
    alert_text = f"**{res['status']}** — {res['explanation']}"
    if res["level"] == "CRITICAL":
        st.error(alert_text, icon=":material/notification_important:")
    elif res["level"] in ("WARNING", "ALERT"):
        st.warning(alert_text, icon=":material/warning:")
    else:
        st.success(alert_text, icon=":material/check_circle:")

    advice, history = st.columns([1, 1.45], gap="small")
    with advice:
        with st.container(border=True, height="stretch", key="anomaly_advice"):
            st.subheader(":material/lightbulb: Khuyến nghị xử lý")
            for item in (res["recommendation"], res["cause"], "Theo dõi các chu kỳ tiếp theo và kiểm tra tính đầy đủ của số liệu đo."):
                st.html(f'<div class="anomaly-recommendation"><span>✓</span><div>{escape(item)}</div></div>')
            st.caption("Đây là cảnh báo theo ngưỡng tiêu thụ, chưa phải chẩn đoán rò rỉ điện hoặc sự cố thiết bị.")
    with history:
        with st.container(border=True, height="stretch", key="anomaly_history"):
            if manual:
                st.subheader(":material/history: Kết quả nhập tay trong phiên")
                account = (st.session_state.get("user") or {}).get("username", "")
                entries = [row for row in st.session_state.get("anomaly_manual_entries", []) if row["Tài khoản"] == account]
                display = pd.DataFrame(entries).iloc[::-1].reset_index(drop=True)
                if not display.empty:
                    st.dataframe(display, hide_index=True, width="stretch", alt="Kết quả cảnh báo nhập tay kèm thời điểm và nguồn giả định hoặc số đo thực")
                    st.download_button("Tải kết quả nhập tay (CSV)", sanitize_csv_frame(display).to_csv(index=False).encode("utf-8-sig"),
                                       "canh_bao_nhap_tay.csv", "text/csv", key="anomaly_manual_export")
                st.caption("Chỉ giữ trong phiên hiện tại, không ghi vào dữ liệu nguồn hoặc lịch sử dự đoán. Mất khi phiên kết thúc; tải CSV để lưu lại.")
            else:
                st.subheader(":material/history: Lịch sử cảnh báo từ source")
                level = st.selectbox("Lọc trạng thái", ["Tất cả", "Chỉ cảnh báo", *LEVEL_NAMES.values()], key="anomaly_history_level")
                history_rows = day_records.loc[:period].copy()
                if level == "Chỉ cảnh báo":
                    history_rows = history_rows[history_rows["level"] != "NORMAL"]
                elif level != "Tất cả":
                    history_rows = history_rows[history_rows["level"].map(LEVEL_NAMES) == level]
                history_rows = history_rows.sort_index(ascending=False)
                display = history_rows.reset_index().rename(columns={"period": "Thời điểm", "actual_wh": "Thực tế (Wh)", "expected_wh": "Kỳ vọng (Wh)", "delta_wh": "Lệch (Wh)", "delta_percent": "Lệch (%)", "level": "Trạng thái"})
                display["Trạng thái"] = display["Trạng thái"].map(LEVEL_NAMES)
                display = display[["Thời điểm", "Thực tế (Wh)", "Kỳ vọng (Wh)", "Lệch (Wh)", "Lệch (%)", "Trạng thái"]]
                show_all = st.toggle("Xem tất cả chu kỳ trong ngày đến thời điểm chọn", key="anomaly_show_all")
                if display.empty:
                    st.info("Không có chu kỳ khớp bộ lọc trong khoảng đã chọn.")
                else:
                    st.dataframe(display if show_all else display.head(5), hide_index=True, width="stretch", alt="Các chu kỳ dữ liệu nguồn và trạng thái cảnh báo đã lọc",
                                 column_config={"Thời điểm": st.column_config.DatetimeColumn(format="DD/MM/YYYY HH:mm"),
                                                **{name: st.column_config.NumberColumn(format="%.2f") for name in display.columns[1:5]}})
                    st.download_button("Tải kết quả ngày (CSV)", sanitize_csv_frame(display).to_csv(index=False).encode("utf-8-sig"),
                                       f"canh_bao_{day}.csv", "text/csv", key="anomaly_export")
                st.caption("Kết quả tính từ bản ghi nguồn trong ngày được chọn. Kịch bản nhập thử không ghi vào lịch sử nguồn.")
    st.caption(f"Quy tắc: từ {night_threshold:g} Wh lúc 00:00–05:59; từ {surge_threshold:g} Wh; hoặc cao hơn kỳ vọng trên 100 Wh. "
               "Giờ phân loại lấy từ thời điểm bắt đầu chu kỳ. Dữ liệu nguồn cần đủ 10 số đo theo phút và kỳ trước liên tiếp; số nhập tay do người dùng chịu trách nhiệm về nguồn và đơn vị.")
