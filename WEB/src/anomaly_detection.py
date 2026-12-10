"""
Module phát hiện tiêu thụ điện bất thường dựa trên luật và ngưỡng ngữ cảnh
(Rule-Based Contextual Anomaly Detection) theo mức tải và độ lệch so với kỳ vọng.
"""

NIGHT_THRESHOLD_WH = 250
PEAK_THRESHOLD_WH = 600
RESIDUAL_THRESHOLD_WH = 100


def detect_anomaly(actual_wh: float, predicted_wh: float, hour: int, lights: float = 0, night_threshold=NIGHT_THRESHOLD_WH, surge_threshold=PEAK_THRESHOLD_WH):
    """
    Phát hiện bất thường điện năng dựa trên sai lệch dự đoán và ngữ cảnh thời gian.
    
    Args:
        actual_wh (float): Mức tiêu thụ thực tế (Wh trong chu kỳ 10 phút)
        predicted_wh (float): Mức tiêu thụ AI dự đoán kỳ vọng (Wh)
        hour (int): Giờ trong ngày (0 - 23)
        lights (float): Mức tiêu thụ đèn (Wh)
        
    Returns:
        dict: Mức độ cảnh báo, màu sắc, thông điệp và hành động xử lý.
    """
    residual = actual_wh - predicted_wh
    is_night = (0 <= hour <= 5)
    
    # Trường hợp 1: Nguy hiểm nghiêm trọng (Nửa đêm tiêu thụ đột biến cao)
    if is_night and actual_wh >= night_threshold:
        return {
            "level": "CRITICAL",
            "status": "NGUY HIỂM: Tiêu thụ cực lớn lúc nửa đêm",
            "color": "red",
            "icon": "🚨",
            "explanation": f"Lúc {hour:02d}:00 cả nhà đang ngủ nhưng mức điện vọt lên {actual_wh:.1f} Wh (bình thường < 60 Wh).",
            "cause": "Khả năng rò rỉ điện, chập dây dẫn hoặc quên tắt bếp từ / bình nóng lạnh / máy sưởi.",
            "recommendation": "Kiểm tra ngay aptomat và ngắt các thiết bị công suất lớn trong nhà!"
        }
        
    # Trường hợp 2: Đột biến quá tải (> 600 Wh)
    if actual_wh >= surge_threshold:
        return {
            "level": "WARNING",
            "status": "CẢNH BÁO: Tải điện đạt đỉnh cực đại",
            "color": "orange",
            "icon": "⚠️",
            "explanation": f"Mức tiêu thụ đạt {actual_wh:.1f} Wh, cao bất thường so với mức dự đoán ({predicted_wh:.1f} Wh).",
            "cause": "Nhiều thiết bị công suất lớn đang cùng hoạt động đồng thời (bếp điện, máy giặt, lò vi sóng, bàn ủi).",
            "recommendation": "Tránh bật thêm thiết bị để phòng ngừa nhảy aptomat (quá tải đường dây)."
        }
        
    # Trường hợp 3: Bất thường sai lệch so với hành vi lịch sử
    if residual > RESIDUAL_THRESHOLD_WH:
        return {
            "level": "ALERT",
            "status": "LƯU Ý: Cao hơn mức dự đoán đáng kể",
            "color": "gold",
            "icon": "⚡",
            "explanation": f"Mức tiêu thụ thực tế ({actual_wh:.1f} Wh) vượt mức mô hình dự đoán ({predicted_wh:.1f} Wh) tới {residual:.1f} Wh.",
            "cause": "Có thiết bị mới vừa được kích hoạt hoặc chế độ hoạt động thay đổi.",
            "recommendation": "Theo dõi tiếp trong các chu kỳ 10 phút tiếp theo."
        }
        
    # Trường hợp 4: Tiêu thụ bình thường
    return {
        "level": "NORMAL",
        "status": "BÌNH THƯỜNG: Vận hành ổn định",
        "color": "green",
        "icon": "✅",
        "explanation": f"Mức tiêu thụ ({actual_wh:.1f} Wh) sát với dự đoán kỳ vọng của AI ({predicted_wh:.1f} Wh).",
        "cause": "Thiết bị hoạt động trong giới hạn danh định theo thói quen sinh hoạt.",
        "recommendation": "Tiếp tục duy trì thói quen sử dụng điện hiệu quả."
    }


