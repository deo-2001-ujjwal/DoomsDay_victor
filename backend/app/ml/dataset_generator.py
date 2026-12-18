"""
Dataset generator and loader for TITAN AI.
Generates clearly labelled synthetic demonstration datasets modeled on:
1. AI4I 2020 Predictive Maintenance Dataset (classification)
2. NASA C-MAPSS Run-to-Failure Dataset (Remaining Useful Life & Historical Replay)
"""

from pathlib import Path
import numpy as np
import pandas as pd


def generate_ai4i_sample_dataset(output_path: Path, n_rows: int = 3000, seed: int = 42) -> Path:
    rng = np.random.default_rng(seed)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    types = rng.choice(["L", "M", "H"], size=n_rows, p=[0.6, 0.3, 0.1])
    air_temp = rng.normal(300.0, 2.0, size=n_rows).round(1)
    process_temp = (air_temp + 10.0 + rng.normal(0.0, 1.0, size=n_rows)).round(1)
    rot_speed = rng.normal(1538.0, 179.0, size=n_rows).clip(1168, 2886).round(0).astype(int)
    torque = rng.normal(40.0, 9.9, size=n_rows).clip(3.8, 76.6).round(1)

    base_wear = rng.uniform(0, 220, size=n_rows)
    type_offset = np.where(types == "H", 15.0, np.where(types == "M", 8.0, 0.0))
    tool_wear = (base_wear + type_offset * rng.uniform(0.2, 1.2, size=n_rows)).clip(0, 253).round(0).astype(int)

    # Physical failure modes modeled after AI4I 2020 rules (plus realistic noise)
    power_w = torque * (rot_speed * 2 * np.pi / 60.0)
    twf = ((tool_wear >= 200) & (rng.random(n_rows) < 0.35)).astype(int)
    hdf = (((process_temp - air_temp) < 8.6) & (rot_speed < 1380)).astype(int)
    pwf = ((power_w < 3500) | (power_w > 9000)).astype(int)
    overstrain_thresh = np.where(types == "L", 11000, np.where(types == "M", 12000, 13000))
    osf = ((tool_wear * torque) > overstrain_thresh).astype(int)
    rnf = (rng.random(n_rows) < 0.002).astype(int)

    machine_failure = ((twf | hdf | pwf | osf | rnf) > 0).astype(int)

    udi = np.arange(1, n_rows + 1)
    product_id = [f"{t}{10000 + i}" for i, t in enumerate(types)]

    df = pd.DataFrame(
        {
            "UDI": udi,
            "Product ID": product_id,
            "Type": types,
            "Air temperature [K]": air_temp,
            "Process temperature [K]": process_temp,
            "Rotational speed [rpm]": rot_speed,
            "Torque [Nm]": torque,
            "Tool wear [min]": tool_wear,
            "Machine failure": machine_failure,
            "TWF": twf,
            "HDF": hdf,
            "PWF": pwf,
            "OSF": osf,
            "RNF": rnf,
        }
    )
    df.to_csv(output_path, index=False)
    return output_path


def generate_cmapss_sample_dataset(output_path: Path, n_units: int = 30, seed: int = 42) -> Path:
    """
    Generates a synthetic run-to-failure turbofan-style degradation dataset
    for Historical Failure Replay and Remaining Useful Life (RUL) modeling.
    Cycles are explicitly kept in cycles (never converted to hours/days).
    """
    rng = np.random.default_rng(seed)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    for unit_id in range(1, n_units + 1):
        max_cycles = int(rng.integers(140, 260))
        onset = int(max_cycles * rng.uniform(0.45, 0.65))
        base_temp = 518.67 + rng.normal(0, 0.5)
        base_hpc_temp = 1589.7 + rng.normal(0, 2.0)
        base_pressure = 554.3 + rng.normal(0, 0.6)
        base_rpm = 2388.0 + rng.normal(0, 1.5)
        base_vib = 0.42 + rng.normal(0, 0.03)

        for cycle in range(1, max_cycles + 1):
            rul = max_cycles - cycle
            deg = 0.0
            if cycle > onset:
                progress = (cycle - onset) / max(1, max_cycles - onset)
                deg = progress ** 1.7

            s2_temp = base_temp + deg * 3.8 + rng.normal(0, 0.35)
            s4_hpc_temp = base_hpc_temp + deg * 24.5 + rng.normal(0, 1.8)
            s7_pressure = base_pressure - deg * 5.2 + rng.normal(0, 0.4)
            s12_rpm = base_rpm - deg * 18.0 + rng.normal(0, 1.1)
            s15_vibration = base_vib + deg * 1.45 + rng.normal(0, 0.04)
            health_index = max(0.0, min(100.0, 100.0 * (1.0 - 0.88 * deg) + rng.normal(0, 1.2)))

            rows.append(
                {
                    "unit_id": unit_id,
                    "cycle": cycle,
                    "rul": rul,
                    "sensor_temp_inlet": round(float(s2_temp), 2),
                    "sensor_temp_hpc": round(float(s4_hpc_temp), 2),
                    "sensor_pressure_hpc": round(float(s7_pressure), 2),
                    "sensor_core_rpm": round(float(s12_rpm), 2),
                    "sensor_vibration": round(float(s15_vibration), 3),
                    "true_health_index": round(float(health_index), 1),
                    "is_synthetic": True,
                }
            )

    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False)
    return output_path
