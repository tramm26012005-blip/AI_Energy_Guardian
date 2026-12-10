from src.admin_appearance import apply_admin_appearance
from html import escape
import sqlite3

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import src.database as db
from src.security_utils import sanitize_csv_frame

user = st.session_state.get("user") or {}
username = user.get("username", "")
is_admin = user.get("role") == "admin"
if not username:
    st.info("Vui lòng đăng nhập để xem lịch sử dự đoán.")
    st.stop()
try:
    predictions = db.get_all_predictions() if is_admin else db.get_user_predictions(username)
except sqlite3.Error as error:
    st.error(f"Không thể đọc lịch sử dự đoán: {error}")
    st.stop()

st.html("""
<style>
[data-testid="stMainBlockContainer"]:has(.st-key-history_page) {
    max-width: none !important; margin-top: 0 !important; padding: 1rem 1rem 2rem !important;
}
.st-key-history_page { gap: 16px !important; }
.history-header { display: flex; align-items: center; gap: 14px; padding: 16px 20px; border-radius: 18px;
    background: radial-gradient(at top right, #c4efcd, transparent 42%), linear-gradient(110deg, #fff, #f1faf6); }
.history-header h1 { font-size: clamp(1.6rem, 2.3vw, 2.2rem); line-height: 1.2; margin: 0 0 6px; color: #102336; }
.history-header p { font-size: .92rem; margin: 0; color: #263c43; }
.history-symbol { font: 28px "Material Symbols Rounded"; font-feature-settings: "liga"; color: #07954d; }
.history-header .history-symbol { font-size: 48px; }
.history-kpi { display: flex; align-items: center; gap: 16px; padding: 18px 22px;
    border: 1px solid #e2ece8; border-radius: 18px; height: 100%; min-height: 110px;
    box-sizing: border-box; box-shadow: 0 3px 12px #143b2510; }
.history-kpi small { color: #102336; font-weight: 650; }
.history-kpi strong { color: #087d30; display: block; font-size: 1.8rem; line-height: 1.3; }
.history-kpi .history-symbol { font-size: 36px; border-radius: 50%; padding: 12px; background: #ffffff88; }
.history-kpi .detail { font-size: .76rem; color: #263c43; }
.st-key-history_chart, .st-key-history_table { background: #fff; border-radius: 18px !important;
    border: 1px solid #e0ebe7 !important; box-shadow: 0 4px 14px #143b2510; }
.history-section { display: flex; align-items: center; gap: 10px; margin-bottom: 10px; }
.history-section h2 { font-size: 1.35rem; color: #102336; margin: 0; padding: 0; }
.history-table-scroll { overflow-x: auto; border: 1px solid #dfebe4; border-radius: 10px; }
.history-table { width: 100%; border-collapse: collapse; font-size: .88rem; color: #102336; }
.history-table th { padding: 10px 12px; text-align: left; background: linear-gradient(#eefbec, #d5f0db);
    border-bottom: 1px solid #d2e5d8; white-space: nowrap; font-weight: 750; }
.history-table td { padding: 10px 12px; border-bottom: 1px solid #e8eef0; white-space: nowrap; }
.history-table tbody tr:nth-child(even) { background: #f7fafc; }
.history-table tbody tr:last-child td { border-bottom: none; }
.history-badge { display: inline-block; padding: 4px 10px; border-radius: 999px;
    background: #e3f8df; color: #15752e; font-weight: 700; }
.history-badge.alert { background: #ffe4e5; color: #b4232b; }
.history-badge.unknown { background: #edf1f5; color: #475569; }
.st-key-history_table button { border-radius: 10px; }
.st-key-history_chart .spikeline {
    display: none !important;
    stroke: transparent !important;
}
</style>
""")

apply_admin_appearance()

