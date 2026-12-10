"""
Reproducible evaluation, audit, ablation, error analysis, and figure generation
for AI Energy Guardian (UCI Appliances Energy Prediction + Household dataset).

Run from AI_Energy_Guardian/WEB:
    python -m src.evaluate_experiments
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
import pandas as pd
import seaborn as sns
import xgboost as xgb
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

WEB_DIR = Path(__file__).resolve().parents[1]
if str(WEB_DIR) not in sys.path:
    sys.path.insert(0, str(WEB_DIR))

from src.anomaly_detection import classify_periods
from src.dataset_stats import DATA_PATH as HOUSEHOLD_DATA_PATH, _load_anomaly_periods, _summarize
from src.electricity_bill import calculate_evn_bill
from src.model_loader import CORE_FEATURES
from src.model_registry import FEATURES as HOUSEHOLD_FEATURES, household_features
from src.simulation import simulate_what_if

APPLIANCES_CSV = WEB_DIR / "database" / "energydata_complete.csv"
MODELS_DIR = WEB_DIR / "models"
REPORTS_DIR = WEB_DIR / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
METRICS_JSON = REPORTS_DIR / "verified_metrics.json"
RANDOM_SEED = 42


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """Compute regression metrics with consistent Bias = mean(y_true - y_pred)."""
    yt = np.asarray(y_true, dtype=float)
    yp = np.asarray(y_pred, dtype=float)
    res = yt - yp
    return {
        "n": int(len(yt)),
        "mae": float(mean_absolute_error(yt, yp)),
        "rmse": float(np.sqrt(mean_squared_error(yt, yp))),
        "r2": float(r2_score(yt, yp)),
        "bias": float(np.mean(res)),
        "median_ae": float(np.median(np.abs(res))),
    }


def make_xgb_estimator() -> xgb.XGBRegressor:
    """Create XGBoost estimator matching the project's configuration."""
    return xgb.XGBRegressor(
        n_estimators=120,
        learning_rate=0.05,
        max_depth=5,
        min_child_weight=10,
        subsample=0.8,
        colsample_bytree=0.8,
        reg_alpha=1.0,
        reg_lambda=5.0,
        random_state=RANDOM_SEED,
        n_jobs=1,
    )


