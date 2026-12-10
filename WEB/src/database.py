"""
Module Quản trị Cơ sở dữ liệu SQLite cho Hệ thống AI Energy Guardian.
Bao gồm: Quản lý người dùng, Xác thực đa lớp, Chống Brute-force, Kiểm tra toàn vẹn, Audit Logs và Cấu hình hệ thống.
"""

import os
import sqlite3
import hashlib
import re
from datetime import datetime
import json

DB_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "database")
DB_PATH = os.path.join(DB_DIR, "energy_guardian.db")
MAX_LOGIN_ATTEMPTS = 3

def get_connection():
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    # Kích hoạt chế độ WAL (Write-Ahead Logging) và kiểm tra khóa ngoại
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def hash_password(password: str) -> str:
    """
    Băm mật khẩu kết hợp Salt bảo vệ chống Rainbow Table và tấn công từ điển.
    """
    salt = "ai_energy_guardian_salt_2026_super_secure"
    return hashlib.sha256((password + salt).encode('utf-8')).hexdigest()

def validate_password_strength(password: str) -> tuple[bool, str]:
    """
    Chính sách Mật khẩu mạnh (Strong Password Enforcement):
    - Tối thiểu 8 ký tự
    - Có ít nhất 1 chữ hoa (A-Z)
    - Có ít nhất 1 chữ thường (a-z)
    - Có ít nhất 1 chữ số (0-9)
    - Có ít nhất 1 ký tự đặc biệt (@$!%*?&#^_-)
    """
    if len(password) < 8:
        return False, "Mật khẩu phải có độ dài tối thiểu 8 ký tự!"
    if not re.search(r"[A-Z]", password):
        return False, "Mật khẩu phải chứa ít nhất 1 chữ cái viết hoa (A-Z)!"
    if not re.search(r"[a-z]", password):
        return False, "Mật khẩu phải chứa ít nhất 1 chữ cái viết thường (a-z)!"
    if not re.search(r"[0-9]", password):
        return False, "Mật khẩu phải chứa ít nhất 1 chữ số (0-9)!"
    if not re.search(r"[@$!%*?&#^_\-+=~`|\\:;<>,.]", password):
        return False, "Mật khẩu phải chứa ít nhất 1 ký tự đặc biệt (@, $, !, %, *, ?, &, #, _...)!"
    return True, "Mật khẩu đạt tiêu chuẩn an toàn cao!"