with st.container(key="history_page"):
    title = "Lịch sử dự đoán toàn hệ thống" if is_admin else "Lịch sử dự đoán của bạn"
    st.html(f'<div class="history-header"><span class="history-symbol" aria-hidden="true">schedule</span><div><h1>{title}</h1><p>Theo dõi kết quả dự đoán, tra cứu các lần cảnh báo và tải lịch sử đã lưu.</p></div></div>')
    if not predictions:
        st.info("Chưa có lượt dự đoán nào được lưu trong phạm vi tài khoản này.")
        st.stop()
    history = pd.DataFrame(predictions)
    if not is_admin:
        history["username"] = username
    history["predicted_wh"] = pd.to_numeric(history["predicted_wh"], errors="coerce")
    history["parsed_time"] = pd.to_datetime(history["timestamp"], errors="coerce")
    statuses = history["anomaly_status"].fillna("Chưa xác định").astype(str)
    history["is_abnormal"] = statuses.str.contains("cảnh báo|bất thường|nguy hiểm|tải cao", case=False, regex=True)
    history["anomaly_status"] = statuses
    total = history["predicted_wh"].sum(min_count=1)
    mean = history["predicted_wh"].mean()
    cards = [("bar_chart", "Tổng số lượt dự đoán", f"{len(history):,}", "Trong phạm vi tài khoản đang xem", "#e0f8e6"),
             ("bolt", "Tổng các giá trị dự đoán", f"{total:,.2f} Wh", f"Trung bình {mean:,.2f} Wh / lượt", "#dff3ff"),
             ("warning", "Số lượt có cảnh báo", f"{int(history['is_abnormal'].sum()):,}", "Theo trạng thái ghi nhận khi dự đoán", "#eee7ff")]
    for column, (icon, label, value, detail, color) in zip(st.columns(3, gap="small"), cards):
        with column:
            st.html(f'<div class="history-kpi" style="background:linear-gradient(120deg,#fff,{color})"><span class="history-symbol" aria-hidden="true">{icon}</span><div><small>{label}</small><strong>{value}</strong><div class="detail">{detail}</div></div></div>')

    with st.container(border=True, key="history_chart"):
        st.html('<div class="history-section"><span class="history-symbol" aria-hidden="true">show_chart</span><h2>Diễn biến điện năng dự đoán qua các lần phân tích</h2></div>')
        st.markdown("**Lịch sử mức tiêu thụ dự đoán (Wh)**")
        plotted = history.dropna(subset=["parsed_time", "predicted_wh"]).sort_values(["parsed_time", "id"]).tail(200)
        if plotted.empty:
            st.info("Chưa có bản ghi đủ thời gian và giá trị để vẽ biểu đồ.")
        else:
            figure = go.Figure()
            positions = list(range(len(plotted)))
            values = plotted["predicted_wh"].tolist()
            figure.add_scatter(
                x=[-.4, *positions], y=[0, *values], mode="lines", line=dict(width=0),
                fill="tozeroy", fillgradient=dict(type="vertical", colorscale=[
                    [0, "rgba(70,200,51,.02)"], [1, "rgba(70,200,51,.48)"]]),
                hoverinfo="skip", showlegend=False,
            )
            figure.add_scatter(
                x=positions, y=values, name="Dự đoán", mode="lines+markers",
                line=dict(color="#079b18", width=3),
                marker=dict(size=9, color="#f7fff5", line=dict(color="#079b18", width=2)),
                customdata=plotted[["username", "timestamp", "id"]].astype(str).values,
                hovertemplate="%{customdata[1]}<br>Tài khoản: %{customdata[0]}<br>Lượt #%{customdata[2]}<br>Dự đoán: %{y:.2f} Wh<extra></extra>",
            )
            maximum, minimum = max(values), min(values)
            figure.add_shape(
                type="line", xref="x", yref="y",
                x0=-.4, x1=positions[0], y0=0, y1=values[0],
                line=dict(color="#079b18", width=3), layer="below",
            )
            annotations = []
            # Keep labels legible with large histories; hover still exposes every record.
            label_step = max(1, (len(values)+19)//20)
            for index, value in enumerate(values):
                extreme = value in (maximum, minimum)
                if index % label_step and not extreme and index != len(values)-1:
                    continue
                annotations.append(dict(x=index, y=value, text=f"<b>{value:.1f}</b>",
                                        showarrow=False, yshift=21,
                                        bgcolor="#078d27" if extreme else "#f6fafc",
                                        bordercolor="#078d27" if extreme else "#dce7eb",
                                        borderwidth=1, borderpad=4,
                                        font=dict(size=12, color="white" if extreme else "#102336")))
            tick_step = max(1, (len(positions)+9)//10)
            ticks = positions[::tick_step]
            if positions[-1] not in ticks:
                ticks.append(positions[-1])
            figure.update_layout(
                height=260, margin=dict(l=64,r=20,t=32,b=58),
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Segoe UI, Arial, sans-serif", size=12, color="#102336"),
                annotations=annotations,
                xaxis=dict(title="Thời gian phân tích", tickmode="array", tickvals=ticks,
                           ticktext=[plotted.iloc[index]["parsed_time"].strftime("%H:%M<br>%d/%m") for index in ticks],
                           range=[-.4, max(.4, len(positions)-.6)], showgrid=False, automargin=True,
                           showline=True, linecolor="#9daab8", tickfont=dict(size=12, weight=650)),
                yaxis=dict(title="Điện năng (Wh)", range=[0, max(1, maximum*1.25)],
                           gridcolor="#e5edf2", showline=True, linecolor="#9daab8", automargin=True,
                           tickfont=dict(size=12, weight=650)),
                showlegend=False, hovermode="closest", spikedistance=0,
                uirevision="history-without-x-zeroline-v4",
            )
            figure.update_xaxes(showspikes=False, zeroline=False)
            figure.update_yaxes(showspikes=False)
            st.plotly_chart(figure, width="stretch", theme=None,
                            key="history_chart_without_x_zeroline_v4",
                            config={"displaylogo": False, "displayModeBar": True,
                                    "modeBarButtons": [["zoomIn2d", "zoomOut2d", "pan2d"], ["toImage"], ["resetScale2d"]]})
        st.caption("Tối đa 200 lượt gần nhất, xếp theo thời gian và cách đều theo lượt. Rê chuột để xem tài khoản. Mỗi điểm là một lần dự đoán đã lưu.")

    with st.container(border=True, key="history_table"):
        st.html('<div class="history-section"><span class="history-symbol" aria-hidden="true">receipt_long</span><h2>Bảng chi tiết lịch sử</h2></div>')
        options = ["Tất cả", *statuses.drop_duplicates().tolist()]
        if st.session_state.get("history_status") not in options:
            st.session_state["history_status"] = "Tất cả"
        selected = st.selectbox("Lọc theo trạng thái", options, key="history_status", index=None)
        filtered = history if selected=="Tất cả" else history[history["anomaly_status"]==selected]
        filtered = filtered.sort_values("id", ascending=False)
        show_all = st.toggle("Hiển thị tất cả bản ghi đã lọc", key="history_show_all")
        visible = filtered if show_all else filtered.head(25)
        if visible.empty:
            st.info("Không có lượt dự đoán khớp bộ lọc.")
        else:
            rows = []
            for index, row in enumerate(visible.to_dict("records"), 1):
                status_class = "alert" if row["is_abnormal"] else "" if "bình thường" in row["anomaly_status"].lower() else "unknown"
                predicted = f"{row['predicted_wh']:.2f}" if pd.notna(row['predicted_wh']) else "—"
                moment = pd.to_datetime(row["timestamp"],errors="coerce")
                timestamp = moment.strftime("%d/%m/%Y %H:%M:%S") if pd.notna(moment) else str(row["timestamp"])
                values = [index, row["id"], row["username"], timestamp, f"{row['hour']:02d}:00", row["lights"], predicted, "Chờ thực đo"]
                cells = "".join(f'<td>{escape(str(value))}</td>' for value in values)
                rows.append(f'<tr>{cells}<td><span class="history-badge {status_class}">{escape(row["anomaly_status"])}</span></td></tr>')
            headers = "".join(f'<th scope="col">{label}</th>' for label in ["#", "ID", "Username", "Thời gian", "Giờ đầu vào", "Đèn (Wh)", "Dự đoán (Wh)", "Đối soát", "Trạng thái"])
            st.html(f'<div class="history-table-scroll"><table class="history-table"><thead><tr>{headers}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')
        st.caption(f"Hiển thị {len(visible):,} / {len(filtered):,} bản ghi đã lọc. Bản ghi cũ có thể lưu giá trị kỳ trước trong actual_wh, chưa dùng để tính sai số đối soát.")
        export = filtered.drop(columns=["parsed_time", "is_abnormal", "actual_wh"], errors="ignore").copy()
        export["reconciliation_status"] = "Chờ thực đo"
        st.download_button("Tải lịch sử dự đoán (CSV)", sanitize_csv_frame(export).to_csv(index=False).encode("utf-8-sig"),
                           f"lich_su_du_doan_{'he_thong' if is_admin else 'ca_nhan'}.csv", "text/csv",
                           icon=":material/download:", key="history_export")