def build_appliances_features(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Construct the exact 15 CORE_FEATURES without future leakage in lag/rolling."""
    df = raw_df.copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.sort_values("date").reset_index(drop=True)
    df["hour"] = df["date"].dt.hour
    df["dayofweek"] = df["date"].dt.dayofweek
    df["is_weekend"] = (df["dayofweek"] >= 5).astype(int)
    df["hour_sin"] = np.sin(2 * np.pi * df["hour"] / 24)
    df["hour_cos"] = np.cos(2 * np.pi * df["hour"] / 24)

    df["lag_1"] = df["Appliances"].shift(1)
    df["lag_2"] = df["Appliances"].shift(2)
    df["lag_3"] = df["Appliances"].shift(3)
    df["lag_6"] = df["Appliances"].shift(6)
    df["lag_144"] = df["Appliances"].shift(144)

    df["diff_1"] = df["lag_1"] - df["lag_2"]
    df["rolling_mean_3"] = df["Appliances"].shift(1).rolling(window=3).mean()
    df["rolling_mean_6"] = df["Appliances"].shift(1).rolling(window=6).mean()

    df["temp_diff"] = df["T1"] - df["T_out"]
    df["humidity_diff"] = df["RH_1"] - df["RH_out"]

    # Extra strictly-causal exogenous variants (for leakage sensitivity audit) and sensor deltas
    df["lights_lag1"] = df["lights"].shift(1)
    df["temp_diff_lag1"] = df["temp_diff"].shift(1)
    df["humidity_diff_lag1"] = df["humidity_diff"].shift(1)
    df["delta_T1_prev1"] = df["T1"] - df["T1"].shift(1)
    df["delta_T1_next2"] = df["T1"].shift(-2) - df["T1"]
    df["delta_RH1_prev1"] = df["RH_1"] - df["RH_1"].shift(1)
    df["delta_RH1_next2"] = df["RH_1"].shift(-2) - df["RH_1"]
    return df


def run_appliances_audit() -> tuple[dict, pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, np.ndarray]]:
    """Run full verified audit on UCI Appliances dataset and saved models."""
    raw_df = pd.read_csv(APPLIANCES_CSV)
    raw_df["date"] = pd.to_datetime(raw_df["date"], errors="coerce")

    ap = raw_df["Appliances"]
    q1, med, q3 = [float(v) for v in ap.quantile([0.25, 0.5, 0.75])]
    iqr = q3 - q1
    upper_fence = q3 + 1.5 * iqr

    eda_summary = {
        "raw_rows": int(len(raw_df)),
        "raw_cols": int(raw_df.shape[1]),
        "missing_cells": int(raw_df.isna().sum().sum()),
        "duplicate_rows": int(raw_df.duplicated().sum()),
        "date_start": str(raw_df["date"].min()),
        "date_end": str(raw_df["date"].max()),
        "is_monotonic": bool(raw_df["date"].is_monotonic_increasing),
        "appliances_stats": {
            "min": float(ap.min()),
            "max": float(ap.max()),
            "mean": float(ap.mean()),
            "std": float(ap.std()),
            "skew": float(ap.skew()),
            "q1": q1,
            "median": med,
            "q3": q3,
            "iqr": iqr,
            "upper_fence": upper_fence,
            "outliers_gt_upper_fence": int((ap > upper_fence).sum()),
            "outliers_pct": float((ap > upper_fence).mean() * 100),
        },
        "correlations_with_appliances": {
            "lights": float(ap.corr(raw_df["lights"])),
            "T2": float(ap.corr(raw_df["T2"])),
            "T6": float(ap.corr(raw_df["T6"])),
            "RH_out": float(ap.corr(raw_df["RH_out"])),
            "rv1": float(ap.corr(raw_df["rv1"])),
            "rv2": float(ap.corr(raw_df["rv2"])),
        },
        "acf": {
            f"lag_{k}": float(ap.autocorr(k)) for k in (1, 2, 3, 6, 144)
        },
        "hourly_means": {
            int(h): float(v)
            for h, v in raw_df.assign(hour=raw_df["date"].dt.hour)
            .groupby("hour")["Appliances"]
            .mean()
            .items()
        },
        "weekday_mean_wh": float(
            raw_df.assign(is_wk=raw_df["date"].dt.dayofweek >= 5)
            .groupby("is_wk")["Appliances"]
            .mean()
            .loc[False]
        ),
        "weekend_mean_wh": float(
            raw_df.assign(is_wk=raw_df["date"].dt.dayofweek >= 5)
            .groupby("is_wk")["Appliances"]
            .mean()
            .loc[True]
        ),
        "monthly_means": {
            int(m): float(v)
            for m, v in raw_df.assign(month=raw_df["date"].dt.month)
            .groupby("month")["Appliances"]
            .mean()
            .items()
        },
    }

    feat_all = build_appliances_features(raw_df)
    # Keep df_clean aligned with train_local.py (dropna on CORE_FEATURES + target)
    required_cols = CORE_FEATURES + ["Appliances", "lights_lag1", "temp_diff_lag1", "humidity_diff_lag1"]
    df_clean = feat_all.dropna(subset=CORE_FEATURES + ["Appliances"]).copy()
    # Note: lag_144 already drops the first 144 rows, so lights_lag1/temp_diff_lag1/humidity_diff_lag1 are also non-null
    assert df_clean[required_cols].isna().sum().sum() == 0

    train_size = int(len(df_clean) * 0.8)
    train_df = df_clean.iloc[:train_size].copy()
    test_df = df_clean.iloc[train_size:].copy()

    split_info = {
        "clean_rows": int(len(df_clean)),
        "dropped_lag_init_rows": int(len(raw_df) - len(df_clean)),
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "train_start": str(train_df["date"].min()),
        "train_end": str(train_df["date"].max()),
        "test_start": str(test_df["date"].min()),
        "test_end": str(test_df["date"].max()),
    }

    X_train, y_train = train_df[CORE_FEATURES], train_df["Appliances"].to_numpy()
    X_test, y_test = test_df[CORE_FEATURES], test_df["Appliances"].to_numpy()

    # Verify saved models and benchmark train/inference timings
    official_models = []
    preds_map: dict[str, np.ndarray] = {}

    # Baselines
    for b_name, b_pred in [
        ("Persistence Baseline (y_t = y_{t-1})", test_df["lag_1"].to_numpy()),
        ("Naive Train Mean", np.full(len(test_df), float(y_train.mean()))),
        ("Seasonal Naive (lag_144)", test_df["lag_144"].to_numpy()),
    ]:
        m = compute_metrics(y_test, b_pred)
        m.update({"model": b_name, "artifact": None, "size_bytes": 0, "train_time_s": 0.0, "infer_time_ms": 0.0})
        official_models.append(m)
        if b_name.startswith("Persistence"):
            preds_map["Persistence"] = b_pred

    # Saved ML artifacts
    saved_specs = [
        ("Linear Regression", "linear_regression.pkl", lambda: Pipeline([("scaler", StandardScaler()), ("model", LinearRegression())])),
        ("Random Forest", "random_forest.pkl", lambda: Pipeline([("scaler", StandardScaler()), ("model", RandomForestRegressor(n_estimators=100, max_depth=12, n_jobs=1, random_state=RANDOM_SEED))])),
        ("XGBoost", "xgboost.pkl", lambda: Pipeline([("scaler", StandardScaler()), ("model", make_xgb_estimator())])),
    ]
    feature_artifacts = {}
    for label, fname, builder in saved_specs:
        fpath = MODELS_DIR / fname
        pipe = joblib.load(fpath)
        est = pipe.steps[-1][1]
        if hasattr(est, "get_params") and "n_jobs" in est.get_params():
            est.set_params(n_jobs=1)

        t0 = time.perf_counter()
        yp = pipe.predict(X_test)
        infer_ms = (time.perf_counter() - t0) * 1000.0
        preds_map[label] = yp

        t1 = time.perf_counter()
        retrained = builder().fit(X_train, y_train)
        train_s = time.perf_counter() - t1
        retrain_metrics = compute_metrics(y_test, retrained.predict(X_test))

        m = compute_metrics(y_test, yp)
        m.update({
            "model": label,
            "artifact": fname,
            "size_bytes": int(fpath.stat().st_size),
            "train_time_s": round(train_s, 4),
            "infer_time_ms": round(infer_ms, 2),
            "scaler_n_samples_seen": int(pipe.steps[0][1].n_samples_seen_),
            "scaler_max_mean_diff_vs_train": float(np.max(np.abs(pipe.steps[0][1].mean_ - X_train.mean().to_numpy()))),
            "retrained_in_env_metrics": retrain_metrics,
        })
        official_models.append(m)

        if hasattr(est, "coef_"):
            feature_artifacts[label] = {
                "intercept": float(est.intercept_),
                "standardized_coefficients": {
                    col: float(val) for col, val in zip(CORE_FEATURES, est.coef_)
                },
            }
        elif hasattr(est, "feature_importances_"):
            feature_artifacts[label] = {
                "feature_importances": {
                    col: float(val) for col, val in zip(CORE_FEATURES, est.feature_importances_)
                },
            }

    # Diagnostic Regularized RF on Train CV & Test (Point #10 investigation)
    rf_reg_pipe = Pipeline([
        ("scaler", StandardScaler()),
        ("model", RandomForestRegressor(n_estimators=100, max_depth=6, min_samples_leaf=10, n_jobs=1, random_state=RANDOM_SEED)),
    ])
    t0 = time.perf_counter()
    rf_reg_pipe.fit(X_train, y_train)
    rf_reg_train_s = time.perf_counter() - t0
    rf_reg_metrics = compute_metrics(y_test, rf_reg_pipe.predict(X_test))
    rf_reg_metrics["train_time_s"] = round(rf_reg_train_s, 4)

    # 5-fold TimeSeriesSplit CV on Train ONLY (n=15,672)
    tscv = TimeSeriesSplit(n_splits=5)
    cv_results = {}
    cv_specs = [
        ("Persistence (lag_1)", None),
        ("Linear Regression", lambda: Pipeline([("scaler", StandardScaler()), ("model", LinearRegression())])),
        ("Random Forest (depth=12, leaf=1)", lambda: Pipeline([("scaler", StandardScaler()), ("model", RandomForestRegressor(n_estimators=100, max_depth=12, min_samples_leaf=1, n_jobs=1, random_state=RANDOM_SEED))])),
        ("Random Forest Regularized (depth=6, leaf=10)", lambda: Pipeline([("scaler", StandardScaler()), ("model", RandomForestRegressor(n_estimators=100, max_depth=6, min_samples_leaf=10, n_jobs=1, random_state=RANDOM_SEED))])),
        ("XGBoost (depth=5, lr=0.05)", lambda: Pipeline([("scaler", StandardScaler()), ("model", make_xgb_estimator())])),
    ]
    for name, builder in cv_specs:
        fold_maes, fold_rmses, fold_r2s = [], [], []
        for tr_idx, val_idx in tscv.split(X_train):
            X_tr_f, y_tr_f = X_train.iloc[tr_idx], y_train[tr_idx]
            X_val_f, y_val_f = X_train.iloc[val_idx], y_train[val_idx]
            if builder is None:
                pred_f = X_val_f["lag_1"].to_numpy()
            else:
                pred_f = builder().fit(X_tr_f, y_tr_f).predict(X_val_f)
            fold_maes.append(float(mean_absolute_error(y_val_f, pred_f)))
            fold_rmses.append(float(np.sqrt(mean_squared_error(y_val_f, pred_f))))
            fold_r2s.append(float(r2_score(y_val_f, pred_f)))
        cv_results[name] = {
            "mae_mean": float(np.mean(fold_maes)),
            "mae_std": float(np.std(fold_maes)),
            "rmse_mean": float(np.mean(fold_rmses)),
            "rmse_std": float(np.std(fold_rmses)),
            "r2_mean": float(np.mean(fold_r2s)),
            "r2_std": float(np.std(fold_r2s)),
            "fold_maes": fold_maes,
        }

    # Ablation Study on Train (15,672) -> Test (3,919)
    ablation_groups = [
        ("Persistence Baseline (y_t = lag_1)", None, None),
        ("XGBoost — Lag 1 only (1 feature)", ["lag_1"], "xgb"),
        ("XGBoost — Lag features (5 features)", ["lag_1", "lag_2", "lag_3", "lag_6", "lag_144"], "xgb"),
        ("XGBoost — Lag + Rolling/Diff (8 features)", ["lag_1", "lag_2", "lag_3", "lag_6", "lag_144", "diff_1", "rolling_mean_3", "rolling_mean_6"], "xgb"),
        ("XGBoost — Lag + Rolling/Diff + Time (12 features)", ["lag_1", "lag_2", "lag_3", "lag_6", "lag_144", "diff_1", "rolling_mean_3", "rolling_mean_6", "hour_sin", "hour_cos", "dayofweek", "is_weekend"], "xgb"),
        ("XGBoost — Full 15 CORE_FEATURES (retrained)", CORE_FEATURES, "xgb"),
        ("XGBoost — Strict Causal Exogenous t-1 (15 features)", ["lights_lag1", "hour_sin", "hour_cos", "dayofweek", "is_weekend", "lag_1", "lag_2", "lag_3", "lag_6", "lag_144", "diff_1", "rolling_mean_3", "rolling_mean_6", "temp_diff_lag1", "humidity_diff_lag1"], "xgb"),
    ]
    ablation_results = []
    for label, cols, kind in ablation_groups:
        if kind is None:
            m = compute_metrics(y_test, test_df["lag_1"].to_numpy())
        else:
            pipe = Pipeline([("scaler", StandardScaler()), ("model", make_xgb_estimator())])
            pipe.fit(train_df[cols], y_train)
            m = compute_metrics(y_test, pipe.predict(test_df[cols]))
        m["feature_set"] = label
        m["num_features"] = len(cols) if cols else 1
        ablation_results.append(m)

    # Also add Causal check for LR and RF
    causal_cols = ["lights_lag1", "hour_sin", "hour_cos", "dayofweek", "is_weekend", "lag_1", "lag_2", "lag_3", "lag_6", "lag_144", "diff_1", "rolling_mean_3", "rolling_mean_6", "temp_diff_lag1", "humidity_diff_lag1"]
    causal_check = {}
    for name, est_fn in [
        ("Linear Regression", lambda: LinearRegression()),
        ("Random Forest", lambda: RandomForestRegressor(n_estimators=100, max_depth=12, n_jobs=1, random_state=RANDOM_SEED)),
        ("XGBoost", make_xgb_estimator),
    ]:
        p_cont = Pipeline([("scaler", StandardScaler()), ("model", est_fn())]).fit(X_train, y_train).predict(X_test)
        p_caus = Pipeline([("scaler", StandardScaler()), ("model", est_fn())]).fit(train_df[causal_cols], y_train).predict(test_df[causal_cols])
        causal_check[name] = {
            "contemporaneous": compute_metrics(y_test, p_cont),
            "causal_lag1": compute_metrics(y_test, p_caus),
        }

    # StandardScaler impact experiment (With vs Without StandardScaler)
    scaler_impact = {}
    for name, est_fn in [
        ("Linear Regression", lambda: LinearRegression()),
        ("Random Forest", lambda: RandomForestRegressor(n_estimators=100, max_depth=12, n_jobs=1, random_state=RANDOM_SEED)),
        ("XGBoost", make_xgb_estimator),
    ]:
        p_scaled = Pipeline([("scaler", StandardScaler()), ("model", est_fn())]).fit(X_train, y_train).predict(X_test)
        p_raw = est_fn().fit(X_train, y_train).predict(X_test)
        scaler_impact[name] = {
            "with_scaler": compute_metrics(y_test, p_scaled),
            "without_scaler": compute_metrics(y_test, p_raw),
            "max_abs_pred_diff": float(np.max(np.abs(p_scaled - p_raw))),
        }

    # Deep Error Analysis on saved xgboost.pkl
    yp_xgb = preds_map["XGBoost"]
    residuals = y_test - yp_xgb
    test_err = test_df.copy()
    test_err["predicted"] = yp_xgb
    test_err["residual"] = residuals
    test_err["abs_error"] = np.abs(residuals)

    residual_stats = {
        "mean_bias": float(np.mean(residuals)),
        "median": float(np.median(residuals)),
        "std": float(np.std(residuals)),
        "min": float(np.min(residuals)),
        "max": float(np.max(residuals)),
        "skew": float(pd.Series(residuals).skew()),
        "p5": float(np.percentile(residuals, 5)),
        "p25": float(np.percentile(residuals, 25)),
        "p75": float(np.percentile(residuals, 75)),
        "p95": float(np.percentile(residuals, 95)),
        "pct_under_predicted": float(np.mean(residuals > 0) * 100),
        "pct_over_predicted": float(np.mean(residuals < 0) * 100),
        "pct_abs_err_gt_100": float(np.mean(np.abs(residuals) > 100) * 100),
    }

    top5_df = test_err.sort_values("abs_error", ascending=False).head(5)
    top5_records = []
    for rank, (_, row) in enumerate(top5_df.iterrows(), start=1):
        top5_records.append({
            "rank": rank,
            "timestamp": str(row["date"]),
            "actual_wh": float(row["Appliances"]),
            "predicted_wh": float(row["predicted"]),
            "residual_wh": float(row["residual"]),
            "abs_error_wh": float(row["abs_error"]),
            "lag_1": float(row["lag_1"]),
            "lag_2": float(row["lag_2"]),
            "lag_3": float(row["lag_3"]),
            "lag_6": float(row["lag_6"]),
            "lag_144": float(row["lag_144"]),
            "diff_1": float(row["diff_1"]),
            "rolling_mean_3": float(row["rolling_mean_3"]),
            "rolling_mean_6": float(row["rolling_mean_6"]),
            "lights": float(row["lights"]),
            "T1": float(row["T1"]),
            "T_out": float(row["T_out"]),
            "temp_diff": float(row["temp_diff"]),
            "RH_1": float(row["RH_1"]),
            "RH_out": float(row["RH_out"]),
            "humidity_diff": float(row["humidity_diff"]),
            "hour": int(row["hour"]),
            "dayofweek": int(row["dayofweek"]),
            "is_weekend": int(row["is_weekend"]),
            "delta_T1_prev1": float(row["delta_T1_prev1"]) if pd.notna(row["delta_T1_prev1"]) else None,
            "delta_T1_next20m": float(row["delta_T1_next2"]) if pd.notna(row["delta_T1_next2"]) else None,
            "delta_RH1_prev1": float(row["delta_RH1_prev1"]) if pd.notna(row["delta_RH1_prev1"]) else None,
            "delta_RH1_next20m": float(row["delta_RH1_next2"]) if pd.notna(row["delta_RH1_next2"]) else None,
        })

    # Hourly error analysis on Test
    hourly_err = []
    for h, grp in test_err.groupby("hour"):
        hourly_err.append({
            "hour": int(h),
            "n": int(len(grp)),
            "mean_actual": float(grp["Appliances"].mean()),
            "mean_pred": float(grp["predicted"].mean()),
            "mae": float(grp["abs_error"].mean()),
            "rmse": float(np.sqrt(np.mean(grp["residual"] ** 2))),
            "mean_bias": float(grp["residual"].mean()),
        })

    # Load-level / quantile error analysis (Point #9)
    p50, p75, p90 = [float(v) for v in np.percentile(y_test, [50, 75, 90])]
    load_bins = [
        (f"Thấp (≤ P50: ≤ {p50:.0f} Wh)", test_df["Appliances"] <= p50),
        (f"Trung bình (P50–P75: {p50:.0f}–{p75:.0f} Wh)", (test_df["Appliances"] > p50) & (test_df["Appliances"] <= p75)),
        (f"Cao (P75–P90: {p75:.0f}–{p90:.0f} Wh)", (test_df["Appliances"] > p75) & (test_df["Appliances"] <= p90)),
        (f"Rất cao / Đỉnh (> P90: > {p90:.0f} Wh)", test_df["Appliances"] > p90),
    ]
    load_level_analysis = {
        "cutoffs_wh": {"p50": p50, "p75": p75, "p90": p90},
        "bins": [],
    }
    for bin_label, mask in load_bins:
        m_arr = mask.to_numpy()
        yt_b = y_test[m_arr]
        entry = {
            "bin": bin_label,
            "n": int(m_arr.sum()),
            "pct": float(m_arr.mean() * 100),
            "mean_actual": float(yt_b.mean()),
            "models": {},
        }
        for m_label in ("Persistence", "Linear Regression", "Random Forest", "XGBoost"):
            yp_b = preds_map[m_label][m_arr]
            res_b = yt_b - yp_b
            entry["models"][m_label] = {
                "mae": float(mean_absolute_error(yt_b, yp_b)),
                "rmse": float(np.sqrt(mean_squared_error(yt_b, yp_b))),
                "bias": float(np.mean(res_b)),
                "pct_under_predicted": float(np.mean(res_b > 0) * 100),
            }
        load_level_analysis["bins"].append(entry)

    # Evening scenario check matching views/user/prediction.py
    evening_input = {
        "lights": 30.0,
        "hour_sin": float(np.sin(2 * np.pi * 18 / 24)),
        "hour_cos": float(np.cos(2 * np.pi * 18 / 24)),
        "dayofweek": 4,
        "is_weekend": 0,
        "lag_1": 210.0,
        "lag_2": 180.0,
        "lag_3": 195.0,
        "lag_6": 150.0,
        "lag_144": 190.0,
        "diff_1": 30.0,
        "rolling_mean_3": float(np.mean([210.0, 180.0, 195.0])),
        "rolling_mean_6": float(np.mean([210.0, 180.0, 195.0, 150.0, 150.0, 150.0])),
        "temp_diff": 8.0,
        "humidity_diff": -10.0,
    }
    evening_xgb = joblib.load(MODELS_DIR / "full_pipeline.pkl")
    evening_pred = float(evening_xgb.predict(pd.DataFrame([evening_input])[CORE_FEATURES])[0])

    appliances_audit = {
        "eda": eda_summary,
        "split": split_info,
        "official_test_metrics": official_models,
        "feature_artifacts": feature_artifacts,
        "rf_regularized_diagnostic": rf_reg_metrics,
        "timeseries_cv_train_only": cv_results,
        "ablation_study": ablation_results,
        "causal_exogenous_check": causal_check,
        "scaler_impact": scaler_impact,
        "error_analysis": {
            "residual_stats": residual_stats,
            "top5": top5_records,
            "hourly": hourly_err,
            "load_level": load_level_analysis,
        },
        "evening_scenario_wh": round(evening_pred, 4),
    }
    return appliances_audit, raw_df, df_clean, test_err, preds_map


def run_household_and_utilities_audit() -> dict:
    """Verify Household Power Consumption metrics and EVN/What-If calculations."""
    stat = HOUSEHOLD_DATA_PATH.stat()
    h_stats = _summarize.__wrapped__(str(HOUSEHOLD_DATA_PATH), stat.st_mtime_ns, stat.st_size)
    periods = _load_anomaly_periods.__wrapped__(str(HOUSEHOLD_DATA_PATH), stat.st_mtime_ns, stat.st_size)
    recs = classify_periods(periods)
    counts = recs["level"].value_counts().to_dict()
    total_pairs = int(len(recs))

    h_frame = household_features(periods)
    h_split = int(len(h_frame) * 0.8)
    h_tr, h_te = h_frame.iloc[:h_split], h_frame.iloc[h_split:]
    h_sc = StandardScaler().fit(h_tr[HOUSEHOLD_FEATURES])
    h_model = Ridge(alpha=1.0).fit(h_sc.transform(h_tr[HOUSEHOLD_FEATURES]), h_tr["target"])
    h_pred = np.maximum(0.0, h_model.predict(h_sc.transform(h_te[HOUSEHOLD_FEATURES])))
    h_pers = h_te["lag_1"].to_numpy()

    bill_280 = calculate_evn_bill(280.0, vat_rate=0.08)
    sim_320 = simulate_what_if(320.0, light_reduction_pct=30.0, ac_temp_increase_deg=2.0, peak_shift_pct=25.0, vat_rate=0.08)

    return {
        "raw_rows": int(h_stats["rows"]),
        "missing_rows": int(h_stats["missing_rows"]),
        "missing_cells": int(h_stats["missing_cells"]),
        "duplicates": int(h_stats["duplicates"]),
        "date_start": h_stats["start"],
        "date_end": h_stats["end"],
        "total_kwh": float(h_stats["total_kwh"]),
        "minute_baselines": h_stats["metrics"].to_dict(orient="records"),
        "periods_10min_total": int(len(periods)),
        "periods_10min_complete": int((periods["minutes"] == 10).sum()),
        "anomaly_rule_classification": {
            "valid_pairs": total_pairs,
            "counts": {k: int(v) for k, v in counts.items()},
            "percentages": {k: round(float(v) / total_pairs * 100, 2) for k, v in counts.items()},
        },
        "ridge_10min": {
            "feature_complete_rows": int(len(h_frame)),
            "train_rows": int(len(h_tr)),
            "test_rows": int(len(h_te)),
            "train_start": str(h_tr.index.min()),
            "train_end": str(h_tr.index.max()),
            "test_start": str(h_te.index.min()),
            "test_end": str(h_te.index.max()),
            "ridge_metrics": compute_metrics(h_te["target"].to_numpy(), h_pred),
            "persistence_10min_metrics": compute_metrics(h_te["target"].to_numpy(), h_pers),
        },
        "evn_bill_280_kwh": {
            "total_pre_tax": bill_280["total_pre_tax"],
            "vat_amount": bill_280["vat_amount"],
            "total_payment": bill_280["total_payment"],
            "current_tier": bill_280["current_tier"],
        },
        "what_if_320_kwh": sim_320,
    }


def configure_plot_style() -> None:
    sns.set_theme(style="whitegrid")
    plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans", "Arial"]
    plt.rcParams["axes.edgecolor"] = "#cbd5e1"
    plt.rcParams["axes.linewidth"] = 0.9


def generate_figures(audit: dict, raw_df: pd.DataFrame, test_err: pd.DataFrame) -> list[str]:
    """Generate 4 clean high-DPI figures for the academic report."""
    configure_plot_style()
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    generated = []

    # --- FIGURE 1: 5 EDA Charts ---
    fig = plt.figure(figsize=(14, 9.5), dpi=220)
    gs = fig.add_gridspec(2, 3, hspace=0.38, wspace=0.28)
    raw = raw_df.copy()
    raw["hour"] = raw["date"].dt.hour
    raw["is_weekend"] = raw["date"].dt.dayofweek >= 5
    raw["month"] = raw["date"].dt.month

    # 1a. Distribution
    ax1 = fig.add_subplot(gs[0, 0])
    ax1.hist(raw["Appliances"], bins=40, color="#0d9488", edgecolor="white", alpha=0.88)
    ax1.axvline(raw["Appliances"].median(), color="#f59e0b", linestyle="--", linewidth=1.8, label=f"Median = {raw['Appliances'].median():.0f} Wh")
    ax1.axvline(raw["Appliances"].mean(), color="#dc2626", linestyle="-", linewidth=1.8, label=f"Mean = {raw['Appliances'].mean():.1f} Wh")
    ax1.set_title("1. Phân phối tiêu thụ Appliances", fontweight="bold", fontsize=11)
    ax1.set_xlabel("Điện năng (Wh / 10 phút)")
    ax1.set_ylabel("Số mẫu")
    ax1.legend(fontsize=8.5)

    # 1b. Hourly profile
    ax2 = fig.add_subplot(gs[0, 1])
    hr = raw.groupby("hour")["Appliances"].mean()
    ax2.plot(hr.index, hr.values, marker="o", color="#059669", linewidth=2.2, markersize=4.5)
    ax2.fill_between(hr.index, hr.values, color="#10b981", alpha=0.14)
    ax2.set_title("2. Chu kỳ phụ tải trung bình 24 giờ", fontweight="bold", fontsize=11)
    ax2.set_xlabel("Giờ trong ngày (0–23h)")
    ax2.set_ylabel("Trung bình (Wh)")
    ax2.set_xticks(range(0, 24, 3))

    # 1c. Weekday vs Weekend by hour
    ax3 = fig.add_subplot(gs[0, 2])
    wk = raw.groupby(["is_weekend", "hour"])["Appliances"].mean().unstack(0)
    ax3.plot(wk.index, wk[False], label="Ngày thường (96.59 Wh)", color="#2563eb", linewidth=2)
    ax3.plot(wk.index, wk[True], label="Cuối tuần (100.58 Wh)", color="#ea580c", linewidth=2, linestyle="--")
    ax3.set_title("3. Ngày thường vs. Cuối tuần theo giờ", fontweight="bold", fontsize=11)
    ax3.set_xlabel("Giờ trong ngày (0–23h)")
    ax3.set_ylabel("Trung bình (Wh)")
    ax3.set_xticks(range(0, 24, 3))
    ax3.legend(fontsize=8.5)

    # 1d. Monthly Boxplot
    ax4 = fig.add_subplot(gs[1, 0])
    months = sorted(raw["month"].unique())
    month_data = [raw.loc[raw["month"] == m, "Appliances"].values for m in months]
    bp = ax4.boxplot(month_data, tick_labels=[f"T{m}" for m in months], patch_artist=True,
                     flierprops=dict(marker=".", markersize=3, alpha=0.35, markerfacecolor="#64748b"))
    for patch in bp["boxes"]:
        patch.set_facecolor("#a7f3d0")
        patch.set_edgecolor("#047857")
    ax4.set_title("4. Phân phối & ngoại lai theo tháng (T1–T5)", fontweight="bold", fontsize=11)
    ax4.set_xlabel("Tháng (năm 2016)")
    ax4.set_ylabel("Điện năng (Wh)")

    # 1e. ACF up to lag 150
    ax5 = fig.add_subplot(gs[1, 1:])
    lags = list(range(1, 151))
    acfs = [raw["Appliances"].autocorr(k) for k in lags]
    ax5.bar(lags, acfs, width=0.8, color="#0284c7", alpha=0.82)
    ax5.axhline(0, color="#334155", linewidth=0.8)
    ax5.annotate(f"lag_1 = {acfs[0]:.4f}", xy=(1, acfs[0]), xytext=(16, acfs[0] - 0.06),
                 arrowprops=dict(arrowstyle="->", color="#dc2626"), fontsize=9, fontweight="bold", color="#dc2626")
    ax5.annotate(f"lag_144 (24h) = {acfs[143]:.4f}", xy=(144, acfs[143]), xytext=(100, acfs[143] + 0.16),
                 arrowprops=dict(arrowstyle="->", color="#047857"), fontsize=9, fontweight="bold", color="#047857")
    ax5.set_title("5. Hàm tự tương quan ACF (Độ trễ 1 đến 150 bước × 10 phút)", fontweight="bold", fontsize=11)
    ax5.set_xlabel("Độ trễ (lag k)")
    ax5.set_ylabel("Hệ số tự tương quan (r)")

    fig.suptitle("Phân tích Khám phá Dữ liệu (EDA) — UCI Appliances Energy Prediction (n = 19.735)", fontweight="bold", fontsize=13, y=0.98)
    p1 = FIGURES_DIR / "fig1_eda_5charts.png"
    fig.savefig(p1, bbox_inches="tight")
    plt.close(fig)
    generated.append(str(p1))

    # --- FIGURE 2: Official Model Comparison, Ablation & Feature Importance ---
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.4), dpi=220)
    plt.subplots_adjust(wspace=0.62)

    # 2a. Official MAE & RMSE
    target_names = ["Persistence Baseline (y_t = y_{t-1})", "Linear Regression", "Random Forest", "XGBoost"]
    short_names = ["Persistence\n(lag_1)", "Linear\nRegression", "Random\nForest", "XGBoost\n(Best)"]
    rows_m = [next(r for r in audit["official_test_metrics"] if r["model"] == name) for name in target_names]
    maes = [r["mae"] for r in rows_m]
    rmses = [r["rmse"] for r in rows_m]
    r2s = [r["r2"] for r in rows_m]

    x = np.arange(len(short_names))
    w = 0.36
    b1 = axes[0].bar(x - w / 2, maes, width=w, label="MAE (Wh)", color="#0d9488")
    b2 = axes[0].bar(x + w / 2, rmses, width=w, label="RMSE (Wh)", color="#64748b")
    for bar in b1:
        axes[0].text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.0, f"{bar.get_height():.2f}", ha="center", va="bottom", fontsize=8, fontweight="bold")
    for bar in b2:
        axes[0].text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.0, f"{bar.get_height():.2f}", ha="center", va="bottom", fontsize=8)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(short_names, fontsize=8.5)
    axes[0].set_ylim(0, max(rmses) * 1.18)
    axes[0].set_ylabel("Sai số (Wh)")
    axes[0].set_title("1. So sánh MAE & RMSE (Test n = 3.919)", fontweight="bold", fontsize=10.5)
    axes[0].legend(fontsize=8.5, loc="upper left")
    for idx, r2_val in enumerate(r2s):
        axes[0].text(idx, 2.5, f"R²={r2_val:.3f}", ha="center", va="bottom", fontsize=7.5, color="white", fontweight="bold",
                     bbox=dict(boxstyle="round,pad=0.2", facecolor="#0f172a", alpha=0.75))

    # 2b. Ablation study progression
    ab = audit["ablation_study"]
    ab_labels = ["Persistence\n(lag_1)", "XGB\nLag 1", "XGB\n5 Lags", "XGB\n+Roll/Diff", "XGB\n+Time", "XGB\nFull 15", "XGB\nCausal t-1"]
    ab_mae = [r["mae"] for r in ab]
    ab_r2 = [r["r2"] for r in ab]
    ax_ab = axes[1]
    ax_ab2 = ax_ab.twinx()
    l1 = ax_ab.plot(range(len(ab_labels)), ab_mae, marker="o", color="#dc2626", linewidth=2, label="MAE (Wh)")
    l2 = ax_ab2.plot(range(len(ab_labels)), ab_r2, marker="s", color="#2563eb", linewidth=2, linestyle="--", label="R² Score")
    ax_ab.set_xticks(range(len(ab_labels)))
    ax_ab.set_xticklabels(ab_labels, fontsize=7.5)
    ax_ab.set_ylabel("MAE (Wh)", color="#dc2626")
    ax_ab2.set_ylabel("R² Score", color="#2563eb")
    ax_ab.set_ylim(24.0, 27.5)
    ax_ab2.set_ylim(0.42, 0.60)
    ax_ab.set_title("2. Ablation Study (Đóng góp nhóm đặc trưng)", fontweight="bold", fontsize=10.5)
    lines = l1 + l2
    labels = [ln.get_label() for ln in lines]
    ax_ab.legend(lines, labels, loc="center right", fontsize=8)
    ax_ab2.grid(False)

    # 2c. Feature Importance RF vs XGBoost (Top 8 by XGBoost)
    xgb_imp = audit["feature_artifacts"]["XGBoost"]["feature_importances"]
    rf_imp = audit["feature_artifacts"]["Random Forest"]["feature_importances"]
    top_feats = [k for k, _ in sorted(xgb_imp.items(), key=lambda kv: kv[1], reverse=True)[:8]][::-1]
    y_pos = np.arange(len(top_feats))
    axes[2].barh(y_pos - 0.18, [rf_imp[f] for f in top_feats], height=0.35, color="#94a3b8", label="Random Forest")
    axes[2].barh(y_pos + 0.18, [xgb_imp[f] for f in top_feats], height=0.35, color="#059669", label="XGBoost")
    axes[2].set_yticks(y_pos)
    axes[2].set_yticklabels(top_feats, fontsize=8.5)
    axes[2].set_xlabel("Độ quan trọng (Feature Importance)")
    axes[2].set_title("3. Top 8 đặc trưng: XGBoost vs. Random Forest", fontweight="bold", fontsize=10.5)
    axes[2].legend(fontsize=8.5, loc="lower right")

    fig.suptitle("Đối sánh Mô hình, Ablation Study và Phân bổ Độ quan trọng Đặc trưng (Tập Test Appliances)", fontweight="bold", fontsize=12.5, y=1.02)
    p2 = FIGURES_DIR / "fig2_model_comparison_ablation.png"
    fig.savefig(p2, bbox_inches="tight")
    plt.close(fig)
    generated.append(str(p2))

    # --- FIGURE 3: Error Analysis & Load-Level Performance ---
    fig, axes = plt.subplots(2, 2, figsize=(14, 9.5), dpi=220)
    plt.subplots_adjust(hspace=0.35, wspace=0.25)

    # 3a. Actual vs Predicted scatter + Top 5
    ax = axes[0, 0]
    ax.scatter(test_err["Appliances"], test_err["predicted"], s=10, alpha=0.35, color="#0284c7", label="Mẫu Test (n=3.919)")
    max_v = max(test_err["Appliances"].max(), test_err["predicted"].max())
    ax.plot([0, max_v], [0, max_v], "r--", linewidth=1.5, label="Đường lý tưởng (y = ŷ)")
    top5 = test_err.sort_values("abs_error", ascending=False).head(5)
    ax.scatter(top5["Appliances"], top5["predicted"], s=55, color="#dc2626", zorder=5, label="Top 5 sai số lớn nhất")
    label_offsets = {1: (7, -3), 2: (-18, -14), 3: (7, 5), 4: (7, -3), 5: (-24, 9)}
    for idx, (_, row) in enumerate(top5.iterrows(), start=1):
        ox, oy = label_offsets.get(idx, (6, -4))
        ax.annotate(f"#{idx}", (row["Appliances"], row["predicted"]), xytext=(ox, oy),
                    textcoords="offset points", fontsize=8.5, fontweight="bold", color="#b91c1c",
                    arrowprops=dict(arrowstyle="-", color="#b91c1c", lw=0.7) if abs(ox) > 10 else None)
    ax.set_title("1. Actual vs. Predicted (XGBoost trên tập Test)", fontweight="bold", fontsize=11)
    ax.set_xlabel("Thực tế y_true (Wh)")
    ax.set_ylabel("Dự báo ŷ (Wh)")
    ax.legend(fontsize=8.5)

    # 3b. Residual Distribution
    ax = axes[0, 1]
    res_vals = test_err["residual"].to_numpy()
    ax.hist(res_vals, bins=55, color="#10b981", edgecolor="white", alpha=0.85)
    ax.axvline(0, color="#0f172a", linestyle="--", linewidth=1.4, label="Residual = 0")
    ax.axvline(np.mean(res_vals), color="#dc2626", linestyle="-", linewidth=1.6, label=f"Bias (Mean) = {np.mean(res_vals):+.2f} Wh")
    ax.set_title("2. Phân phối phần dư (Residual = y_true − ŷ)", fontweight="bold", fontsize=11)
    ax.set_xlabel("Phần dư (Wh)")
    ax.set_ylabel("Tần suất")
    ax.legend(fontsize=8.5)

    # 3c. Hourly MAE & Mean Bias
    ax = axes[1, 0]
    hr_df = pd.DataFrame(audit["error_analysis"]["hourly"])
    ax.bar(hr_df["hour"], hr_df["mae"], color="#38bdf8", alpha=0.85, label="MAE theo giờ (Wh)")
    ax.plot(hr_df["hour"], hr_df["mean_bias"], color="#dc2626", marker="o", linewidth=1.8, markersize=4, label="Mean Bias = y − ŷ (Wh)")
    ax.axhline(0, color="#334155", linewidth=0.8)
    ax.set_xticks(range(0, 24, 2))
    ax.set_title("3. Sai số MAE & Bias theo giờ trong ngày (Test)", fontweight="bold", fontsize=11)
    ax.set_xlabel("Giờ trong ngày")
    ax.set_ylabel("Wh")
    ax.legend(fontsize=8.5)

    # 3d. Load-Level MAE & Mean Bias across 4 regimes
    ax = axes[1, 1]
    bins_data = audit["error_analysis"]["load_level"]["bins"]
    cutoffs = audit["error_analysis"]["load_level"]["cutoffs_wh"]
    bin_short = [
        f"Thấp\n(≤{cutoffs['p50']:.0f} Wh)",
        f"Trung bình\n({cutoffs['p50']:.0f}–{cutoffs['p75']:.0f} Wh)",
        f"Cao\n({cutoffs['p75']:.0f}–{cutoffs['p90']:.0f} Wh)",
        f"Rất cao\n(>{cutoffs['p90']:.0f} Wh)",
    ]
    x_b = np.arange(len(bin_short))
    w = 0.2
    colors_m = {"Persistence": "#64748b", "Linear Regression": "#3b82f6", "Random Forest": "#f59e0b", "XGBoost": "#059669"}
    for i, m_label in enumerate(("Persistence", "Linear Regression", "Random Forest", "XGBoost")):
        vals = [b["models"][m_label]["mae"] for b in bins_data]
        ax.bar(x_b + (i - 1.5) * w, vals, width=w, color=colors_m[m_label], label=m_label)
    xgb_biases = [b["models"]["XGBoost"]["bias"] for b in bins_data]
    for idx, b_val in enumerate(xgb_biases):
        top_y = max(bins_data[idx]["models"][m]["mae"] for m in colors_m)
        ax.text(idx, top_y + 4, f"XGB Bias:\n{b_val:+.1f} Wh", ha="center", va="bottom", fontsize=7.5, color="#0f172a", fontweight="bold")
    ax.set_xticks(x_b)
    ax.set_xticklabels(bin_short, fontsize=8.5)
    ax.set_ylim(0, max(b["models"][m]["mae"] for b in bins_data for m in colors_m) * 1.25)
    ax.set_title("4. MAE & Bias theo 4 vùng mức tải (Phân vị y_true)", fontweight="bold", fontsize=11)
    ax.set_ylabel("MAE (Wh)")
    ax.legend(fontsize=8, loc="upper left")

    fig.suptitle("Phân tích Sai số Chuyên sâu & Phân tầng theo Mức Tải (Tập Test n = 3.919)", fontweight="bold", fontsize=13, y=0.98)
    p3 = FIGURES_DIR / "fig3_error_analysis_load_levels.png"
    fig.savefig(p3, bbox_inches="tight")
    plt.close(fig)
    generated.append(str(p3))

    # --- FIGURE 4: Layered System Architecture ---
    fig, ax = plt.subplots(figsize=(12.5, 6.2), dpi=220)
    ax.set_xlim(0, 12.5)
    ax.set_ylim(0, 6.2)
    ax.axis("off")

    layers = [
        (0.4, 4.7, 11.7, 1.15, "#ecfdf5", "#059669", "TẦNG GIAO DIỆN & PHÂN QUYỀN RBAC (Streamlit views/)",
         "User Workspace (9 trang): Dashboard, Tải dữ liệu, Dự đoán (Appliances & Household), Phát hiện bất thường, Hóa đơn EVN, What-If, Khuyến nghị, Lịch sử, Hồ sơ\nAdmin Workspace (11 trang): Tổng quan, Người dùng, Dữ liệu, Phiên bản mô hình, Đánh giá cơ sở, Lịch sử & Đối soát, Cảnh báo, Báo cáo, Sức khỏe, Audit Logs, Cấu hình"),
        (0.4, 3.2, 11.7, 1.15, "#eff6ff", "#2563eb", "TẦNG NGHIỆP VỤ & SUY LUẬN AI / LUẬT (src/)",
         "Forecasting Engine: Pipeline (StandardScaler + OLS / RF / XGBoost - 15 CORE_FEATURES) & Household Ridge (10 đặc trưng)\nRule-Based Engines: Phát hiện bất thường 4 cấp (CRITICAL/WARNING/ALERT/NORMAL) • Tính tiền điện EVN 6 bậc + VAT 8% • What-If Simulator • Tư vấn tiết kiệm"),
        (0.4, 1.7, 11.7, 1.15, "#fffbeb", "#d97706", "TẦNG BẢO MẬT, TOÀN VẸN & GIÁM SÁT (src/database.py, model_loader.py, admin_ui.py)",
         "Xác thực & RBAC: require_admin(), khóa Brute-force (3 lần sai), mật khẩu mạnh + SHA-256 (static salt, môi trường demo), Audit Trail\nToàn vẹn & Xuất nhập dữ liệu: SHA-256 checksums.json, Validate shape/feature, Giới hạn kích thước tệp (15/30 MB), CSV Formula Sanitization, monitor_health.py"),
        (0.4, 0.2, 11.7, 1.15, "#f8fafc", "#475569", "TẦNG DỮ LIỆU & MÔ HÌNH LƯU TRỮ (database/ & models/)",
         "Dữ liệu: energydata_complete.csv (19.735 × 29) • household_power_consumption.txt (2.075.259 dòng) • SQLite WAL (energy_guardian.db)\nArtifacts: linear_regression.pkl (2 KB) • random_forest.pkl (15.02 MB) • xgboost.pkl / full_pipeline.pkl / best_model.pkl (279 KB) • checksums.json • versions/*.json"),
    ]
    for x0, y0, w0, h0, bg, edge, title, body in layers:
        rect = patches.FancyBboxPatch((x0, y0), w0, h0, boxstyle="round,pad=0.06,rounding_size=0.14",
                                      facecolor=bg, edgecolor=edge, linewidth=1.8)
        ax.add_patch(rect)
        ax.text(x0 + 0.25, y0 + h0 - 0.28, title, fontsize=10.5, fontweight="bold", color=edge, va="top")
        ax.text(x0 + 0.25, y0 + 0.16, body, fontsize=8.4, color="#1e293b", va="bottom", linespacing=1.4)

    for y_top in (4.68, 3.18, 1.68):
        ax.annotate("", xy=(6.25, y_top - 0.31), xytext=(6.25, y_top + 0.01),
                    arrowprops=dict(arrowstyle="<->", color="#475569", lw=1.6))

    ax.text(6.25, 6.05, "Kiến trúc Phân tầng Hệ thống AI Energy Guardian", ha="center", va="center",
            fontsize=13, fontweight="bold", color="#0f172a")
    p4 = FIGURES_DIR / "fig4_system_architecture.png"
    fig.savefig(p4, bbox_inches="tight")
    plt.close(fig)
    generated.append(str(p4))

    return generated


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    appliances_audit, raw_df, _, test_err, _ = run_appliances_audit()
    household_audit = run_household_and_utilities_audit()
    figures = generate_figures(appliances_audit, raw_df, test_err)

    payload = {
        "environment": {
            "python": sys.version.split()[0],
            "streamlit": __import__("streamlit").__version__,
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "scikit_learn": __import__("sklearn").__version__,
            "xgboost": xgb.__version__,
            "joblib": joblib.__version__,
            "plotly": __import__("plotly").__version__,
            "matplotlib": matplotlib.__version__,
            "seaborn": sns.__version__,
            "scipy": __import__("scipy").__version__,
            "python_docx": __import__("docx").__version__,
            "gTTS": __import__("gtts").__version__,
            "openpyxl": __import__("openpyxl").__version__,
        },
        "appliances": appliances_audit,
        "household_and_utilities": household_audit,
        "figures": figures,
    }
    METRICS_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved verified metrics to: {METRICS_JSON}")
    for fig_path in figures:
        print(f"Generated figure: {fig_path}")

    print("\n=== OFFICIAL APPLIANCES TEST METRICS (n=3919) ===")
    for r in appliances_audit["official_test_metrics"]:
        print(f"  {r['model']:38s} | MAE={r['mae']:.4f} | RMSE={r['rmse']:.4f} | R2={r['r2']:.4f} | Bias={r['bias']:+.4f} | Size={r['size_bytes']} B")

    print("\n=== ABLATION STUDY (XGBoost, Test n=3919) ===")
    for r in appliances_audit["ablation_study"]:
        print(f"  {r['feature_set']:52s} | MAE={r['mae']:.4f} | RMSE={r['rmse']:.4f} | R2={r['r2']:.4f}")

    print("\n=== SCALER IMPACT ===")
    for name, d in appliances_audit["scaler_impact"].items():
        print(f"  {name:18s} | scaled MAE={d['with_scaler']['mae']:.4f} R2={d['with_scaler']['r2']:.4f} | raw MAE={d['without_scaler']['mae']:.4f} R2={d['without_scaler']['r2']:.4f} | max_diff={d['max_abs_pred_diff']:.2e}")

    print("\n=== LOAD-LEVEL ERROR ANALYSIS (XGBoost) ===")
    for b in appliances_audit["error_analysis"]["load_level"]["bins"]:
        xm = b["models"]["XGBoost"]
        print(f"  {b['bin']:42s} (n={b['n']:4d}, {b['pct']:5.1f}%) | MAE={xm['mae']:.2f} | RMSE={xm['rmse']:.2f} | Bias={xm['bias']:+.2f} | Under%={xm['pct_under_predicted']:.1f}%")


if __name__ == "__main__":
    main()