def init_database():
    """Khởi tạo cấu trúc các bảng và nạp dữ liệu mẫu ban đầu"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. Bảng Users (Người dùng & Quản trị viên) kèm chống Brute-force
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        full_name TEXT NOT NULL,
        email TEXT NOT NULL,
        phone TEXT DEFAULT '',
        role TEXT NOT NULL CHECK(role IN ('admin', 'user')),
        status TEXT NOT NULL CHECK(status IN ('active', 'locked')),
        failed_attempts INTEGER DEFAULT 0,
        last_failed_at TEXT DEFAULT '',
        created_at TEXT NOT NULL
    )
    """)
    
    # 2. Bảng Lịch sử dự đoán (Predictions History)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS predictions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        hour INTEGER NOT NULL,
        lights REAL NOT NULL,
        predicted_wh REAL NOT NULL,
        actual_wh REAL DEFAULT 0,
        anomaly_status TEXT DEFAULT 'Bình thường',
        features_json TEXT,
        FOREIGN KEY(username) REFERENCES users(username)
    )
    """)
    
    # 3. Bảng Lịch sử hoạt động hệ thống (System Audit Logs)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS audit_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        action TEXT NOT NULL,
        details TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        severity TEXT DEFAULT 'INFO',
        ip_address TEXT DEFAULT '127.0.0.1'
    )
    """)
    
    # 4. Bảng Cấu hình hệ thống (System Settings)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS system_settings (
        setting_key TEXT PRIMARY KEY,
        setting_value TEXT NOT NULL,
        description TEXT NOT NULL
    )
    """)
    
    conn.commit()
    
    # Tạo tài khoản mặc định nếu chưa có
    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] == 0:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Tài khoản Quản trị viên (Admin)
        cursor.execute("""
        INSERT INTO users (username, password_hash, full_name, email, phone, role, status, failed_attempts, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
        """, (
            "admin",
            hash_password("admin123"),
            "Quản Trị Viên Hệ Thống",
            "admin@energyguardian.vn",
            "0901234567",
            "admin",
            "active",
            now
        ))
        
        # Tài khoản Người dùng mẫu (User)
        cursor.execute("""
        INSERT INTO users (username, password_hash, full_name, email, phone, role, status, failed_attempts, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
        """, (
            "user1",
            hash_password("user123"),
            "Nguyễn Văn An",
            "an.nguyen@gmail.com",
            "0987654321",
            "user",
            "active",
            now
        ))
        
        # Thêm cấu hình mặc định
        default_settings = [
            ("evn_vat_rate", "0.08", "Thuế suất VAT tiền điện (0.08 = 8%)"),
            ("anomaly_night_threshold", "250.0", "Ngưỡng điện năng cảnh báo ban đêm 0h-5h (Wh)"),
            ("anomaly_surge_threshold", "600.0", "Ngưỡng cảnh báo tải cực đại (Wh)"),
            ("maintenance_mode", "false", "Chế độ bảo trì hệ thống (true/false)"),
            ("model_version", "XGBoost-v2.1", "Phiên bản mô hình AI đang phục vụ")
        ]
        cursor.executemany("INSERT OR REPLACE INTO system_settings VALUES (?, ?, ?)", default_settings)
        
        # Ghi log khởi tạo
        cursor.execute("""
        INSERT INTO audit_logs (username, action, details, timestamp, severity, ip_address)
        VALUES (?, ?, ?, ?, 'INFO', '127.0.0.1')
        """, ("system", "SYSTEM_INIT", "Khởi tạo hệ thống và cơ sở dữ liệu an toàn thành công", now))
        
        # Thêm một vài lịch sử dự đoán mẫu cho user1
        sample_preds = [
            ("user1", "2026-11-19 18:30:00", 18, 30.0, 192.5, 185.0, "Bình thường", "{}"),
            ("user1", "2026-11-20 02:00:00", 2, 0.0, 310.0, 340.0, "🚨 NGUY HIỂM", "{}"),
            ("user1", "2026-11-20 08:15:00", 8, 10.0, 105.2, 110.0, "Bình thường", "{}")
        ]
        cursor.executemany("""
        INSERT INTO predictions (username, timestamp, hour, lights, predicted_wh, actual_wh, anomaly_status, features_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, sample_preds)
        
        conn.commit()
        
    conn.close()

# --- XÁC THỰC VÀ BẢO VỆ CHỐNG BRUTE-FORCE ---

def authenticate_user(username, password, ip="127.0.0.1"):
    from hmac import compare_digest

    return _authenticate(username, lambda user: compare_digest(
        hash_password(password), user["password_hash"]
    ), ip)


def normalize_voice_name(value):
    import unicodedata

    folded = unicodedata.normalize("NFD", value.casefold()).replace("đ", "d")
    return " ".join("".join(char for char in folded if not unicodedata.combining(char)).split())


def _ensure_voice_names(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS user_voice_names (
            alias TEXT PRIMARY KEY NOT NULL,
            user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE
        )
    """)


def reserve_login_code(identifier):
    from contextlib import closing
    import time

    with closing(get_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("CREATE TABLE IF NOT EXISTS login_otp_requests (user_id INTEGER PRIMARY KEY, sent_at REAL NOT NULL)")
        row = conn.execute(
            "SELECT id, email FROM users WHERE (username=? OR email=?) AND status='active'",
            (identifier, identifier),
        ).fetchone()
        if not row:
            _ensure_voice_names(conn)
            row = conn.execute("""
                SELECT users.id, users.email
                FROM user_voice_names JOIN users ON users.id = user_voice_names.user_id
                WHERE alias=? AND users.status='active'
            """, (normalize_voice_name(identifier),)).fetchone()
        if not row or not row["email"]:
            return None
        now = time.time()
        previous = conn.execute("SELECT sent_at FROM login_otp_requests WHERE user_id=?", (row["id"],)).fetchone()
        if previous and now - previous["sent_at"] < 60:
            return None
        conn.execute("INSERT OR REPLACE INTO login_otp_requests VALUES (?, ?)", (row["id"], now))
        return dict(row)


def authenticate_email_code(account_id, email, valid_code):
    return _authenticate(account_id, lambda user: valid_code and user["email"] == email,
                         "127.0.0.1", by_id=True, expected_email=email)


def _authenticate(identifier, verify, ip, *, by_id=False, expected_email=None):
    from contextlib import closing

    with closing(get_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        if by_id:
            row = conn.execute("SELECT * FROM users WHERE id=?", (identifier,)).fetchone()
        else:
            row = conn.execute("SELECT * FROM users WHERE username=? OR email=?",
                               (identifier, identifier)).fetchone()
        if not row or (expected_email is not None and row["email"] != expected_email):
            return False, None, "Thông tin đăng nhập không hợp lệ."
        user = dict(row)
        if user["status"] != "active":
            return False, None, "Tài khoản không hoạt động. Liên hệ quản trị viên để kiểm tra."
        success = verify(user)
        failures = 0 if success else (user["failed_attempts"] or 0) + 1
        locked = failures >= MAX_LOGIN_ATTEMPTS
        conn.execute("UPDATE users SET failed_attempts=?, status=?, last_failed_at=? WHERE id=?",
                     (failures, "locked" if locked else "active",
                      "" if success else datetime.now().isoformat(timespec="seconds"), user["id"]))
    action = "LOGIN_SUCCESS" if success else "ACCOUNT_LOCKED_BRUTE_FORCE" if locked else "LOGIN_FAILED"
    log_action(user["username"], action, "Kết quả xác thực đăng nhập", ip,
               severity="INFO" if success else "CRITICAL" if locked else "WARNING")
    if success:
        user.pop("password_hash", None)
        user["failed_attempts"] = 0
        return True, user, "Đăng nhập thành công."
    if locked:
        return False, None, "Tài khoản đã khóa sau 3 lần xác thực sai liên tiếp."
    return False, None, f"Thông tin xác thực sai. Còn {MAX_LOGIN_ATTEMPTS - failures} lần thử."


def register_user(username: str, password: str, full_name: str, email: str, phone: str = "", ip: str = "127.0.0.1", *, voice_name: str = "") -> tuple[bool, str]:
    """Đăng ký tài khoản mới kèm kiểm tra bảo mật dữ liệu đầu vào"""
    # 1. Kiểm tra định dạng username (chỉ chữ, số, gạch dưới, từ 3-30 ký tự)
    if not re.match(r"^[a-zA-Z0-9_]{3,30}$", username):
        return False, "Tên đăng nhập chỉ được gồm chữ cái, số và dấu gạch dưới (3 - 30 ký tự)!"
        
    # 2. Kiểm tra mật khẩu mạnh
    ok_pwd, msg_pwd = validate_password_strength(password)
    if not ok_pwd:
        return False, msg_pwd
        
    # 3. Kiểm tra email hợp lệ
    if not re.match(r"^[\w\.-]+@[\w\.-]+\.\w+$", email):
        return False, "Địa chỉ Email không đúng định dạng!"
        
    alias = normalize_voice_name(voice_name)
    if voice_name.strip() and (len(alias) > 80 or len(alias.split()) < 2 or
                               not all(part.isalpha() for part in alias.split())):
        return False, "Tên gọi bằng giọng nói cần ít nhất hai từ và chỉ gồm chữ cái."

    conn = get_connection()
    cursor = conn.cursor()
    conn.execute("BEGIN IMMEDIATE")
    if alias:
        _ensure_voice_names(conn)
        if conn.execute("SELECT 1 FROM user_voice_names WHERE alias=?", (alias,)).fetchone():
            conn.close()
            return False, "Tên gọi bằng giọng nói đã được sử dụng. Hãy chọn tên khác."
    cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
    if cursor.fetchone():
        conn.close()
        return False, "Tên đăng nhập này đã tồn tại, vui lòng chọn tên khác!"
        
    cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
    if cursor.fetchone():
        conn.close()
        return False, "Email này đã được sử dụng cho một tài khoản khác!"
        
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
    INSERT INTO users (username, password_hash, full_name, email, phone, role, status, failed_attempts, created_at)
    VALUES (?, ?, ?, ?, ?, 'user', 'active', 0, ?)
    """, (username, hash_password(password), full_name, email, phone, now))
    if alias:
        conn.execute("INSERT INTO user_voice_names (alias, user_id) VALUES (?, ?)",
                     (alias, cursor.lastrowid))
    conn.commit()
    conn.close()
    
    log_action(username, "REGISTER", f"Đăng ký tài khoản người dùng mới: {username}", ip, severity="INFO")
    return True, "Đăng ký thành công! Bạn có thể đăng nhập ngay bằng tài khoản vừa tạo."

def get_all_users():
    """Lấy danh sách toàn bộ người dùng trong hệ thống"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT u.id, u.username, u.full_name, u.email, u.phone, u.role, u.status,
           u.failed_attempts, u.created_at, COALESCE(p.prediction_count, 0) AS prediction_count
    FROM users u
    LEFT JOIN (SELECT username, COUNT(*) AS prediction_count FROM predictions GROUP BY username) p
        ON p.username = u.username
    ORDER BY u.id DESC
    """)
    users = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return users

def update_user_status(username: str, new_status: str, admin_username: str):
    """Khóa hoặc Mở khóa tài khoản (Nếu mở khóa thì reset bộ đếm failed_attempts về 0)"""
    conn = get_connection()
    cursor = conn.cursor()
    if new_status == "active":
        cursor.execute("UPDATE users SET status = 'active', failed_attempts = 0 WHERE username = ?", (username,))
    else:
        cursor.execute("UPDATE users SET status = 'locked' WHERE username = ?", (username,))
    conn.commit()
    conn.close()
    
    action = "LOCK_USER" if new_status == "locked" else "UNLOCK_USER"
    severity = "WARNING" if new_status == "locked" else "INFO"
    log_action(admin_username, action, f"Admin {admin_username} đã chuyển trạng thái của {username} thành {new_status} (Reset bộ đếm vi phạm)", severity=severity)
    return True

def add_user_by_admin(username: str, password: str, full_name: str, email: str, phone: str, role: str, status: str, admin_username: str):
    """Admin tạo tài khoản mới trực tiếp"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
    if cursor.fetchone():
        conn.close()
        return False, "Tên tài khoản đã tồn tại!"
        
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
    INSERT INTO users (username, password_hash, full_name, email, phone, role, status, failed_attempts, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
    """, (username, hash_password(password), full_name, email, phone, role, status, now))
    conn.commit()
    conn.close()
    log_action(admin_username, "ADD_USER", f"Admin {admin_username} đã tạo tài khoản {username} với vai trò {role}")
    return True, "Thêm tài khoản thành công!"

