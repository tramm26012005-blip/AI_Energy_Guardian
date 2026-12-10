"""
Module AI Tư vấn Tiết kiệm Năng lượng Thông minh (Rule-Based Expert Engine).
Phân tích theo khung giờ thực tế và hành vi sử dụng điện.
"""

def get_smart_recommendations(hour: int, is_weekend: bool, current_wh: float, monthly_kwh: float):
    """
    Tạo danh sách các lời khuyên tiết kiệm điện cụ thể và thiết thực.
    """
    recs = []
    
    # Khung giờ cao điểm (17h - 20h)
    if 17 <= hour <= 20:
        recs.append({
            "type": "warning",
            "title": "Khung giờ Cao điểm (17:00 - 20:00)",
            "icon": "⏰",
            "content": "Đây là khung giờ cả nhà sử dụng điện nhiều nhất (đỉnh ~190 Wh). Hãy dời việc giặt sấy quần áo, bật bình nước nóng hoặc là ủi đồ sang sau 21h để giảm tải lưới điện."
        })
    elif 9 <= hour <= 12:
        recs.append({
            "type": "info",
            "title": "Khung giờ Nắng sớm (09:00 - 12:00)",
            "icon": "☀️",
            "content": "Tận dụng ánh sáng tự nhiên bằng cách mở rèm cửa và tắt đèn chiếu sáng trong phòng khách/bếp."
        })
    elif 0 <= hour <= 5:
        recs.append({
            "type": "success",
            "title": "Khung giờ Ban đêm (00:00 - 05:00)",
            "icon": "🌙",
            "content": "Mức dùng điện ban đêm nên dưới 60 Wh. Kiểm tra xem TV, máy tính có đang để chế độ chờ (standby) hay không, nên rút phích cắm khi đi ngủ."
        })
        
    # Phân tích theo ngày cuối tuần
    if is_weekend:
        recs.append({
            "type": "info",
            "title": "Mẹo Ngày Cuối tuần",
            "icon": "🛋️",
            "content": "Cuối tuần mức dùng điện gia đình thường tăng 10-15%. Nên gom đồ giặt đủ mẻ thay vì giặt nhiều lần."
        })
        
    # Phân tích theo bậc thang lũy tiến EVN
    if monthly_kwh > 300:
        recs.append({
            "type": "danger",
            "title": "Cảnh báo Chạm Bậc 5 - 6 (Giá cao)",
            "icon": "⚡",
            "content": f"Gia đình bạn đã dùng {monthly_kwh:.0f} kWh/tháng và đang ở Bậc giá cao (> 3.197 đ/kWh). Chỉ cần tiết kiệm 10% điện lúc này sẽ giảm được đáng kể hóa đơn tháng!"
        })
    elif monthly_kwh < 100:
        recs.append({
            "type": "success",
            "title": "Đang giữ Bậc Tiết kiệm",
            "icon": "🌱",
            "content": "Gia đình đang kiểm soát điện rất tốt trong Bậc 1 - 2 giá thấp. Hãy duy trì thói quen này!"
        })
        
    # Mẹo điều hòa chuẩn tiết kiệm
    recs.append({
        "type": "tip",
        "title": "Quy tắc Điều hòa 26°C + Quạt gió",
        "icon": "❄️",
        "content": "Cài đặt điều hòa ở mức 26°C - 27°C kết hợp bật quạt gió thoang thoảng giúp tiết kiệm 15 - 20% điện so với cài ở mức 20°C - 22°C mà vẫn đảm bảo mát mẻ dễ chịu."
    })
    
    return recs
