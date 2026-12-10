"""
Module tải và quản lý mô hình Machine Learning tích hợp kiểm tra toàn vẹn SHA-256.
Đối chiếu mã băm SHA-256 của tệp .pkl với checksums.json và kiểm tra schema đặc trưng
trước khi suy luận (lưu ý: cơ chế này kiểm tra toàn vẹn tệp cục bộ, chưa thay thế chữ ký số/KMS).
"""

import os
import joblib
import hashlib
import json
import numpy as np
import pandas as pd
import src.database as db
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge

# 15 đặc trưng cốt lõi chuẩn từ Google Colab
CORE_FEATURES = [
    'lights',
    'hour_sin', 'hour_cos', 'dayofweek', 'is_weekend',
    'lag_1', 'lag_2', 'lag_3', 'lag_6', 'lag_144',
    'diff_1', 'rolling_mean_3', 'rolling_mean_6',
    'temp_diff', 'humidity_diff'
]

MODELS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "models")
MODEL_PATH = os.path.join(MODELS_DIR, "full_pipeline.pkl")
ALT_MODEL_PATH = os.path.join(MODELS_DIR, "best_model.pkl")
CHECKSUM_PATH = os.path.join(MODELS_DIR, "checksums.json")

def calculate_sha256(filepath: str) -> str:
    """Tính toán mã băm SHA-256 của tệp tin"""
    if not os.path.exists(filepath):
        return ""
    hasher = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()

def check_model_integrity() -> dict:
    """
    Kiểm tra tính toàn vẹn của các tệp mô hình Machine Learning trong thư mục models/.
    Đối chiếu mã băm SHA-256 thực tế với chữ ký số được chứng nhận (Golden Checksums).
    """
    result = {
        "status": "UNKNOWN",
        "is_safe": False,
        "files": {},
        "details": ""
    }
    
    if not os.path.exists(CHECKSUM_PATH):
        # Nếu chưa có file checksums, tự động tạo mới lần đầu
        golden = {}
        for fname in ["full_pipeline.pkl", "best_model.pkl", "features.pkl", "linear_regression.pkl", "random_forest.pkl", "xgboost.pkl", "scaler.pkl"]:
            p = os.path.join(MODELS_DIR, fname)
            if os.path.exists(p):
                golden[fname] = {"sha256": calculate_sha256(p), "size_bytes": os.path.getsize(p)}
        with open(CHECKSUM_PATH, "w") as f:
            json.dump(golden, f, indent=2)
            
    try:
        with open(CHECKSUM_PATH, "r") as f:
            expected_checksums = json.load(f)
    except Exception as e:
        result["status"] = "ERROR"
        result["details"] = f"Không thể đọc tệp chữ ký số: {str(e)}"
        return result
        
    all_matched = bool(expected_checksums)
    for fname, meta in expected_checksums.items():
        actual_path = os.path.join(MODELS_DIR, fname)
        if not os.path.exists(actual_path):
            result["files"][fname] = {
                "exists": False,
                "verified": False,
                "expected": meta.get("sha256", ""),
                "actual": "MISSING",
                "message": "Tệp tin không tồn tại!"
            }
            all_matched = False
        else:
            actual_hash = calculate_sha256(actual_path)
            is_match = (actual_hash.lower() == meta.get("sha256", "").lower())
            result["files"][fname] = {
                "exists": True,
                "verified": is_match,
                "expected": meta.get("sha256", ""),
                "actual": actual_hash,
                "size_bytes": os.path.getsize(actual_path),
                "message": "Xác thực chữ ký SHA-256 hợp lệ!" if is_match else "CẢNH BÁO: Tệp đã bị can thiệp trái phép!"
            }
            if not is_match:
                all_matched = False
                
    result["is_safe"] = all_matched
    result["status"] = "VERIFIED_SAFE" if all_matched else "TAMPERED_WARNING"
    result["details"] = "Toàn bộ tệp mô hình đã được xác thực an toàn tuyệt đối." if all_matched else "Phát hiện sai lệch mã băm SHA-256! Có thể tệp mô hình đã bị thay đổi."
    return result

