import json
from html import escape
import streamlit as st
from src import model_registry as registry
from src.admin_ui import admin_page

actor = admin_page("Quản lý phiên bản mô hình AI", show_title=False)
st.html("""
<style>
[data-testid="stMainBlockContainer"]:has(.st-key-versions_header) {
    margin-top: 0 !important; max-width: 1680px !important;
    padding: 1rem clamp(1rem, 2vw, 2rem) 2rem !important;
}
[data-testid="stAppViewContainer"]:has(.st-key-versions_header) { background: #eef4fa !important; }
.st-key-versions_header h1 { font-size: clamp(1.6rem, 2.6vw, 2.35rem); color: #102b2c; }
.st-key-versions_trial, .st-key-versions_list, .st-key-versions_select, .st-key-versions_details {
    border: 1px solid #dce8ef !important; border-radius: 16px !important;
    background: #fbfdfd; padding: 14px 18px !important;
    box-shadow: 0 3px 9px #163e5610;
}
.st-key-versions_actions button[kind="primary"] { background: #187b36; border-color: #187b36; color: white; }
.st-key-versions_actions button, .st-key-versions_footer button { border-radius: 13px; font-weight: 700; }
.st-key-versions_actions button[kind="primary"] { background: #07852c; }
.st-key-versions_footer [data-testid="stDownloadButton"] button,
.st-key-versions_trial button { background: #e3f7e9; border-color: #abd8b9; color: #124625; }
.versions-table-wrap { overflow: auto; border-radius: 11px; max-height: 370px; }
.versions-table { width: 100%; border-collapse: collapse; font-size: .85rem; white-space: nowrap; }
.versions-table th, .versions-table td { text-align: left; padding: 6px 12px; }
.versions-table th { position: sticky; top: 0; background: #d8f0df; color: #142e23; }
.versions-table tbody tr:nth-child(even) { background: #f0f5fa; }
.version-domain { border-radius: 20px; padding: 2px 9px; font-weight: 700; }
.version-domain.appliances { background: #a6e9ae; color: #114f25; }
.version-domain.household { background: #bbdafa; color: #174e8d; }
</style>
""")
st.caption("Trang chủ › Quản lý mô hình AI › Phiên bản mô hình")
with st.container(key="versions_header", gap="small"):
    st.title(":material/layers: Quản lý phiên bản mô hình AI", anchor=False)
    st.caption('Hai miền tách biệt: Appliances dùng 15 đầu vào nhập tay; Household dùng lịch sử điện hộ gia đình theo chu kỳ 10 phút.')
with st.container(key="versions_actions", gap="small"):
    selected_action = st.session_state.get("versions_selected_action")

    def select_action(action):
        st.session_state["versions_selected_action"] = action

    with st.container(horizontal=True, gap="medium"):
        register = st.button(
            "Ghi nhận các mô hình Appliances hiện có", icon=":material/check:" if selected_action == "register" else ":material/visibility:",
            type="primary" if selected_action == "register" else "secondary",
            key="versions_register", on_click=select_action, args=("register",),
        )
        train = st.button(
            "Huấn luyện phiên bản Household mới", icon=":material/sync:",
            type="primary" if selected_action == "train" else "secondary",
            key="versions_train", on_click=select_action, args=("train",),
        )
    if register:
        try:
            count=registry.register_existing(actor)
            st.success(f'Đã ghi nhận {count} phiên bản mới có checksum khớp.')
        except (ValueError,OSError) as error:
            st.error(str(error))
    if train:
        try:
            with st.spinner('Đang huấn luyện và đánh giá trên dữ liệu thực…'):
                version=registry.train_household(actor)
            st.success(f'Đã lưu phiên bản: {version}')
        except (ValueError,OSError) as error:
            st.error(str(error))
    st.info('Huấn luyện Household tạo phiên bản Ridge mới từ dữ liệu nguồn, chia 80/20 theo thời gian. Không thay thế pipeline Appliances hoặc tự kích hoạt phiên bản mới.')

versions=registry.list_versions()
if versions:
    with st.container(border=True, key="versions_list"):
        st.subheader(":material/list: Danh sách phiên bản mô hình", anchor=False)
        columns = [("id", "id"), ("domain", "domain"), ("algorithm", "algorithm"),
                   ("filename", "filename"), ("sha256", "SHA-256"), ("active", "Trạng thái")]
        headings = "".join(f'<th scope="col">{label}</th>' for _, label in columns)
        rows = []
        for version in versions:
            cells = []
            for key, _ in columns:
                value = escape(str(version[key]))
                if key == "domain" and value in {"appliances", "household"}:
                    value = f'<span class="version-domain {value}">{value}</span>'
                elif key == "active":
                    value = "Mặc định" if version[key] else "—"
                cells.append(f"<td>{value}</td>")
            rows.append("<tr>" + "".join(cells) + "</tr>")
        st.html(f'<div class="versions-table-wrap"><table class="versions-table" aria-label="Danh sách phiên bản mô hình"><thead><tr>{headings}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')
    selection, details = st.columns([1, 1.12], gap="medium")
    with selection.container(border=True, key="versions_select"):
        st.subheader(":material/layers: Phiên bản cần xem hoặc kích hoạt", anchor=False)
        selected = st.selectbox("Phiên bản mô hình", [row["id"] for row in versions], label_visibility="collapsed")
        record = next(row for row in versions if row["id"] == selected)
    with details.container(border=True, key="versions_details"):
        st.subheader(":material/code: Thông tin chi tiết phiên bản", anchor=False)
        with st.expander("Xem chi tiết JSON"):
            st.json(json.loads(record["metadata_json"]), expanded=False)
    with st.container(horizontal=True, gap="medium", key="versions_footer"):
        st.download_button("Tải thông tin phiên bản (JSON)", json.dumps(record, ensure_ascii=False, indent=2),
                           selected + ".json", "application/json", icon=":material/download:")
        if st.button("Dùng phiên bản này làm mặc định cho đúng miền dữ liệu", icon=":material/settings:"):
            try:
                registry.activate_version(selected, actor)
                st.rerun()
            except (ValueError, OSError) as error:
                st.error(str(error))
    if record['domain']=='household':
        with st.container(border=True, key="versions_trial"):
            st.subheader(":material/play_arrow: Chạy thử phiên bản trên dữ liệu nguồn", anchor=False)
            st.caption('Đây là kiểm thử trên số đo lịch sử; không phải dự đoán trực tiếp từ công tơ đang hoạt động.')
            if st.button("Dự đoán chu kỳ đầy đủ mới nhất trong tập nguồn", icon=":material/play_arrow:"):
                from src.dataset_stats import get_anomaly_dataset
                frame=registry.household_features(get_anomaly_dataset())
                if frame.empty:
                    st.warning("Dữ liệu nguồn chưa có chu kỳ đầy đủ để chạy thử.")
                    st.stop()
                sample=frame.iloc[-1]
                predicted=registry.predict_household(selected,sample)
                st.metric('Điện năng dự đoán (Wh / 10 phút)',f'{predicted:.2f}')
                st.write(f'Chu kỳ: {frame.index[-1]}; số đo thực tế: {sample.target:.2f} Wh')
else:
    st.info('Chưa có phiên bản được ghi nhận. Dùng các nút phía trên để tạo danh sách.')