def reset_user_password(username: str, new_password: str, admin_username: str):
    """Reset an existing account password and clear failed-login counters."""
    valid, message = validate_password_strength(new_password)
    if not valid:
        return False, message
    conn = get_connection()
    try:
        cursor = conn.execute(
            "UPDATE users SET password_hash = ?, failed_attempts = 0, last_failed_at = '' WHERE username = ?",
            (hash_password(new_password), username),
        )
        if not cursor.rowcount:
            return False, "Tài khoản không còn tồn tại."
        conn.commit()
    finally:
        conn.close()
    log_action(admin_username, "RESET_USER_PASSWORD", f"Admin đặt lại mật khẩu cho {username}")
    return True, "Đã đặt lại mật khẩu và xóa bộ đếm đăng nhập sai."


def delete_user(username: str, admin_username: str):
    """Xóa tài khoản khỏi hệ thống"""
    if username == "admin":
        return False, "Không thể xóa tài khoản Quản trị viên gốc!"
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE username = ?", (username,))
    conn.commit()
    conn.close()
    log_action(admin_username, "DELETE_USER", f"Admin {admin_username} đã xóa tài khoản {username}", severity="WARNING")
    return True, "Xóa tài khoản thành công!"

def update_user_profile(username: str, full_name: str, email: str, phone: str):
    """Cập nhật thông tin cá nhân người dùng"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE users 
    SET full_name = ?, email = ?, phone = ? 
    WHERE username = ?
    """, (full_name, email, phone, username))
    conn.commit()
    conn.close()
    log_action(username, "UPDATE_PROFILE", "Cập nhật thông tin cá nhân")
    return True, "Cập nhật thông tin thành công!"

