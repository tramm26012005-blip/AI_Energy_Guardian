"""
Module tính hóa đơn tiền điện sinh hoạt theo biểu giá bậc thang lũy tiến của EVN (Việt Nam).
"""

# Biểu giá điện sinh hoạt 6 bậc theo quy định hiện hành của EVN (đơn vị: VNĐ/kWh)
EVN_TIERS = [
    {"name": "Bậc 1 (0 - 50 kWh)", "min": 0, "max": 50, "rate": 1893, "desc": "Mức sử dụng cơ bản"},
    {"name": "Bậc 2 (51 - 100 kWh)", "min": 50, "max": 100, "rate": 1956, "desc": "Mức sử dụng tiết kiệm"},
    {"name": "Bậc 3 (101 - 200 kWh)", "min": 100, "max": 200, "rate": 2271, "desc": "Mức sử dụng trung bình"},
    {"name": "Bậc 4 (201 - 300 kWh)", "min": 200, "max": 300, "rate": 2860, "desc": "Mức sử dụng khá"},
    {"name": "Bậc 5 (301 - 400 kWh)", "min": 300, "max": 400, "rate": 3197, "desc": "Mức sử dụng cao"},
    {"name": "Bậc 6 (Trên 400 kWh)", "min": 400, "max": float("inf"), "rate": 3302, "desc": "Mức sử dụng rất cao"}
]

def calculate_evn_bill(kwh_total: float, vat_rate: float = 0.08):
    """
    Tính chi tiết tiền điện theo 6 bậc thang EVN.
    
    Args:
        kwh_total (float): Tổng lượng điện tiêu thụ trong tháng (kWh)
        vat_rate (float): Thuế suất VAT (mặc định 8% = 0.08)
        
    Returns:
        dict: Chi tiết từng bậc, tổng tiền trước thuế, thuế VAT và tổng thanh toán.
    """
    if kwh_total < 0:
        kwh_total = 0.0
        
    remaining = kwh_total
    tier_details = []
    total_pre_tax = 0.0
    
    for tier in EVN_TIERS:
        capacity = tier["max"] - tier["min"]
        used_in_tier = min(remaining, capacity)
        cost_in_tier = used_in_tier * tier["rate"]
        
        tier_details.append({
            "Bậc": tier["name"],
            "Đơn giá (đ/kWh)": tier["rate"],
            "Điện sử dụng (kWh)": round(used_in_tier, 2),
            "Thành tiền (VNĐ)": round(cost_in_tier, 0),
            "Ghi chú": tier["desc"]
        })
        
        total_pre_tax += cost_in_tier
        remaining -= used_in_tier
        if remaining <= 0:
            break
            
    vat_amount = total_pre_tax * vat_rate
    total_payment = total_pre_tax + vat_amount
    
    return {
        "kwh_total": round(kwh_total, 2),
        "total_pre_tax": round(total_pre_tax, 0),
        "vat_rate": vat_rate,
        "vat_amount": round(vat_amount, 0),
        "total_payment": round(total_payment, 0),
        "tier_details": tier_details,
        "current_tier": tier_details[-1]["Bậc"] if tier_details else "Bậc 1"
    }

def estimate_daily_to_monthly(avg_wh_per_10min: float):
    """
    Ước tính sản lượng điện hàng tháng từ mức công suất trung bình chu kỳ 10 phút.
    """
    # 1 ngày có 144 chu kỳ 10 phút -> Wh/ngày = Wh_10min * 144 -> kWh/ngày = Wh/ngày / 1000
    daily_kwh = (avg_wh_per_10min * 144) / 1000.0
    monthly_kwh = daily_kwh * 30.0
    return round(daily_kwh, 2), round(monthly_kwh, 2)
