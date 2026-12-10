from src.admin_appearance import apply_admin_appearance
import math
from html import escape
from pathlib import Path
import sqlite3

import numpy as np
import plotly.graph_objects as go
import streamlit as st

import src.database as db
from src.model_loader import ALT_MODEL_PATH, CHECKSUM_PATH, MODEL_PATH, load_prediction_model, predict_energy


settings = db.get_all_settings()
if settings.get("maintenance_mode", "false").lower() == "true":
    st.info("Chức năng dự đoán đang tạm dừng để bảo trì. Quản trị viên có thể tắt chế độ này trong Cài đặt.")
    st.stop()


SCENARIOS = {
    "Tùy chỉnh": (12, 10.0, 100.0, 90.0, 80.0, 100.0, 5.0, 4),
    "Nửa đêm": (2, 0.0, 50.0, 50.0, 50.0, 50.0, 3.0, 4),
    "Buổi sáng": (8, 10.0, 110.0, 90.0, 80.0, 100.0, 6.0, 4),
    "Chiều tối": (18, 30.0, 210.0, 180.0, 150.0, 190.0, 8.0, 4),
    "Cuối tuần": (14, 20.0, 240.0, 220.0, 200.0, 180.0, 10.0, 5),
}


@st.cache_resource(show_spinner="Đang nạp pipeline dự đoán…", max_entries=2)
def cached_model(file_signatures, filename):
    return load_prediction_model(filename)


def apply_scenario():
    hour, lights, lag1, lag2, lag6, lag144, temperature, weekday = SCENARIOS[st.session_state["prediction_scenario"]]
    values = {"hour": hour, "lights": lights, "lag1": lag1, "lag2": lag2,
              "lag3": (lag1 + lag2) / 2, "lag4": lag6, "lag5": lag6,
              "lag6": lag6, "lag144": lag144, "temperature": temperature, "humidity": -10.0}
    for name, value in values.items():
        st.session_state[f"prediction_{name}"] = value
        st.session_state[f"prediction_{name}_number"] = value
    st.session_state["prediction_weekday"] = weekday
    st.session_state.pop("prediction_result", None)


def sync_input(source, destination):
    st.session_state[destination] = st.session_state[source]
    st.session_state.pop("prediction_result", None)


def clear_result():
    st.session_state.pop("prediction_result", None)


def numeric_control(label, name, minimum, maximum, step):
    slider_key = f"prediction_{name}"
    number_key = f"{slider_key}_number"
    icon = {"hour": "schedule", "lights": "bolt", "temperature": "device_thermostat", "humidity": "humidity_percentage"}.get(name, "bolt")
    with st.container(key=f"{slider_key}_control", gap="small"):
        st.html(f'<div class="prediction-input-label"><span class="prediction-symbol" aria-hidden="true">{icon}</span><span>{escape(label)}</span></div>')
        slider_column, number_column = st.columns([4, 1], gap="small", vertical_alignment="center")
        with slider_column:
            st.slider(label, minimum, maximum, step=step, key=slider_key, label_visibility="collapsed",
                      on_change=sync_input, args=(slider_key, number_key))
        with number_column:
            st.number_input(label, min_value=minimum, max_value=maximum, step=step, key=number_key,
                            label_visibility="collapsed", on_change=sync_input, args=(number_key, slider_key))


source_domain = st.selectbox("Nguồn mô hình", ["Appliances · nhập thông số", "Household · dữ liệu điện hộ gia đình"], key="prediction_domain")
if source_domain.startswith("Household"):
    from src.household_ui import render_household_prediction
    from src.user_appearance import apply_user_content_scale
    render_household_prediction()
    apply_user_content_scale()
    st.stop()

model_options = {"Pipeline đầy đủ": "full_pipeline.pkl", "Mô hình tốt nhất": "best_model.pkl", "Linear Regression": "linear_regression.pkl", "Random Forest": "random_forest.pkl", "XGBoost": "xgboost.pkl"}
default_model = settings.get("active_prediction_model", "full_pipeline.pkl")
default_index = list(model_options.values()).index(default_model) if default_model in model_options.values() else 0
selected_model = st.selectbox("Mô hình dùng để dự đoán", list(model_options), index=default_index, key="prediction_model_choice", on_change=clear_result)
selected_filename = model_options[selected_model]
signatures = []
for filename in (str(Path(MODEL_PATH).parent / selected_filename), CHECKSUM_PATH):
    path = Path(filename)
    signatures.append((str(path), path.stat().st_mtime_ns, path.stat().st_size) if path.exists() else (str(path), None, None))
try:
    model, is_fallback, model_name = cached_model(tuple(signatures), selected_filename)
except (OSError, ValueError, sqlite3.Error) as error:
    st.error(f"Không thể nạp mô hình: {error}")
    st.stop()