def change_password(username: str, old_pwd: str, new_pwd: str):
    """Đổi mật khẩu người dùng kèm xác minh mật khẩu mạnh"""
    ok_pwd, msg_pwd = validate_password_strength(new_pwd)
    if not ok_pwd:
        return False, msg_pwd
        
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT password_hash FROM users WHERE username = ?", (username,))
    row = cursor.fetchone()
    if not row or row[0] != hash_password(old_pwd):
        conn.close()
        log_action(username, "CHANGE_PASSWORD_FAILED", "Nhập sai mật khẩu cũ", severity="WARNING")
        return False, "Mật khẩu hiện tại không chính xác!"
        
    cursor.execute("UPDATE users SET password_hash = ? WHERE username = ?", (hash_password(new_pwd), username))
    conn.commit()
    conn.close()
    log_action(username, "CHANGE_PASSWORD_SUCCESS", "Đổi mật khẩu thành công", severity="INFO")
    return True, "Đổi mật khẩu thành công!"

# --- LỊCH SỬ DỰ ĐOÁN & AUDIT LOGS ---

def save_prediction(username: str, hour: int, lights: float, predicted_wh: float, actual_wh: float | None = None, anomaly_status: str = "Bình thường", features: dict = None):
    """Lưu 1 lượt dự đoán vào lịch sử"""
    from src.admin_services import init_admin_schema
    init_admin_schema()
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    feat_str = json.dumps(features or {})
    cursor.execute("""
    INSERT INTO predictions (username, timestamp, hour, lights, predicted_wh, actual_wh, anomaly_status, features_json)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (username, now, hour, lights, predicted_wh, actual_wh, anomaly_status, feat_str))
    prediction_id = cursor.lastrowid
    if anomaly_status.strip() not in ("", "Bình thường", "Trong ngưỡng", "Trong ngưỡng theo dõi"):
        severity = "critical" if "NGUY" in anomaly_status or "Bất thường" in anomaly_status else "warning"
        cursor.execute("""INSERT OR IGNORE INTO admin_alerts(prediction_id,created_at,severity,message)
                          VALUES(?,?,?,?)""", (prediction_id, now, severity, anomaly_status))
    conn.commit()
    conn.close()
    return prediction_id

def get_user_predictions(username: str):
    """Lấy lịch sử dự đoán của một người dùng"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT id, timestamp, hour, lights, predicted_wh, actual_wh, anomaly_status
    FROM predictions
    WHERE username = ?
    ORDER BY id DESC
    """, (username,))
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows

def get_all_predictions():
    """Admin lấy toàn bộ lịch sử dự đoán của hệ thống"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT id, username, timestamp, hour, lights, predicted_wh, actual_wh, anomaly_status
    FROM predictions
    ORDER BY id DESC
    """)
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows

def log_action(username: str, action: str, details: str, ip_address: str = "127.0.0.1", severity: str = "INFO"):
    """
    Ghi nhật ký kiểm toán hệ thống (Audit Trail)
    severity: 'INFO', 'WARNING', 'CRITICAL'
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("""
        INSERT INTO audit_logs (username, action, details, timestamp, severity, ip_address)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (username, action, details, now, severity, ip_address))
        conn.commit()
        conn.close()
    except Exception:
        pass

def get_audit_logs(limit: int = 200, severity_filter: str = None):
    """Admin lấy lịch sử nhật ký kiểm toán hệ thống có thể lọc mức độ cảnh báo"""
    conn = get_connection()
    cursor = conn.cursor()
    if severity_filter and severity_filter != "ALL":
        cursor.execute("""
        SELECT id, username, action, details, timestamp, severity, ip_address
        FROM audit_logs
        WHERE severity = ?
        ORDER BY id DESC
        LIMIT ?
        """, (severity_filter, limit))
    else:
        cursor.execute("""
        SELECT id, username, action, details, timestamp, severity, ip_address
        FROM audit_logs
        ORDER BY id DESC
        LIMIT ?
        """, (limit,))
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows

# --- CẤU HÌNH HỆ THỐNG ---

def get_all_settings():
    """Lấy danh sách toàn bộ cấu hình hệ thống"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT setting_key, setting_value, description FROM system_settings")
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return {r["setting_key"]: r["setting_value"] for r in rows}

def update_setting(key: str, value: str, admin_username: str):
    """Cập nhật giá trị cấu hình hệ thống"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE system_settings SET setting_value = ? WHERE setting_key = ?", (value, key))
    conn.commit()
    conn.close()
    log_action(admin_username, "UPDATE_SETTING", f"Cập nhật thông số {key} = {value}")
    return True


def update_settings(values: dict, admin_username: str):
    """Save a related set of settings atomically."""
    conn = get_connection()
    try:
        with conn:
            for key, value in values.items():
                cursor = conn.execute("UPDATE system_settings SET setting_value = ? WHERE setting_key = ?", (str(value), key))
                if cursor.rowcount != 1:
                    raise ValueError(f"Không tìm thấy tham số {key}.")
    finally:
        conn.close()
    log_action(admin_username, "UPDATE_SETTINGS", "Cập nhật cấu hình: " + ", ".join(values))
    return True
