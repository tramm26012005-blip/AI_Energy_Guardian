# AI Energy Guardian

Ứng dụng Streamlit hỗ trợ dự đoán điện năng theo chu kỳ 10 phút, phân tích bất thường theo luật, ước tính hóa đơn và mô phỏng tiết kiệm điện. Giao diện phân quyền User/Admin.

## Chạy trên Windows (PowerShell)

Cài Python 3.12, mở PowerShell tại thư mục repository rồi chạy:

```powershell
Expand-Archive -LiteralPath '.\individual+household+electric+power+consumption\household_power_consumption.zip' -DestinationPath '.\individual+household+electric+power+consumption'
cd WEB
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\run_app.bat
```

Chỉ giải nén một lần. Nếu `household_power_consumption.txt` đã tồn tại thì bỏ qua bước giải nén.

Mở http://localhost:8501. Cơ sở dữ liệu cục bộ được tạo khi chạy ứng dụng; tài khoản và lịch sử trên máy phát triển không được đưa vào repository.

Tài khoản demo mặc định:

| Vai trò | Tài khoản | Mật khẩu |
| --- | --- | --- |
| Admin | `admin` | `admin123` |
| User | `user1` | `user123` |

Các tài khoản này phục vụ demo cục bộ. Nhánh Household cần được admin huấn luyện và kích hoạt ở trang **Quản lý mô hình AI** trước khi User sử dụng.

## Dữ liệu

- [UCI Appliances Energy Prediction](https://archive.ics.uci.edu/dataset/374/appliances+energy+prediction): `WEB/database/energydata_complete.csv`, dữ liệu năm 2016 theo chu kỳ 10 phút. Nguồn: Candanedo, L. (2017), DOI: 10.24432/C5VC8G, CC BY 4.0.
- [UCI Individual Household Electric Power Consumption](https://archive.ics.uci.edu/dataset/235/individual+household+electric+power+consumption): dữ liệu 2006–2010 theo phút. Nguồn: Hebrail, G. & Berard, A. (2006), DOI: 10.24432/C58K54, CC BY 4.0. Tệp gốc lớn hơn 100 MB nên được đóng gói trong ZIP; giải nén theo hướng dẫn trên.

## Phạm vi hiện tại

- Dự đoán Appliances dùng mô hình đã lưu và đầu vào nhập tay; Household dùng lịch sử nguồn với Ridge.
- Phân tích bất thường sử dụng bộ luật. Nhập tay hỗ trợ ngày giờ riêng, phân biệt tình huống giả định và số đo thực do người dùng khai báo; kết quả nhập tay chỉ giữ trong phiên và có thể tải CSV.
- Tải CSV/Excel phục vụ khám phá tại trang tải dữ liệu, chưa tự chuyển sang mô hình.
- Chưa kết nối công tơ thời gian thực. Biểu giá hóa đơn là cấu hình của dự án, chưa xác nhận là giá hiện hành.

Xem [hướng dẫn trong WEB](WEB/README.md) và [kết quả thực nghiệm](WEB/reports/verified_metrics.json).