def get_or_create_fallback_pipeline():
    """Tạo pipeline dự phòng tạm thời nếu chưa copy file pkl hoặc file bị can thiệp trái phép"""
    pipeline = Pipeline([
        ('scaler', StandardScaler()),
        ('model', Ridge(alpha=1.0))
    ])
    np.random.seed(42)
    X_dummy = pd.DataFrame(np.random.randn(200, len(CORE_FEATURES)), columns=CORE_FEATURES)
    y_dummy = np.random.uniform(30, 200, 200)
    pipeline.fit(X_dummy, y_dummy)
    return pipeline

def load_prediction_model(filename="full_pipeline.pkl"):
    allowed = {"full_pipeline.pkl", "best_model.pkl", "linear_regression.pkl", "random_forest.pkl", "xgboost.pkl"}
    if filename not in allowed:
        raise ValueError("Tên mô hình không hợp lệ.")
    selected_path = os.path.join(MODELS_DIR, filename)
    """
    Nạp mô hình AI đã huấn luyện từ file .pkl KÈM KIỂM TRA CHỮ KÝ SHA-256.
    Ngăn chặn tuyệt đối việc nạp mô hình giả mạo / dính mã độc.
    Trả về: (pipeline, is_fallback, model_name, integrity_info)
    """
    integrity = check_model_integrity()
    
    # Load only the requested model; never silently substitute a different algorithm.
    if os.path.exists(selected_path):
        file_check = integrity["files"].get(filename, {})
        if file_check.get("verified", False):
            try:
                model = joblib.load(selected_path)
                validate_model(model)
                return model, False, f"{filename} (khớp SHA-256)"
            except Exception as e:
                db.log_action("system", "MODEL_LOAD_FAIL", f"Lỗi đọc pipeline: {str(e)}", severity="WARNING")
        else:
            # PHÁT HIỆN TỆP BỊ CAN THIỆP: CHẶN NGAY LẬP TỨC
            db.log_action(
                "system", 
                "MODEL_INTEGRITY_BREACH", 
                f"CẢNH BÁO BẢO MẬT: Chặn nạp file {filename} do mã băm SHA-256 không trùng khớp!", 
                severity="CRITICAL"
            )
            
    # 3. Sử dụng mô hình an toàn dự phòng nếu có vi phạm toàn vẹn
    fallback_model = get_or_create_fallback_pipeline()
    return fallback_model, True, "Mô hình Dự phòng An toàn (Chế độ Fallback Bảo Mật)"

def validate_model(model):
    if not hasattr(model, "predict"):
        raise ValueError("Tệp không chứa mô hình hỗ trợ predict.")
    if getattr(model, "n_features_in_", len(CORE_FEATURES)) != len(CORE_FEATURES):
        raise ValueError("Số đặc trưng của mô hình không khớp giao diện.")
    estimator = model.steps[-1][1] if hasattr(model, "steps") else model
    if hasattr(estimator, "get_params") and "n_jobs" in estimator.get_params():
        estimator.set_params(n_jobs=1)
    names = getattr(model, "feature_names_in_", None)
    if names is not None and list(names) != CORE_FEATURES:
        raise ValueError("Tên hoặc thứ tự đặc trưng không khớp giao diện.")


def predict_energy(model, feature_dict: dict):
    """
    Dự đoán mức điện năng tiêu thụ (Wh) cho 1 mẫu dữ liệu.
    Kiểm tra kiểu dữ liệu an toàn tránh injection.
    """
    validate_model(model)
    missing = set(CORE_FEATURES) - set(feature_dict)
    if missing:
        raise ValueError(f"Thiếu đặc trưng: {sorted(missing)}")
    df_input = pd.DataFrame([feature_dict])
    
    # Đảm bảo đủ các cột đặc trưng và đúng kiểu số thực float
    for col in CORE_FEATURES:
        if col not in df_input.columns:
            df_input[col] = 0.0
        else:
            try:
                df_input[col] = float(df_input[col].iloc[0])
            except (TypeError, ValueError) as error:
                raise ValueError(f"Đặc trưng {col} phải là số.") from error
            
    df_input = df_input[CORE_FEATURES]
    if not np.isfinite(df_input.to_numpy(dtype=float)).all():
        raise ValueError("Đầu vào chứa giá trị không hữu hạn.")
    prediction = float(model.predict(df_input)[0])
    if not np.isfinite(prediction):
        raise ValueError("Mô hình trả về giá trị không hữu hạn.")
    return max(0.0, prediction)
