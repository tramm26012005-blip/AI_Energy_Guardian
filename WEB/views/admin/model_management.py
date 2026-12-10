from pathlib import Path
import shutil
from datetime import datetime
import joblib
from src.model_loader import MODELS_DIR, CHECKSUM_PATH, calculate_sha256, validate_model, predict_energy
from src.admin_appearance import apply_admin_appearance
from html import escape
import json
import math

import pandas as pd
import streamlit as st

from src.dataset_stats import get_dataset_stats
from src.model_loader import CORE_FEATURES, check_model_integrity
from src.admin_services import require_admin
from src.security_utils import sanitize_csv_frame

account = st.session_state.get("user") or {}
try:
    require_admin(account.get("username", ""))
except PermissionError as error:
    st.error(str(error))
    st.stop()


def number(value):
    return f"{value:.4f}" if pd.notna(value) and math.isfinite(value) else "Chưa đủ dữ liệu"


try:
    stats = get_dataset_stats()
except (OSError, ValueError, pd.errors.ParserError) as error:
    st.error(f"Không thể đọc dữ liệu: {error}")
    st.stop()

try:
    integrity = check_model_integrity()
    integrity_error = None
except (OSError, ValueError) as error:
    integrity = {"is_safe": False, "files": {}}
    integrity_error = str(error)

st.html("""
<style>
[data-testid="stMainBlockContainer"]:has(.st-key-model_evaluation) {
    padding-top: 1rem !important; margin-top: 0 !important;
    max-width: none !important;
    width: 100% !important;
    padding-left: 1rem !important;
    padding-right: 1rem !important;
}
.st-key-model_evaluation { gap: 12px; }
[data-testid="stAppViewContainer"]:has(.st-key-model_evaluation) { background: #eff4fa !important; }
.evaluation-header { display: flex; gap: 14px; align-items: center; padding: 4px 0;
    background: linear-gradient(110deg, #f4fbff, #fff 60%, #e2f4df); border-radius: 18px; }
.evaluation-header h1 { color: #102438; font-size: clamp(1.5rem, 2.4vw, 2.2rem); margin: 0; padding: 0; line-height: 1.2; }
.evaluation-symbol { font: 26px "Material Symbols Rounded"; font-feature-settings: "liga"; color: #08845f; vertical-align: middle; }
.evaluation-header .evaluation-symbol { font-size: 30px; color: #08845f; }
.evaluation-section { display: flex; align-items: center; gap: 10px; margin: 0 0 10px; }
.evaluation-section h2 { margin: 0; padding: 0; font-size: 1.25rem; line-height: 1.3; color: #102438; }
.st-key-model_baselines, .st-key-model_features, .st-key-model_integrity, .st-key-model_appliances {
    background: #fff; border: 1px solid #e0ebe9 !important; border-radius: 14px !important;
    box-shadow: 0 4px 16px #143e2c0a;
}
.evaluation-table-scroll { overflow-x: auto; border: 1px solid #dceae4; border-radius: 12px; }
.evaluation-table { width: 100%; border-collapse: collapse; color: #102438; font-size: .94rem; }
.evaluation-table th { background: linear-gradient(#effbed, #d4efd8); padding: 7px 14px;
    text-align: right; border-bottom: 1px solid #c9e3d3; white-space: nowrap; font-weight: 750; }
.evaluation-table td { padding: 7px 14px; border-bottom: 1px solid #e5efea; text-align: right; font-weight: 650; }
.evaluation-table th:first-child, .evaluation-table td:first-child { text-align: left; }
.evaluation-table .best { background: #effaf3; }
.evaluation-table tbody tr:last-child td { border-bottom: 0; }
.evaluation-note { margin-top: 10px; padding: 8px 12px; display: flex; align-items: flex-start; gap: 10px;
    border-radius: 10px; background: #ecf8ed; color: #153d2b; font-size: .88rem; }
.checksum-panel { padding: 14px; border: 1px solid #d4e9d9;
    border-radius: 14px; background: radial-gradient(at right bottom, #bce9bf, transparent 55%), #f0faf4;
    display: flex; flex-direction: column; justify-content: center; gap: 10px; }
.checksum-panel.issue { background: #fff5f3; border-color: #f4c8c1; }
.checksum-head { display: flex; align-items: center; gap: 12px; color: #14432f; }
.checksum-head strong { font-size: 1.1rem; }
.checksum-panel.issue .checksum-head { color: #a32d25; }
.checksum-body { display: flex; align-items: center; gap: 12px; justify-content: space-between; }
.checksum-files { display: flex; flex-wrap: wrap; gap: 10px; }
.checksum-file { display: inline-flex; align-items: center; gap: 6px; padding: 4px 9px;
    background: #fff; border: 1px solid #d8eade; border-radius: 999px; color: #153d2b; font-size: .8rem; }
.checksum-file.failed { border-color: #f0bab1; color: #a32d25; }
.checksum-file.failed .evaluation-symbol { color: #c24135; }
.checksum-illustration { font: 66px "Material Symbols Rounded"; font-feature-settings: "liga"; color: #39a952; }
.checksum-file .evaluation-symbol { font-size: 17px; }
.st-key-model_appliances button[kind="secondary"] { border-color: #bfd8ca; }
.st-key-model_features [data-testid="stCode"] { border-radius: 12px; }
@media(max-width: 800px) { .checksum-illustration { display: none; } }
</style>
""")

