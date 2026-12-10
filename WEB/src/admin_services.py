"""Persistent admin operations. Counts come from SQLite; observations are not uptime."""
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
import sqlite3
import json
import math

import pandas as pd

import src.database as db


def now_text():
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def require_admin(actor):
    with closing(db.get_connection()) as connection:
        row = connection.execute('SELECT role,status FROM users WHERE username=?', (actor,)).fetchone()
    if not row or row['role'] != 'admin' or row['status'] != 'active':
        raise PermissionError('Tài khoản quản trị đang hoạt động mới được thực hiện thao tác này.')


def init_admin_schema():
    with closing(db.get_connection()) as connection, connection:
        backup=Path(db.DB_DIR)/'before_admin_features.sqlite'
        if not backup.exists():
            with closing(sqlite3.connect(str(backup))) as destination:
                connection.backup(destination)
        connection.executescript('''
        CREATE TABLE IF NOT EXISTS admin_alerts (
          id INTEGER PRIMARY KEY, prediction_id INTEGER UNIQUE NOT NULL REFERENCES predictions(id),
          created_at TEXT NOT NULL, severity TEXT NOT NULL, message TEXT NOT NULL,
          state TEXT NOT NULL DEFAULT 'new' CHECK(state IN ('new','read','resolved')),
          updated_at TEXT, updated_by TEXT, note TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS prediction_reconciliations (
          prediction_id INTEGER PRIMARY KEY REFERENCES predictions(id), actual_wh REAL NOT NULL CHECK(actual_wh>=0),
          period_start TEXT NOT NULL, period_end TEXT NOT NULL, source TEXT NOT NULL,
          note TEXT NOT NULL, reconciled_at TEXT NOT NULL, reconciled_by TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS health_observations (
          id INTEGER PRIMARY KEY, checked_at TEXT NOT NULL, database_ok INTEGER NOT NULL,
          dataset_ok INTEGER NOT NULL, model_ok INTEGER NOT NULL, details TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS idx_predictions_timestamp ON predictions(timestamp);
        CREATE INDEX IF NOT EXISTS idx_alerts_created ON admin_alerts(created_at);
        CREATE INDEX IF NOT EXISTS idx_health_checked ON health_observations(checked_at);
        CREATE TABLE IF NOT EXISTS model_versions (
          id TEXT PRIMARY KEY, domain TEXT NOT NULL, algorithm TEXT NOT NULL,
          filename TEXT NOT NULL, sha256 TEXT NOT NULL, created_at TEXT NOT NULL,
          created_by TEXT NOT NULL, metadata_json TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 0);
        CREATE UNIQUE INDEX IF NOT EXISTS idx_active_domain ON model_versions(domain) WHERE active=1;
        ''')


def sync_alerts():
    """Backfill alerts idempotently, retaining the prediction's original classification."""
    with closing(db.get_connection()) as connection, connection:
        connection.execute('''INSERT OR IGNORE INTO admin_alerts
          (prediction_id,created_at,severity,message)
          SELECT id,timestamp,CASE WHEN anomaly_status LIKE '%NGUY%' OR anomaly_status LIKE '%Bất thường%'
          THEN 'critical' ELSE 'warning' END,anomaly_status FROM predictions
          WHERE COALESCE(TRIM(anomaly_status),'') NOT IN ('','Bình thường','Trong ngưỡng','Trong ngưỡng theo dõi')''')


def date_bounds(start, end):
    start, end = pd.Timestamp(start).normalize(), pd.Timestamp(end).normalize()
    if start > end:
        raise ValueError('Ngày bắt đầu phải trước hoặc bằng ngày kết thúc.')
    return str(start), str(end + pd.Timedelta(days=1))