st.html("""
<style>
[data-testid="stMainBlockContainer"]:has(.st-key-prediction_page) {
    padding-top: 1rem !important; margin-top: 0 !important;
    max-width: none !important;
    width: 100% !important;
    padding-left: 1rem !important;
    padding-right: 1rem !important;
}
.st-key-prediction_page { gap: 18px; }
.prediction-banner {
    display: flex; justify-content: space-between; align-items: center; gap: 20px;
    padding: 20px 24px; border-radius: 20px; border: 1px solid #dbede7;
    background: radial-gradient(at top right, #bce7c3, transparent 45%), linear-gradient(110deg, #fff, #eaf8f2);
}
.prediction-banner h1 { margin: 0 0 10px; font-size: clamp(1.5rem, 2.3vw, 2.3rem); color: #0c1d2a; line-height: 1.18; }
.prediction-banner p { margin: 0; color: #263c43; font-size: .95rem; }
.prediction-heading { display: flex; gap: 12px; align-items: center; padding: 12px; margin-bottom: 8px;
    background: linear-gradient(90deg, #dceffa, #f2fafb); border-radius: 12px; color: #10242c; }
.prediction-heading h2 { font-size: 1.2rem; line-height: 1.3; margin: 0; padding: 0; }
.prediction-symbol { font: 30px "Material Symbols Rounded"; font-feature-settings: "liga"; color: #079266; }
.st-key-prediction_environment, .st-key-prediction_lags, .st-key-prediction_output {
    background: #fff; border-radius: 18px !important; border: 1px solid #dce9ee !important;
    box-shadow: 0 4px 16px #123a2710;
}
.st-key-prediction_environment p, .st-key-prediction_lags p { color: #152b33; }
.st-key-prediction_lags .prediction-heading { background: linear-gradient(90deg, #ddf5ed, #f0faf8); }
.st-key-prediction_submit button {
    background: linear-gradient(105deg, #27ae40, #008660) !important;
    border: 0 !important; border-radius: 14px !important; min-height: 56px;
    color: white !important; box-shadow: 0 4px 12px #00866025;
}
.st-key-prediction_submit button p { font-size: 1.1rem; font-weight: 750; }
</style>
""")

apply_admin_appearance()