apply_admin_appearance()

with st.container(key="model_evaluation"):
    st.html('<div class="evaluation-header"><span class="evaluation-symbol" aria-hidden="true">monitoring</span><h1>Đánh giá mô hình trên dữ liệu thực</h1></div>')
    st.warning("Pipeline XGBoost hiện dùng bộ Appliances, cần các biến nhiệt độ, độ ẩm, lights và chu kỳ 10 phút. Tập điện hộ gia đình theo phút trong source chưa đủ đầu vào để đánh giá pipeline này.", icon=":material/info:")

    with st.container(border=True, key="model_baselines"):
        st.html('<div class="evaluation-section"><span class="evaluation-symbol" aria-hidden="true">track_changes</span><h2>Kết quả dự báo cơ sở</h2></div>')
        st.write("80% dòng đầu theo thời gian làm phần tham chiếu, 20% cuối làm phần đánh giá. Hai phương pháp được chấm trên cùng các cặp phút liên tiếp có đủ dữ liệu.")
        metrics = stats["metrics"]
        best_error = metrics["MAE (Wh/phút)"].min()
        rows = []
        for _, row in metrics.iterrows():
            best_class = ' class="best"' if pd.notna(best_error) and row["MAE (Wh/phút)"] == best_error else ""
            rows.append(f"""<tr{best_class}>
<td>{escape(row['Mô hình'])}</td><td>{number(row['MAE (Wh/phút)'])}</td>
<td>{number(row['RMSE (Wh/phút)'])}</td><td>{number(row['R²'])}</td>
<td>{int(row['Số mẫu kiểm thử']):,}</td></tr>""")
        st.html(f"""<div class="evaluation-table-scroll"><table class="evaluation-table" aria-label="Kết quả đánh giá dự báo cơ sở">
<thead><tr><th scope="col">Mô hình</th><th scope="col">MAE (Wh/phút)</th>
<th scope="col">RMSE (Wh/phút)</th><th scope="col">R²</th><th scope="col">Số mẫu kiểm thử</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>
<div class="evaluation-note"><span class="evaluation-symbol" aria-hidden="true">check_circle</span>
<div>Kỳ trước dùng điện năng của phút liền trước. Trung bình tập đầu dùng mức trung bình trên 80% dòng đầu.
R² và sai số được tính từ tệp dữ liệu, không lấy dữ liệu tương lai để dự báo.</div></div>""")
        st.caption("MAE và RMSE càng thấp càng tốt; R² càng cao càng tốt. Đây là kết quả của hai phương pháp cơ sở, chưa phải kết quả huấn luyện lại XGBoost trên tập điện hộ gia đình.")
        st.download_button("Tải bảng đánh giá (CSV)", sanitize_csv_frame(metrics).to_csv(index=False).encode("utf-8-sig"),
                           "danh_gia_du_bao_co_so.csv", "text/csv", icon=":material/download:", key="model_metrics_export")

    features_column, integrity_column = st.columns([1, 1.15], gap="small")
    with features_column:
        with st.container(border=True, height="stretch", key="model_features"):
            st.html('<div class="evaluation-section"><span class="evaluation-symbol" aria-hidden="true">stacks</span><h2>Đầu vào của pipeline hiện có</h2></div>')
            st.caption(f"{len(CORE_FEATURES)} biến đầu vào theo thứ tự sử dụng trong source.")
            st.code(json.dumps(CORE_FEATURES, ensure_ascii=False, indent=2), language="json", line_numbers=True)
            with st.expander("Ý nghĩa các nhóm đầu vào"):
                st.write("**Thời gian:** giờ theo chu kỳ sin/cos, thứ trong tuần và ngày cuối tuần.")
                st.write("**Lịch sử tiêu thụ:** các chu kỳ trước, chênh lệch và trung bình trượt.")
                st.write("**Môi trường:** điện năng đèn, chênh lệch nhiệt độ và độ ẩm trong/ngoài nhà.")

    with integrity_column:
        with st.container(border=True, height="stretch", key="model_integrity"):
            st.html('<div class="evaluation-section"><span class="evaluation-symbol" aria-hidden="true">verified_user</span><h2>Toàn vẹn tệp mô hình</h2></div>')
            files = integrity.get("files", {})
            verified = bool(files) and integrity.get("is_safe", False) and all(meta.get("verified", False) for meta in files.values())
            title = "Các tệp khớp checksum đã lưu." if verified else "Chưa xác nhận được toàn bộ tệp."
            icon = "check_circle" if verified else "warning"
            chips = []
            details = []
            for filename, meta in files.items():
                matched = meta.get("verified", False)
                chip_class = "checksum-file" if matched else "checksum-file failed"
                file_icon = "check_circle" if matched else "error"
                chips.append(f'<span class="{chip_class}"><span class="evaluation-symbol" aria-hidden="true">{file_icon}</span>{escape(filename)}</span>')
                details.append({"Tệp": filename, "Trạng thái": "Khớp" if matched else "Thiếu tệp" if not meta.get("exists") else "Không khớp",
                                "SHA-256 thực tế": meta.get("actual", ""), "SHA-256 đối chiếu": meta.get("expected", "")})
            panel_class = "checksum-panel" if verified else "checksum-panel issue"
            st.html(f"""<div class="{panel_class}">
<div class="checksum-head"><span class="evaluation-symbol" aria-hidden="true">{icon}</span><strong>{title}</strong></div>
<div class="checksum-body"><div class="checksum-files">{''.join(chips)}</div>
<span class="checksum-illustration" aria-hidden="true">fact_check</span></div></div>""")
            if integrity_error:
                st.error(f"Không thể kiểm tra checksum: {integrity_error}")
            elif not verified:
                st.warning(integrity.get("details") or "Chưa có thông tin đối chiếu tệp mô hình.")
            st.caption("SHA-256 đối chiếu nội dung tệp với checksum đang lưu. Kết quả này không xác nhận độ chính xác dự báo của mô hình.")
            if st.button("Kiểm tra lại", icon=":material/refresh:", key="model_integrity_refresh"):
                st.rerun()
            with st.expander("Chi tiết checksum"):
                if details:
                    st.dataframe(pd.DataFrame(details), hide_index=True, width="stretch")
                else:
                    st.info("Chưa có tệp nào trong danh sách kiểm tra.")


    with st.container(border=True, key="model_appliances", gap="small"):
        st.subheader(":material/search: Kiểm tra các mô hình Appliances đã thay thế", anchor=False)
        st.caption("Bảng đánh giá phía trên dùng tập điện hộ gia đình và hai phương pháp cơ sở. Không phải MAE/RMSE của các file pkl Appliances. Kiểm tra bên dưới chỉ xác nhận nạp và chạy được.")
        model_files = ["full_pipeline.pkl", "best_model.pkl", "linear_regression.pkl", "random_forest.pkl", "xgboost.pkl", "features.pkl", "scaler.pkl"]
        trusted = st.checkbox("Tôi đã thay các file này bằng mô hình do mình tạo và muốn cập nhật checksum", key="models_confirm_own_files")
        with st.container(horizontal=True, gap="small"):
            update = st.button("Cập nhật checksum cho các tệp hiện tại", disabled=not trusted,
                               key="models_update_checksums", icon=":material/refresh:")
            run_sample = st.button("Kiểm tra nạp và dự đoán mẫu", key="models_smoke_test",
                                   icon=":material/play_arrow:")
        if update:
            try:
                checksum = Path(CHECKSUM_PATH)
                if checksum.exists():
                    shutil.copy2(checksum, checksum.with_name("checksums_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".json.bak"))
                entries = {name: {"sha256": calculate_sha256(str(Path(MODELS_DIR) / name)), "size_bytes": (Path(MODELS_DIR) / name).stat().st_size}
                           for name in model_files if (Path(MODELS_DIR) / name).is_file()}
                checksum.write_text(json.dumps(entries, indent=2), encoding="utf-8")
                st.success("Đã sao lưu checksum cũ và cập nhật. Mở trang Dự đoán để chọn mô hình.")
            except OSError as error:
                st.error(f"Không cập nhật được checksum: {error}")
        if run_sample:
            checks = check_model_integrity()
            sample = dict.fromkeys(CORE_FEATURES, 0.0)
            sample.update(lights=10.0, hour_cos=-1.0, dayofweek=4, lag_1=100.0, lag_2=90.0, lag_3=80.0, lag_6=100.0, lag_144=100.0,
                          diff_1=10.0, rolling_mean_3=90.0, rolling_mean_6=95.0, temp_diff=5.0, humidity_diff=-10.0)
            rows = []
            import warnings
            for name in model_files:
                try:
                    if not checks["files"].get(name, {}).get("verified", False):
                        raise ValueError("Thiếu tệp hoặc chưa khớp checksum; kiểm tra và cập nhật nếu bạn vừa chủ động thay tệp.")
                    with warnings.catch_warnings(record=True) as recorded:
                        warnings.simplefilter("always")
                        model = joblib.load(Path(MODELS_DIR) / name)
                        if name == "features.pkl":
                            if list(model) != CORE_FEATURES:
                                raise ValueError("Danh sách đặc trưng không khớp giao diện.")
                            result = "Danh sách đặc trưng khớp"
                        elif name == "scaler.pkl":
                            result = "Đọc được scaler; các pipeline tự chuẩn hóa, không áp dụng scaler thêm lần nữa"
                        else:
                            validate_model(model)
                            result = f"Chạy mẫu: {predict_energy(model, sample):.2f} Wh"
                    messages = "; ".join(dict.fromkeys(str(w.message) for w in recorded))
                    rows.append({"Tệp": name, "Kết quả": result, "Cảnh báo thư viện": messages or "Không có"})
                except Exception as error:
                    rows.append({"Tệp": name, "Kết quả": str(error), "Cảnh báo thư viện": "Không hoàn tất"})
            st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True, alt="Kết quả kiểm tra nạp và chạy các mô hình")
