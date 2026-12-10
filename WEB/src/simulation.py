"""
Module mô phỏng kịch bản tiết kiệm điện giả định (What-If Simulator).
Cho phép người dùng thử nghiệm thay đổi hành vi để xem lượng điện và tiền điện tiết kiệm được.
"""

from src.electricity_bill import calculate_evn_bill

def simulate_what_if(
    baseline_monthly_kwh: float,
    light_reduction_pct: float = 0.0,
    peak_shift_pct: float = 0.0,
    ac_temp_increase_deg: float = 0.0,
    vat_rate: float = 0.08
):
    """
    Mô phỏng kịch bản tiết kiệm điện dựa trên các giải pháp can thiệp.
    
    Args:
        baseline_monthly_kwh (float): Sản lượng điện tiêu thụ gốc trong tháng (kWh)
        light_reduction_pct (float): % Giảm đèn chiếu sáng (0 - 100)
        peak_shift_pct (float): % Chuyển tải từ giờ cao điểm sang giờ thấp điểm (0 - 100)
        ac_temp_increase_deg (float): Số độ C tăng nhiệt độ điều hòa (mỗi 1°C tiết kiệm ~6-8% điện máy lạnh)
        
    Returns:
        dict: Chi tiết sản lượng gốc, sản lượng mới, số kWh tiết kiệm và số tiền VNĐ tiết kiệm được.
    """
    # 1. Tiết kiệm từ đèn: Đèn chiếm khoảng 10% - 15% tổng điện sinh hoạt
    light_saving_kwh = baseline_monthly_kwh * 0.12 * (light_reduction_pct / 100.0)
    
    # 2. Tiết kiệm từ điều hòa: Mỗi 1°C tăng lên tiết kiệm khoảng 7% điện điều hòa (điều hòa chiếm ~40% điện)
    ac_saving_kwh = baseline_monthly_kwh * 0.40 * min(0.35, (ac_temp_increase_deg * 0.07))
    
    # 3. Chuyển giờ cao điểm: Giảm nguy cơ chạm bậc thang điện cao
    behavior_saving_kwh = 0.0  # Changing usage time alone does not reduce kWh under tiered pricing.
    
    total_saved_kwh = light_saving_kwh + ac_saving_kwh + behavior_saving_kwh
    new_monthly_kwh = max(0.0, baseline_monthly_kwh - total_saved_kwh)
    
    # Tính hóa đơn tiền điện trước và sau tiết kiệm theo EVN
    bill_before = calculate_evn_bill(baseline_monthly_kwh, vat_rate=vat_rate)
    bill_after = calculate_evn_bill(new_monthly_kwh, vat_rate=vat_rate)
    money_saved_vnd = bill_before["total_payment"] - bill_after["total_payment"]
    pct_money_saved = (money_saved_vnd / bill_before["total_payment"] * 100) if bill_before["total_payment"] > 0 else 0
    
    return {
        "original_kwh": round(baseline_monthly_kwh, 2),
        "new_kwh": round(new_monthly_kwh, 2),
        "total_saved_kwh": round(total_saved_kwh, 2),
        "pct_kwh_saved": round((total_saved_kwh / baseline_monthly_kwh * 100), 1) if baseline_monthly_kwh else 0.0,
        "bill_before_vnd": round(bill_before["total_payment"], 0),
        "bill_after_vnd": round(bill_after["total_payment"], 0),
        "money_saved_vnd": round(money_saved_vnd, 0),
        "pct_money_saved": round(pct_money_saved, 1),
        "breakdown": {
            "light_saved_kwh": round(light_saving_kwh, 2),
            "ac_saved_kwh": round(ac_saving_kwh, 2),
            "behavior_saved_kwh": round(behavior_saving_kwh, 2)
        }
    }