with st.container(key="prediction_page"):
    st.html("""<div class="prediction-banner"><span class="prediction-symbol prediction-logo" aria-hidden="true">bolt</span><div>
    <h1>Dự đoán điện năng tiêu thụ bằng AI</h1>
    <p>Nhập thông số môi trường và lịch sử sử dụng để dự báo điện năng trong 10 phút tiếp theo.</p>
    </div></div>""")
    if is_fallback:
        st.error("Không nạp được mô hình đã chọn: kiểm tra tệp, checksum, phiên bản thư viện và đặc trưng đầu vào. Dự đoán tạm khóa; không dùng kết quả ngẫu nhiên.")
    else:
        estimator = model.steps[-1][1] if hasattr(model, "steps") else model
        with st.container(key="prediction_model_status"):
            st.caption(f"Tệp đang sử dụng: {selected_filename}")
            st.success(f"Pipeline sẵn sàng · {type(estimator).__name__} · 15 đặc trưng đầu vào · Tệp khớp checksum", icon=":material/check_circle:")
    st.html(f'<div class="prediction-version">Mô hình hiện tại <strong>{escape(selected_model)}</strong></div>')
    st.caption("Pipeline hiện tại dùng bộ Appliances và thông số nhập tay. Tập điện hộ gia đình trong source thiếu các biến môi trường cần thiết để tự điền toàn bộ đầu vào. Các kịch bản bên dưới là giá trị thử.")

    st.subheader(":material/tune: Chọn nhanh kịch bản tiêu thụ")
    if "prediction_scenario" not in st.session_state:
        st.session_state["prediction_scenario"] = "Tùy chỉnh"
        apply_scenario()
    st.radio("Kịch bản", list(SCENARIOS), horizontal=True, key="prediction_scenario", on_change=apply_scenario)

    environment, lags = st.columns(2, gap="small")
    with environment:
        with st.container(border=True, height="stretch", key="prediction_environment"):
            st.html('<div class="prediction-heading"><span class="prediction-symbol" aria-hidden="true">eco</span><h2>Môi trường &amp; điều kiện sử dụng</h2></div>')
            numeric_control("Giờ trong ngày", "hour", 0, 23, 1)
            st.selectbox("Thứ trong tuần", range(7), key="prediction_weekday",
                         format_func=lambda day: ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ Nhật"][day], on_change=clear_result)
            numeric_control("Điện năng đèn chiếu sáng (Wh / 10 phút)", "lights", 0.0, 70.0, 1.0)
            numeric_control("Chênh lệch nhiệt độ trong / ngoài (°C)", "temperature", -5.0, 15.0, 0.5)
            numeric_control("Chênh lệch độ ẩm trong / ngoài (%)", "humidity", -30.0, 30.0, 1.0)
    with lags:
        with st.container(border=True, height="stretch", key="prediction_lags"):
            st.html('<div class="prediction-heading"><span class="prediction-symbol" aria-hidden="true">monitoring</span><h2>Lịch sử tiêu thụ trước đó</h2></div>')
            for name, label in (("lag1", "10 phút trước"), ("lag2", "20 phút trước"), ("lag3", "30 phút trước"),
                                ("lag6", "1 giờ trước"), ("lag144", "Cùng giờ hôm qua")):
                numeric_control(f"{label} (Wh / 10 phút)", name, 0.0, 1500.0, 1.0)

    with st.expander("Hướng dẫn nhập & ý nghĩa các tham số", expanded=False):
        st.write("Nhập điện năng của từng chu kỳ 10 phút theo Wh. Nhiệt độ và độ ẩm là mức chênh lệch trong/ngoài nhà. Mô hình dùng lịch sử cùng thời điểm hôm qua và các trung bình trượt để dự báo.")
        st.caption("Dùng để tính trung bình 6 chu kỳ. Các kịch bản thử mặc định hai giá trị này bằng mức tiêu thụ 1 giờ trước; hãy thay bằng số đo thực nếu có.")
        extra4, extra5 = st.columns(2)
        with extra4:
            numeric_control("40 phút trước (Wh / 10 phút)", "lag4", 0.0, 1500.0, 1.0)
        with extra5:
            numeric_control("50 phút trước (Wh / 10 phút)", "lag5", 0.0, 1500.0, 1.0)

    with st.container(key="prediction_submit"):
        submitted = st.button("Dự đoán điện năng ngay", icon=":material/rocket_launch:", type="primary", width="stretch", disabled=is_fallback, key="prediction_run")
    if submitted:
        hour = st.session_state["prediction_hour"]
        weekday = st.session_state["prediction_weekday"]
        lag_values = [st.session_state[f"prediction_lag{i}"] for i in range(1, 7)]
        features = {
            "lights": st.session_state["prediction_lights"],
            "hour_sin": float(np.sin(2 * np.pi * hour / 24)), "hour_cos": float(np.cos(2 * np.pi * hour / 24)),
            "dayofweek": weekday, "is_weekend": int(weekday >= 5),
            **{f"lag_{i}": lag_values[i-1] for i in (1, 2, 3, 6)},
            "lag_144": st.session_state["prediction_lag144"], "diff_1": lag_values[0]-lag_values[1],
            "rolling_mean_3": float(np.mean(lag_values[:3])), "rolling_mean_6": float(np.mean(lag_values)),
            "temp_diff": st.session_state["prediction_temperature"], "humidity_diff": st.session_state["prediction_humidity"],
        }
        try:
            predicted = predict_energy(model, features)
            if not math.isfinite(predicted):
                raise ValueError("Mô hình trả về kết quả không hợp lệ.")
        except (ValueError, TypeError, RuntimeError) as error:
            st.error(f"Không thể dự đoán với bộ đầu vào này: {error}")
        else:
            status = "Bình thường"
            if hour <= 5 and predicted >= float(settings.get("anomaly_night_threshold", 250)):
                status = "Cảnh báo: Tiêu thụ cao ban đêm"
            elif predicted >= float(settings.get("anomaly_surge_threshold", 600)):
                status = "Cảnh báo: Tiêu thụ cao"
            saved = False
            account = st.session_state.get("user") or {}
            if account.get("username"):
                try:
                    db.save_prediction(account["username"], hour, features["lights"], round(predicted, 2),
                                       actual_wh=None, anomaly_status=status,
                                       features={**features, "_model_file": selected_filename, "_input_origin": "manual", "_scenario": st.session_state["prediction_scenario"], "_horizon_minutes": 10})
                    saved = True
                except sqlite3.Error as error:
                    st.error(f"Đã dự đoán nhưng chưa lưu được lịch sử: {error}")
            st.session_state["prediction_result"] = {"wh": predicted, "previous": lag_values[0], "status": status, "saved": saved}

    result = st.session_state.get("prediction_result")
    if result:
        with st.container(border=True, key="prediction_output"):
            st.subheader(":material/bolt: Kết quả dự đoán")
            summary, gauge = st.columns(2, vertical_alignment="center")
            with summary:
                st.metric("Điện năng dự đoán trong 10 phút tới", f"{result['wh']:.2f} Wh",
                          delta=f"{result['wh'] - result['previous']:+.2f} Wh so với kỳ trước", delta_color="inverse")
                st.write(f"Công suất trung bình tương đương **{result['wh'] * 6:.0f} W**.")
                st.write(result["status"])
                if result["saved"]:
                    st.success("Đã lưu vào lịch sử. Chờ số đo thực tế để đối soát.")
                else:
                    st.info("Kết quả chưa được lưu vào lịch sử tài khoản.")
            with gauge:
                maximum = max(500, math.ceil(result["wh"] / 100) * 100)
                figure = go.Figure(go.Indicator(mode="gauge+number", value=result["wh"],
                    number={"suffix": " Wh"}, title={"text": "Điện năng / 10 phút"},
                    gauge={"axis": {"range": [0, maximum]}, "bar": {"color": "#008660"},
                           "steps": [{"range": [0, maximum], "color": "#e3f5ec"}]}))
                figure.update_layout(height=240, margin=dict(l=30, r=30, t=40, b=10),
                                     font=dict(family="Segoe UI, Arial, sans-serif", size=12, color="#10242c"), paper_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(figure, width="stretch", theme=None, config={"displayModeBar": False})
