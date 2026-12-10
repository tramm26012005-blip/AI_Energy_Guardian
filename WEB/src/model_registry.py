"""Local model versions with reproducible evaluation and no uploaded pickle loading."""
from contextlib import closing
from datetime import datetime
import hashlib
import json
from pathlib import Path
import uuid

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import StandardScaler

import src.database as db
from src.admin_services import now_text, require_admin
from src.model_loader import MODELS_DIR, CORE_FEATURES, check_model_integrity, load_prediction_model

REGISTRY_DIR = Path(MODELS_DIR) / 'versions'
FEATURES = ['lag_1','lag_2','lag_3','lag_6','lag_144','mean_6','hour_sin','hour_cos','weekday','weekend']
APPLIANCE_FILES = ['full_pipeline.pkl','best_model.pkl','linear_regression.pkl','random_forest.pkl','xgboost.pkl']


def digest(path):
    with open(path,'rb') as source:
        return hashlib.file_digest(source,'sha256').hexdigest()


def list_versions():
    with closing(db.get_connection()) as connection:
        rows=connection.execute('SELECT * FROM model_versions ORDER BY created_at DESC,id DESC').fetchall()
    return [dict(row) for row in rows]


def register_existing(actor):
    require_admin(actor)
    integrity=check_model_integrity()
    registered=0
    with closing(db.get_connection()) as connection, connection:
        for filename in APPLIANCE_FILES:
            meta=integrity.get('files',{}).get(filename,{})
            if not meta.get('verified'):
                continue
            version='appliances-'+filename+'-'+meta['actual'][:12]
            metadata=dict(dataset='Appliances',horizon_minutes=10,unit='Wh / 10 phút',features=CORE_FEATURES,
                          evaluation=None,note='Chưa có đánh giá trên dữ liệu điện hộ gia đình; không suy luận từ tên tệp.')
            cursor=connection.execute('INSERT OR IGNORE INTO model_versions VALUES(?,?,?,?,?,?,?,?,0)',
              (version,'appliances',filename,filename,meta['actual'],now_text(),actor,json.dumps(metadata,ensure_ascii=False)))
            registered+=cursor.rowcount
    db.log_action(actor,'REGISTER_MODELS',f'Ghi nhận {registered} phiên bản tệp cục bộ đã khớp checksum')
    return registered


def activate_version(version_id,actor):
    require_admin(actor)
    with closing(db.get_connection()) as connection:
        row=connection.execute('SELECT * FROM model_versions WHERE id=?',(version_id,)).fetchone()
    if not row:
        raise ValueError('Không tìm thấy phiên bản.')
    row=dict(row)
    path=version_path(row)
    if not path.is_file() or digest(path)!=row['sha256']:
        raise ValueError('Tệp mô hình thiếu hoặc đã thay đổi. Không kích hoạt.')
    if row['domain']=='appliances':
        _,fallback,_=load_prediction_model(row['filename'])
        if fallback:
            raise ValueError('Pipeline không tương thích hoặc không khớp checksum. Không kích hoạt.')
    with closing(db.get_connection()) as connection, connection:
        connection.execute('UPDATE model_versions SET active=0 WHERE domain=?',(row['domain'],))
        connection.execute('UPDATE model_versions SET active=1 WHERE id=?',(version_id,))
        if row['domain']=='appliances':
            connection.execute('''INSERT INTO system_settings VALUES('active_prediction_model',?,'Tệp mặc định cho trang dự đoán')
              ON CONFLICT(setting_key) DO UPDATE SET setting_value=excluded.setting_value''',(row['filename'],))
    db.log_action(actor,'ACTIVATE_MODEL',f'{row["domain"]}: {version_id}')


def version_path(row):
    if row['domain']=='appliances' and row['filename'] in APPLIANCE_FILES:
        return Path(MODELS_DIR)/row['filename']
    candidate=(REGISTRY_DIR/row['filename']).resolve()
    if candidate.parent!=REGISTRY_DIR.resolve() or candidate.suffix!='.json':
        raise ValueError('Đường dẫn phiên bản không hợp lệ.')
    return candidate