def analyze_reading(actual_wh, expected_wh, hour, lights=0, night_threshold=NIGHT_THRESHOLD_WH, surge_threshold=PEAK_THRESHOLD_WH):
    """Describe a historical or user-entered 10-minute reading without diagnosing a fault."""
    import math

    if not all(math.isfinite(float(value)) for value in (actual_wh, expected_wh, lights)):
        raise ValueError("Các giá trị điện năng phải là số hữu hạn.")
    if min(actual_wh, expected_wh, lights) < 0 or not 0 <= hour <= 23:
        raise ValueError("Điện năng phải không âm và giờ phải từ 0 đến 23.")
    result = detect_anomaly(actual_wh, expected_wh, hour, lights, night_threshold, surge_threshold).copy()
    result["delta_wh"] = actual_wh - expected_wh
    result["delta_percent"] = (actual_wh - expected_wh) / expected_wh * 100 if expected_wh > 0 else None
    descriptions = {
        "CRITICAL": ("Tiêu thụ cao vào ban đêm", f"Mức tiêu thụ từ {night_threshold:g} Wh/10 phút trong khung giờ 00:00–05:59.",
                     "Thiết bị công suất lớn có thể đang hoạt động trong khung giờ đêm.",
                     "Kiểm tra những thiết bị đang bật và đối chiếu lịch sử sinh hoạt tại thời điểm này."),
        "WARNING": ("Mức tiêu thụ cao", f"Mức tiêu thụ từ {surge_threshold:g} Wh trong một chu kỳ 10 phút.",
                    "Có thể nhiều thiết bị đang hoạt động đồng thời.",
                    "Xem lại các thiết bị công suất lớn và cân nhắc phân bổ thời gian sử dụng."),
        "ALERT": ("Tăng đáng kể so với kỳ trước", "Mức tiêu thụ cao hơn kỳ vọng trên 100 Wh/10 phút.",
                  "Một thiết bị có thể vừa được bật hoặc chế độ sử dụng đã thay đổi.",
                  "Đối chiếu các hoạt động trong nhà và theo dõi những chu kỳ kế tiếp."),
        "NORMAL": ("Trong ngưỡng theo dõi", "Không vượt các ngưỡng cảnh báo của bộ luật hiện tại.",
                   "Mức tiêu thụ này chưa kích hoạt quy tắc cảnh báo.",
                   "Tiếp tục theo dõi và duy trì thói quen sử dụng điện hiệu quả."),
    }
    result["status"], result["explanation"], result["cause"], result["recommendation"] = descriptions[result["level"]]
    return result


def classify_periods(periods, night_threshold=NIGHT_THRESHOLD_WH, surge_threshold=PEAK_THRESHOLD_WH):
    """Apply the same ordered rules to complete source periods with a valid predecessor."""
    import numpy as np

    result = periods.dropna(subset=["actual_wh", "expected_wh"]).copy()
    result["delta_wh"] = result["actual_wh"] - result["expected_wh"]
    result["delta_percent"] = result["delta_wh"].div(result["expected_wh"].replace(0, np.nan)) * 100
    result["level"] = np.select(
        [(result.index.hour <= 5) & (result["actual_wh"] >= night_threshold),
         result["actual_wh"] >= surge_threshold,
         result["delta_wh"] > RESIDUAL_THRESHOLD_WH],
        ["CRITICAL", "WARNING", "ALERT"], default="NORMAL")
    return result
