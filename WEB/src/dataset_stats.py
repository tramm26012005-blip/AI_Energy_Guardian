"""Statistics and chronological baseline evaluation for the local minute dataset."""
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

DATA_PATH = Path(__file__).resolve().parents[2] / "individual+household+electric+power+consumption" / "household_power_consumption.txt"
MEASUREMENTS = ["Global_active_power", "Global_reactive_power", "Voltage", "Global_intensity", "Sub_metering_1", "Sub_metering_2", "Sub_metering_3"]


def get_dataset_stats():
    stat = DATA_PATH.stat()
    return _summarize(str(DATA_PATH), stat.st_mtime_ns, stat.st_size)


@st.cache_data(show_spinner="Đang tính số liệu từ dữ liệu điện hộ gia đình…", max_entries=2)
def _summarize(path, modified, size):
    # A row-based chronological split preserves time order and excludes future data.
    with open(path, "rb") as source:
        count = sum(1 for line in source if line.strip()) - 1
    split = int(count * 0.8)
    offset = missing_rows = missing_cells = invalid_times = duplicates = 0
    train_sum = train_count = n = 0
    target_sum = target_squared = 0.0
    errors = {"Kỳ trước (1 phút)": [0.0, 0.0], "Trung bình tập đầu": [0.0, 0.0]}
    daily_parts = []
    evaluation_parts = []
    first_time = last_time = previous_time = None
    previous_energy = np.nan
    columns = None
    for chunk in pd.read_csv(path, sep=";", na_values=["?"], chunksize=150_000):
        columns = list(chunk.columns)
        values = chunk[MEASUREMENTS].apply(pd.to_numeric, errors="coerce")
        missing_rows += int(values.isna().any(axis=1).sum())
        missing_cells += int(values.isna().sum().sum())
        times = pd.to_datetime(chunk["Date"] + " " + chunk["Time"], format="%d/%m/%Y %H:%M:%S", errors="coerce")
        invalid_times += int(times.isna().sum())
        if times.dropna().empty:
            offset += len(chunk)
            continue
        if first_time is None:
            first_time = times.min()
        last_time = times.max()
        shifted_time = times.shift(1)
        shifted_time.iloc[0] = previous_time
        gaps = times - shifted_time
        duplicates += int((gaps == pd.Timedelta(0)).sum())
        if (gaps.dropna() < pd.Timedelta(0)).any():
            raise ValueError("Dữ liệu chưa được sắp theo thời gian tăng dần.")
        # Global_active_power is kW averaged over one minute, hence Wh = kW * 1000 / 60.
        energy = values["Global_active_power"].where(values["Global_active_power"] >= 0) * 1000 / 60
        lag = energy.shift(1)
        lag.iloc[0] = previous_energy
        train_mask = np.arange(offset, offset + len(chunk)) < split
        train = energy[train_mask & times.notna() & energy.notna()]
        train_sum += float(train.sum())
        train_count += len(train)
        valid = (~train_mask) & energy.notna() & lag.notna() & (gaps == pd.Timedelta(minutes=1))
        observed = energy[valid]
        persistence = lag[valid]
        mean = train_sum / train_count if train_count else np.nan
        if len(observed) and np.isfinite(mean):
            n += len(observed)
            target_sum += float(observed.sum())
            target_squared += float((observed ** 2).sum())
            for name, prediction in (("Kỳ trước (1 phút)", persistence), ("Trung bình tập đầu", mean)):
                difference = observed - prediction
                errors[name][0] += float(difference.abs().sum())
                errors[name][1] += float((difference ** 2).sum())
            paired = pd.DataFrame({"day": times[valid].dt.normalize(), "actual_kwh": observed / 1000, "predicted_kwh": persistence / 1000})
            evaluation_parts.append(paired.groupby("day")[["actual_kwh", "predicted_kwh"]].sum())
        daily = pd.DataFrame({"day": times.dt.normalize(), "kwh": energy / 1000})
        daily_parts.append(daily.groupby("day")["kwh"].agg(["sum", "count"]))
        previous_time, previous_energy = times.iloc[-1], energy.iloc[-1]
        offset += len(chunk)
    metrics = []
    variance = target_squared - target_sum ** 2 / n if n else 0
    for name, (absolute, squared) in errors.items():
        metrics.append({"Mô hình": name, "MAE (Wh/phút)": absolute / n if n else np.nan,
                        "RMSE (Wh/phút)": np.sqrt(squared / n) if n else np.nan,
                        "R²": 1 - squared / variance if variance > 0 else np.nan, "Số mẫu kiểm thử": n})
    daily = pd.concat(daily_parts).groupby(level=0).sum()
    paired = pd.concat(evaluation_parts).groupby(level=0).sum() if evaluation_parts else pd.DataFrame(columns=["actual_kwh", "predicted_kwh"])
    return dict(rows=count, missing_rows=missing_rows, missing_cells=missing_cells, invalid_times=invalid_times,
                duplicates=duplicates, numeric_columns=MEASUREMENTS, columns=columns, start=str(first_time), end=str(last_time),
                split=split, test_rows=count-split, evaluation_rows=n, daily=daily, paired=paired,
                metrics=pd.DataFrame(metrics), total_kwh=float(daily["sum"].sum()))


def get_anomaly_dataset():
    stat = DATA_PATH.stat()
    return _load_anomaly_periods(str(DATA_PATH), stat.st_mtime_ns, stat.st_size)


@st.cache_data(show_spinner="Đang tổng hợp chu kỳ 10 phút từ dữ liệu nguồn…", max_entries=2)
def _load_anomaly_periods(path, modified, size):
    parts = []
    for chunk in pd.read_csv(path, sep=";", usecols=["Date", "Time", "Global_active_power"],
                             na_values=["?"], chunksize=150_000):
        times = pd.to_datetime(chunk["Date"] + " " + chunk["Time"],
                               format="%d/%m/%Y %H:%M:%S", errors="coerce")
        power = pd.to_numeric(chunk["Global_active_power"], errors="coerce")
        energy = power.where(power >= 0) * 1000 / 60
        samples = pd.DataFrame({"period": times.dt.floor("10min"), "energy_wh": energy})
        parts.append(samples.groupby("period")["energy_wh"].agg(["sum", "count"]))
    periods = pd.concat(parts).groupby(level=0).sum().sort_index()
    # Keep missing/partial intervals on the index so lag cannot jump over a gap.
    complete = periods["count"].eq(10)
    actual = periods["sum"].where(complete)
    previous = actual.shift(1).where(periods.index.to_series().diff().eq(pd.Timedelta(minutes=10)))
    return pd.DataFrame({"actual_wh": actual, "expected_wh": previous,
                         "minutes": periods["count"].astype(int)}).rename_axis("period")