def predictions_frame(start, end, username=None, status=None):
    lower, upper = date_bounds(start, end)
    sql = '''SELECT p.*,r.actual_wh AS verified_actual_wh,r.period_start,r.period_end,r.source,
      r.reconciled_at,r.reconciled_by FROM predictions p
      LEFT JOIN prediction_reconciliations r ON r.prediction_id=p.id
      WHERE p.timestamp>=? AND p.timestamp<?'''
    params = [lower, upper]
    if username:
        sql += ' AND p.username=?'
        params.append(username)
    if status:
        sql += ' AND p.anomaly_status=?'
        params.append(status)
    with closing(db.get_connection()) as connection:
        frame = pd.read_sql_query(sql + ' ORDER BY p.timestamp DESC,p.id DESC', connection, params=params)
    return frame


def alerts_frame(start=None, end=None):
    sync_alerts()
    sql = '''SELECT a.*,p.username,p.predicted_wh,p.hour FROM admin_alerts a
             JOIN predictions p ON p.id=a.prediction_id'''
    params = []
    if start is not None:
        sql += ' WHERE a.created_at>=? AND a.created_at<?'
        params = list(date_bounds(start, end))
    with closing(db.get_connection()) as connection:
        return pd.read_sql_query(sql + ' ORDER BY a.created_at DESC,a.id DESC', connection, params=params)


def set_alert_state(alert_id, state, note, actor):
    require_admin(actor)
    if state not in ('read','resolved'):
        raise ValueError('Trạng thái không hợp lệ.')
    if state == 'resolved' and not note.strip():
        raise ValueError('Cần ghi rõ cách xử lý trước khi đóng cảnh báo.')
    with closing(db.get_connection()) as connection, connection:
        cursor = connection.execute('''UPDATE admin_alerts SET state=?,note=?,updated_at=?,updated_by=? WHERE id=?''',
                                    (state,note.strip(),now_text(),actor,int(alert_id)))
        if cursor.rowcount != 1:
            raise ValueError('Không tìm thấy cảnh báo.')
    db.log_action(actor,'ALERT_UPDATE',f'Cảnh báo #{alert_id}: {state}; {note.strip()}')


def reconcile_prediction(prediction_id, actual_wh, start, end, source, note, actor):
    require_admin(actor)
    if not math.isfinite(actual_wh) or actual_wh < 0 or not source.strip() or not note.strip():
        raise ValueError('Số đo phải hữu hạn, không âm; cần nguồn số đo và ghi chú đối soát.')
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    if end - start != pd.Timedelta(minutes=10):
        raise ValueError('Cần đúng chu kỳ 10 phút, đơn vị Wh; không nhập kWh hoặc công suất W.')
    with closing(db.get_connection()) as connection, connection:
        row = connection.execute('SELECT features_json,hour FROM predictions WHERE id=?',(int(prediction_id),)).fetchone()
        if not row:
            raise ValueError('Không tìm thấy lượt dự đoán.')
        metadata = json.loads(row['features_json'] or '{}')
        if metadata.get('horizon_minutes') != 10:
            raise ValueError('Bản ghi cũ chưa có thông tin chu kỳ dự đoán nên không thể đối soát tin cậy.')
        if metadata.get('target_period') and start != pd.Timestamp(metadata['target_period']):
            raise ValueError('Kỳ đo không khớp thời điểm đích đã lưu của dự đoán.')
        connection.execute('''INSERT INTO prediction_reconciliations VALUES(?,?,?,?,?,?,?,?)
          ON CONFLICT(prediction_id) DO UPDATE SET actual_wh=excluded.actual_wh,
          period_start=excluded.period_start,period_end=excluded.period_end,source=excluded.source,
          note=excluded.note,reconciled_at=excluded.reconciled_at,reconciled_by=excluded.reconciled_by''',
          (int(prediction_id),actual_wh,str(start),str(end),source.strip(),note.strip(),now_text(),actor))
        connection.execute('UPDATE predictions SET actual_wh=? WHERE id=?',(actual_wh,int(prediction_id)))
    db.log_action(actor,'RECONCILE_PREDICTION',f'Dự đoán #{prediction_id}: {actual_wh:g} Wh; {start}–{end}; {source}')


