"""
Reproducible local training & evaluation script for UCI Appliances Energy Prediction.

Default mode evaluates existing models (or trains in memory without overwriting saved .pkl files).
Pass --retrain to fit all 3 pipelines + scaler + features and update models/checksums.json.

Run from AI_Energy_Guardian/WEB:
    python -m src.train_local --eval-only
    python -m src.train_local --retrain
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

WEB_DIR = Path(__file__).resolve().parents[1]
if str(WEB_DIR) not in sys.path:
    sys.path.insert(0, str(WEB_DIR))

from src.model_loader import CORE_FEATURES

DATA_PATH = WEB_DIR / "database" / "energydata_complete.csv"
MODELS_DIR = WEB_DIR / "models"
CHECKSUM_PATH = MODELS_DIR / "checksums.json"
RANDOM_SEED = 42


def load_appliances_dataset(csv_path: Path = DATA_PATH) -> pd.DataFrame:
    """Load the local UCI Appliances CSV dataset (or fallback to UCI/GitHub if missing)."""
    if csv_path.is_file():
        return pd.read_csv(csv_path)
    csv_url = "https://raw.githubusercontent.com/LuisM78/Appliances-energy-prediction-data/master/energydata_complete.csv"
    return pd.read_csv(csv_url)


def prepare_features(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Build deterministic causal-lag and cyclical time features matching CORE_FEATURES."""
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
    return df.dropna(subset=CORE_FEATURES + ["Appliances"]).copy()


def build_pipelines() -> dict[str, Pipeline]:
    """Construct the 3 model pipelines using a consistent random seed."""
    return {
        "linear_regression.pkl": Pipeline([
            ("scaler", StandardScaler()),
            ("model", LinearRegression()),
        ]),
        "random_forest.pkl": Pipeline([
            ("scaler", StandardScaler()),
            ("model", RandomForestRegressor(
                n_estimators=100,
                max_depth=12,
                min_samples_leaf=1,
                n_jobs=1,
                random_state=RANDOM_SEED,
            )),
        ]),
        "xgboost.pkl": Pipeline([
            ("scaler", StandardScaler()),
            ("model", xgb.XGBRegressor(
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
            )),
        ]),
    }


def eval_predictions(y_true: np.ndarray, y_pred: np.ndarray) -> tuple[float, float, float]:
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    r2 = float(r2_score(y_true, y_pred))
    return mae, rmse, r2


def main() -> None:
    parser = argparse.ArgumentParser(description="Train/evaluate Appliances forecasting pipelines.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--eval-only", action="store_true", help="Evaluate existing .pkl models without overwriting files.")
    mode.add_argument("--retrain", action="store_true", help="Retrain all pipelines, save .pkl artifacts, and update checksums.json.")
    args = parser.parse_args()

    print(f"1. Loading dataset from: {DATA_PATH}")
    raw_df = load_appliances_dataset()
    df_clean = prepare_features(raw_df)

    train_size = int(len(df_clean) * 0.8)
    train_df = df_clean.iloc[:train_size]
    test_df = df_clean.iloc[train_size:]

    X_train, y_train = train_df[CORE_FEATURES], train_df["Appliances"].to_numpy()
    X_test, y_test = test_df[CORE_FEATURES], test_df["Appliances"].to_numpy()

    print(f"2. Temporal split (no shuffle): clean={len(df_clean)}, train={len(train_df)} "
          f"[{train_df['date'].min()} -> {train_df['date'].max()}], "
          f"test={len(test_df)} [{test_df['date'].min()} -> {test_df['date'].max()}]")

    p_mae, p_rmse, p_r2 = eval_predictions(y_test, test_df["lag_1"].to_numpy())
    print(f"   Persistence Baseline (lag_1): MAE={p_mae:.4f} | RMSE={p_rmse:.4f} | R2={p_r2:.4f}")

    if args.retrain:
        MODELS_DIR.mkdir(parents=True, exist_ok=True)
        pipelines = build_pipelines()
        for fname, pipe in pipelines.items():
            pipe.fit(X_train, y_train)
            mae, rmse, r2 = eval_predictions(y_test, pipe.predict(X_test))
            print(f"   Trained {fname:22s}: MAE={mae:.4f} | RMSE={rmse:.4f} | R2={r2:.4f}")
            joblib.dump(pipe, MODELS_DIR / fname)

        # Save champion aliases and standalone artifacts
        joblib.dump(pipelines["xgboost.pkl"], MODELS_DIR / "full_pipeline.pkl")
        joblib.dump(pipelines["xgboost.pkl"], MODELS_DIR / "best_model.pkl")
        joblib.dump(CORE_FEATURES, MODELS_DIR / "features.pkl")
        joblib.dump(StandardScaler().fit(X_train), MODELS_DIR / "scaler.pkl")

        checksums = {}
        for fname in ["full_pipeline.pkl", "best_model.pkl", "linear_regression.pkl", "random_forest.pkl", "xgboost.pkl", "features.pkl", "scaler.pkl"]:
            fpath = MODELS_DIR / fname
            checksums[fname] = {
                "sha256": hashlib.sha256(fpath.read_bytes()).hexdigest(),
                "size_bytes": fpath.stat().st_size,
            }
        CHECKSUM_PATH.write_text(json.dumps(checksums, indent=2), encoding="utf-8")
        print(f"3. Saved all models and updated checksums at {CHECKSUM_PATH}")
    else:
        print("3. Evaluating saved .pkl models (pass --retrain to overwrite):")
        for fname in ["linear_regression.pkl", "random_forest.pkl", "xgboost.pkl", "full_pipeline.pkl"]:
            fpath = MODELS_DIR / fname
            if not fpath.is_file():
                print(f"   {fname}: MISSING")
                continue
            pipe = joblib.load(fpath)
            mae, rmse, r2 = eval_predictions(y_test, pipe.predict(X_test))
            print(f"   {fname:22s}: MAE={mae:.4f} | RMSE={rmse:.4f} | R2={r2:.4f}")


if __name__ == "__main__":
    main()
