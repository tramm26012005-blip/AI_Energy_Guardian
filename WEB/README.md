# AI Energy Guardian

Đồ án dự đoán và giám sát điện năng. Bản gửi kèm bộ dữ liệu Appliances (`WEB/database/energydata_complete.csv`), bộ dữ liệu điện hộ gia đình (`individual+household+electric+power+consumption/`) và các mô hình Appliances (`WEB/models/*.pkl`).

## Cài đặt & Chạy trên Windows

1. Cài Python 3.12 hoặc 3.13.
2. Mở PowerShell trong thư mục `AI_Energy_Guardian\WEB`.
3. Tạo môi trường ảo (hoặc dùng Python hệ thống) và cài thư viện:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

4. Kiểm tra và chạy thực nghiệm tái lập (tùy chọn, không ghi đè mô hình đã lưu):

```powershell
python -m src.train_local --eval-only
python -m src.evaluate_experiments
python monitor_health.py --once
```

5. Khởi chạy ứng dụng Web Streamlit:

```powershell
.\run_app.bat
# Hoặc chạy trực tiếp:
python -m streamlit run app.py
```

Mở http://localhost:8501 nếu trình duyệt chưa tự mở.

## Tài khoản demo

Lần chạy đầu sẽ tạo cơ sở dữ liệu SQLite mới (`WEB/database/energy_guardian.db`):

| Vai trò | Tài khoản | Mật khẩu mặc định |
| --- | --- | --- |
| Quản trị | `admin` | `admin123` |
| Người dùng | `user1` | `user123` |

Chỉ dùng tài khoản mặc định cho demo cục bộ. Nút và lệnh giọng nói trên màn hình đăng nhập dùng để mở nhanh trong phiên đã xác thực đúng vai trò. Đăng nhập lần đầu bằng tên tài khoản và mật khẩu.

## Cấu trúc chính

- `WEB/app.py`: điểm khởi động ứng dụng Streamlit và điều hướng RBAC.
- `WEB/views/`: các trang giao diện Người dùng (`user/`) và Quản trị (`admin/`).
- `WEB/src/`: tiền xử lý dữ liệu, huấn luyện/đánh giá (`train_local.py`, `evaluate_experiments.py`), nạp mô hình & kiểm tra SHA-256 (`model_loader.py`), phát hiện bất thường theo luật ngưỡng (`anomaly_detection.py`), tính tiền điện EVN, mô phỏng What-If, cơ sở dữ liệu SQLite.
- `WEB/database/energydata_complete.csv` và `WEB/models/`: dữ liệu và mô hình Appliances (15 `CORE_FEATURES`).
- `individual+household+electric+power+consumption/household_power_consumption.txt`: dữ liệu điện hộ gia đình theo phút dùng cho thống kê, phân tích bất thường theo luật và huấn luyện nhánh Household Ridge.
