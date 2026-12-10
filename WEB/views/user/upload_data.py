"""Inspect an uploaded dataset without replacing source data or retraining models."""
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st
from src.admin_appearance import apply_admin_appearance

st.html("<style>" + (Path(__file__).resolve().parents[2] / "assets" / "upload_data.css").read_text(encoding="utf-8") + "</style>")
apply_admin_appearance()

with st.container(key="upload_page", gap="small"):
    with st.container(key="upload_header", gap="small"):
        st.markdown(":material/home:  Dữ liệu / Tải và kiểm tra dữ liệu")
        st.title("Tải và kiểm tra dữ liệu", anchor=False)
        st.write("Đọc CSV / Excel, kiểm tra chất lượng và khám phá các thông số tiêu thụ điện.")

    @st.cache_data(max_entries=3, show_spinner="Đang đọc dữ liệu…")
    def read_dataset(content, extension):
        if extension == ".xlsx":
            frame = pd.read_excel(BytesIO(content))
        else:
            try:
                frame = pd.read_csv(BytesIO(content), sep=None, engine="python", encoding="utf-8-sig")
            except UnicodeDecodeError:
                frame = pd.read_csv(BytesIO(content), sep=None, engine="python", encoding="cp1252")
        frame.columns = frame.columns.astype(str).str.strip()
        if frame.empty:
            raise ValueError("Tệp không có dòng dữ liệu.")
        if frame.columns.duplicated().any():
            raise ValueError("Tên cột bị trùng sau khi loại bỏ khoảng trắng.")
        return frame

    input_column, guide_column = st.columns([2.1, 1], gap="small")
    with input_column:
        with st.container(border=True, key="upload_source_card", gap="small"):
            st.subheader(":material/create_new_folder: 01 · Chọn dữ liệu", anchor=False)
            st.html('<div class="upload-file-art" aria-hidden="true"><span><b>CSV</b></span><span><b>X</b></span><i></i></div>')
            st.caption("Tải tệp từ máy tính hoặc mở bộ Appliances có sẵn trong dự án.")
            source = st.radio("Nguồn dữ liệu", ["Tải tệp mới", "CSV Appliances trong dự án"], horizontal=True, key="upload_source", format_func=lambda value: "Sử dụng dataset trong dự án" if value == "CSV Appliances trong dự án" else value)
            frame = None
            name = None
            try:
                if source == "Tải tệp mới":
                    uploaded = st.file_uploader("Chọn CSV hoặc Excel (tối đa 15 MB)", type=["csv", "xlsx"], key="dataset_upload", max_upload_size=15, help="Hỗ trợ .csv và .xlsx. Giới hạn 15 MB mỗi tệp.")
                    if uploaded is not None:
                        if uploaded.size > 15 * 1024 * 1024:
                            st.error("Tệp vượt quá 15 MB.")
                            st.stop()
                        frame = read_dataset(uploaded.getvalue(), Path(uploaded.name).suffix.lower())
                        name = uploaded.name
                else:
                    root = Path(__file__).resolve().parents[2]
                    candidates = [root / "database" / "energydata_complete.csv", root.parent / "energydata_complete.csv", root.parent.parent / "energydata_complete.csv"]
                    path = next((p for p in candidates if p.exists()), None)
                    if path is None:
                        st.info("Chưa có CSV trong dự án. Chọn Tải tệp mới để xem dữ liệu của bạn.")
                    else:
                        frame = read_dataset(path.read_bytes(), ".csv")
                        name = path.name
                        st.caption(f"Đường dẫn đang đọc: {path}")
            except (ValueError, OSError, ImportError, pd.errors.ParserError) as error:
                st.error(f"Không đọc được tệp: {error}")
                st.stop()

    with guide_column:
        with st.container(border=True, key="upload_guide", gap="small"):
            st.subheader(":material/description: Thông tin tệp", anchor=False)
            st.markdown(":material/description: **Định dạng:** CSV hoặc Excel (.xlsx)")
            st.markdown(":material/cloud_upload: **Dung lượng:** tối đa 15 MB / tệp tải lên")
            st.divider()
            st.markdown("**Sau khi chọn dữ liệu**")
            st.write("1. Xem tên tệp, số dòng và số cột.\n2. Kiểm tra ô thiếu và cột thời gian.\n3. Chọn thông số để xem biểu đồ và thống kê.")
        with st.container(border=True, key="upload_session_note"):
            st.subheader(":material/info: Phạm vi sử dụng", anchor=False)
            st.caption("Dữ liệu được giữ trong phiên trình duyệt để xem và phân tích ở trang này. Không ghi đè dữ liệu nguồn, không huấn luyện lại hoặc tự chuyển sang mô hình dự đoán.")


    if frame is not None:
        st.success(f"Đã đọc {name}: {len(frame):,} dòng, {len(frame.columns)} cột.")
        a, b, c = st.columns(3)
        with a.container(border=True, key="upload_rows_card"):
            st.metric("Số dòng dữ liệu", f"{len(frame):,}")
        with b.container(border=True, key="upload_columns_card"):
            st.metric("Số cột", len(frame.columns))
        with c.container(border=True, key="upload_missing_card"):
            st.metric("Ô thiếu dữ liệu", int(frame.isna().sum().sum()))
        with st.container(border=True, key="upload_preview", gap="small"):
            st.subheader("02 · Xem trước dữ liệu", anchor=False)
            st.caption(f"Hiển thị {min(100, len(frame)):,} dòng đầu từ tệp đang chọn. Bảng giữ nguyên giá trị dữ liệu.")
            st.dataframe(frame.head(100), width="stretch", hide_index=False, alt="100 dòng đầu của dữ liệu đã chọn")
        numeric = frame.select_dtypes(include="number").columns.tolist()
        if {"date", "Appliances"}.issubset(frame.columns):
            st.info("Nhận diện bộ Appliances. CSV này khác tập điện hộ gia đình dùng trên trang Quản lý dữ liệu và Phân tích bất thường.")
        with st.container(border=True, key="upload_analysis", gap="small"):
            st.subheader("03 · Biểu đồ và thống kê", anchor=False)
            time_cols = [col for col in ("date", "timestamp", "datetime") if col in frame.columns]
            time_col = st.selectbox("Cột thời gian", ["Thứ tự dòng"] + time_cols, key="upload_time")
            times = None
            if time_col != "Thứ tự dòng":
                times = pd.to_datetime(frame[time_col], errors="coerce")
                st.write(f"Thời gian: {times.min()} → {times.max()}")
                invalid = int(times.isna().sum())
                if invalid:
                    st.warning(f"Có {invalid:,} mốc thời gian không hợp lệ; các dòng này bị loại khỏi biểu đồ thời gian.")
                if times.duplicated().any():
                    st.warning("Có mốc thời gian trùng; cần kiểm tra trước khi đánh giá mô hình.")
            if numeric:
                st.markdown("**Chọn thông số để khám phá dữ liệu**")
                selected = st.selectbox("Thông số", numeric, index=numeric.index("Appliances") if "Appliances" in numeric else 0, key="upload_measure")
                limit = st.selectbox("Số mẫu đầu để vẽ", [300, 1000, 5000], key="upload_limit")
                values = frame[selected].replace([np.inf, -np.inf], np.nan)
                plot = pd.DataFrame({selected: values.head(limit).to_numpy()})
                if times is not None:
                    plot.index = pd.DatetimeIndex(times.head(limit))
                    plot = plot[plot.index.notna()].sort_index()
                st.line_chart(plot, height=223, alt=f"Diễn biến {selected} trên các mẫu đầu")
                st.dataframe(frame[numeric].describe().T, width="stretch", alt="Thống kê các cột số")
            else:
                st.warning("Không có cột số để vẽ biểu đồ. Kiểm tra dấu phân cách và định dạng số.")
        st.caption("Đọc tệp thành công không xác nhận dữ liệu tương thích với mô hình hoặc mô hình có độ chính xác cao.")
    else:
        with st.container(border=True, key="upload_empty", gap="small"):
            st.html("""
            <div class="upload-empty-state">
                <div class="upload-empty-icon" aria-hidden="true"></div>
                <div class="upload-empty-copy">
                    <h3>Chưa có dữ liệu để hiển thị</h3>
                    <p>Chọn tệp ở phía trên để xem bảng dữ liệu, chất lượng dữ liệu và biểu đồ.</p>
                    <p>Các chỉ số sẽ xuất hiện sau khi đọc và kiểm tra tệp thành công.</p>
                </div>
                <div class="upload-empty-art" aria-hidden="true"><span></span><i></i></div>
            </div>
            """)