def window_summary(start, end):
    lower, upper = date_bounds(start, end)
    sync_alerts()
    with closing(db.get_connection()) as connection:
        users = connection.execute('SELECT COUNT(*) FROM users').fetchone()[0]
        joined = connection.execute('SELECT COUNT(*) FROM users WHERE created_at>=? AND created_at<?',(lower,upper)).fetchone()[0]
        predictions = connection.execute('SELECT COUNT(*) FROM predictions WHERE timestamp>=? AND timestamp<?',(lower,upper)).fetchone()[0]
        alerts = connection.execute('SELECT COUNT(*) FROM admin_alerts WHERE created_at>=? AND created_at<?',(lower,upper)).fetchone()[0]
    return dict(users=users,new_users=joined,predictions=predictions,alerts=alerts)


def period_comparison(start, end):
    current = window_summary(start,end)
    length = (pd.Timestamp(end).normalize()-pd.Timestamp(start).normalize()).days+1
    previous = window_summary(pd.Timestamp(start)-pd.Timedelta(days=length),pd.Timestamp(start)-pd.Timedelta(days=1))
    delta = {key: ((current[key]-previous[key])/previous[key]*100 if previous[key] else None)
             for key in ('new_users','predictions','alerts')}
    return current,previous,delta


def reconciliation_metrics(frame):
    paired = frame.dropna(subset=['verified_actual_wh']).copy()
    if paired.empty:
        return {'samples':0,'mae':None,'rmse':None,'r2':None}
    difference = paired['predicted_wh']-paired['verified_actual_wh']
    denominator = ((paired['verified_actual_wh']-paired['verified_actual_wh'].mean())**2).sum()
    return dict(samples=len(paired),mae=float(difference.abs().mean()),rmse=float((difference.pow(2).mean())**.5),
                r2=float(1-difference.pow(2).sum()/denominator) if len(paired)>1 and denominator>0 else None)


def collect_health(force=False):
    from src.dataset_stats import DATA_PATH
    from src.model_loader import check_model_integrity
    with closing(db.get_connection()) as connection:
        latest = connection.execute('SELECT checked_at FROM health_observations ORDER BY id DESC LIMIT 1').fetchone()
        if latest and not force and datetime.now()-datetime.fromisoformat(latest[0]) < timedelta(seconds=60):
            return
        database_ok = connection.execute('PRAGMA quick_check').fetchone()[0] == 'ok'
    details = []
    dataset_ok = DATA_PATH.is_file() and DATA_PATH.stat().st_size > 0
    try:
        integrity = check_model_integrity()
        model_ok = bool(integrity.get('is_safe'))
        if not model_ok:
            details.append('Checksum mô hình chưa khớp đầy đủ')
    except (OSError, ValueError) as error:
        model_ok = False
        details.append(str(error))
    with closing(db.get_connection()) as connection, connection:
        connection.execute('INSERT INTO health_observations(checked_at,database_ok,dataset_ok,model_ok,details) VALUES(?,?,?,?,?)',
                           (now_text(),database_ok,dataset_ok,model_ok,json.dumps(details,ensure_ascii=False)))


def health_frame(start, end):
    lower,upper=date_bounds(start,end)
    with closing(db.get_connection()) as connection:
        return pd.read_sql_query('SELECT * FROM health_observations WHERE checked_at>=? AND checked_at<? ORDER BY id DESC',connection,params=[lower,upper])


def activity_frame(start,end):
    lower,upper=date_bounds(start,end)
    with closing(db.get_connection()) as connection:
        return pd.read_sql_query('SELECT id,username,action,details,timestamp,severity FROM audit_logs WHERE timestamp>=? AND timestamp<? ORDER BY id DESC',connection,params=[lower,upper])