def household_features(periods, require_target=True):
    # Reindex to a complete grid: shift(144) means 24h, never 144 available observations.
    actual=periods['actual_wh'].reindex(pd.date_range(periods.index.min(),periods.index.max(),freq='10min'))
    frame=pd.DataFrame({'target':actual})
    for lag in (1,2,3,6,144):
        frame[f'lag_{lag}']=actual.shift(lag)
    frame['mean_6']=actual.shift(1).rolling(6,min_periods=6).mean()
    hour=frame.index.hour+frame.index.minute/60
    frame['hour_sin']=np.sin(2*np.pi*hour/24)
    frame['hour_cos']=np.cos(2*np.pi*hour/24)
    frame['weekday']=frame.index.dayofweek
    frame['weekend']=(frame.index.dayofweek>=5).astype(int)
    return frame.replace([np.inf,-np.inf],np.nan).dropna(subset=FEATURES+(['target'] if require_target else []))


def train_household(actor, periods=None):
    require_admin(actor)
    from src.dataset_stats import get_anomaly_dataset, DATA_PATH
    periods=get_anomaly_dataset() if periods is None else periods
    frame=household_features(periods)
    split=int(len(frame)*.8)
    if split<100 or len(frame)-split<20:
        raise ValueError('Cần ít nhất 125 chu kỳ có đầy đủ lịch sử để huấn luyện và kiểm thử.')
    train,test=frame.iloc[:split],frame.iloc[split:]
    scaler=StandardScaler().fit(train[FEATURES])
    model=Ridge(alpha=1.0).fit(scaler.transform(train[FEATURES]),train.target)
    predicted=np.maximum(0,model.predict(scaler.transform(test[FEATURES])))
    scores=dict(mae=float(mean_absolute_error(test.target,predicted)),
                rmse=float(np.sqrt(mean_squared_error(test.target,predicted))),
                r2=float(r2_score(test.target,predicted)) if test.target.var()>0 else None)
    version='household-ridge-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6]
    metadata=dict(dataset='Household',unit='Wh / 10 phút',horizon_minutes=10,features=FEATURES,
                  train_rows=len(train),test_rows=len(test),train_start=str(train.index.min()),
                  train_end=str(train.index.max()),test_start=str(test.index.min()),test_end=str(test.index.max()),
                  evaluation=scores,source_sha256=digest(DATA_PATH),
                  evaluation_protocol='80/20 theo thời gian; các độ trễ chỉ dùng số đo quá khứ; dự báo một bước.')
    payload=dict(features=FEATURES,mean=scaler.mean_.tolist(),scale=scaler.scale_.tolist(),
                 coefficients=model.coef_.tolist(),intercept=float(model.intercept_),metadata=metadata)
    REGISTRY_DIR.mkdir(parents=True,exist_ok=True)
    path=REGISTRY_DIR/(version+'.json')
    path.write_text(json.dumps(payload,ensure_ascii=False,allow_nan=False),encoding='utf-8')
    with closing(db.get_connection()) as connection, connection:
        connection.execute('INSERT INTO model_versions VALUES(?,?,?,?,?,?,?,?,0)',
          (version,'household','Ridge',path.name,digest(path),now_text(),actor,json.dumps(metadata,ensure_ascii=False,allow_nan=False)))
    db.log_action(actor,'TRAIN_MODEL',f'{version}; train={len(train)}, test={len(test)}; MAE={scores["mae"]:.4f} Wh/10 phút')
    return version


def predict_household(version_id, values):
    with closing(db.get_connection()) as connection:
        row=connection.execute("SELECT * FROM model_versions WHERE id=? AND domain='household'",(version_id,)).fetchone()
    if not row:
        raise ValueError('Không tìm thấy phiên bản điện hộ gia đình.')
    path=version_path(dict(row))
    if digest(path)!=row['sha256']:
        raise ValueError('Tệp phiên bản đã thay đổi.')
    model=json.loads(path.read_text(encoding='utf-8'))
    if model['features']!=FEATURES:
        raise ValueError('Danh sách đầu vào không khớp.')
    vector=np.array([float(values[key]) for key in FEATURES])
    if not np.isfinite(vector).all():
        raise ValueError('Đầu vào phải là các số hữu hạn.')
    scaled=(vector-np.array(model['mean']))/np.array(model['scale'])
    return max(0,float(scaled@np.array(model['coefficients'])+model['intercept']))
