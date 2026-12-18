"""
Software-Based Live Factory Simulation Engine (WebSocket-ready).
Generates reproducible synthetic telemetry across 24 virtual machines
with 10 selectable industrial scenarios.
All generated records are strictly marked `is_synthetic = True`.
"""

import asyncio
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import numpy as np


SCENARIOS = [
    "normal_operation",
    "gradual_degradation",
    "abnormal_temperature",
    "tool_wear_progression",
    "increased_torque",
    "workload_fluctuation",
    "data_interruption",
    "multi_machine_anomalies",
    "dependency_disruption",
    "maintenance_recovery",
]


class FactorySimulator:
    def __init__(self, seed: int = 42):
        self.seed = seed
        self.rng = np.random.default_rng(seed)
        self.running = False
        self.paused = False
        self.scenario = "normal_operation"
        self.speed_multiplier = 1.0
        self.target_machine_code: Optional[str] = None
        self.tick_count = 0
        self.machines_state: Dict[str, Dict[str, Any]] = {}
        self.injected_anomaly: Optional[Dict[str, Any]] = None

    def initialize_from_machines(self, machines: List[Dict[str, Any]]):
        self.rng = np.random.default_rng(self.seed)
        self.tick_count = 0
        self.machines_state = {}
        for m in machines:
            code = m["machine_code"]
            self.machines_state[code] = {
                "machine_id": m["id"],
                "machine_code": code,
                "name": m["name"],
                "category": m["category"],
                "machine_type": m.get("machine_type", "M"),
                "air_temperature": 300.0 + float(self.rng.normal(0, 0.8)),
                "process_temperature": 310.0 + float(self.rng.normal(0, 0.8)),
                "rotational_speed": 1520.0 + float(self.rng.normal(0, 45)),
                "torque": 40.0 + float(self.rng.normal(0, 3.5)),
                "tool_wear": float(self.rng.uniform(20, 95)),
                "production_load": 78.0 + float(self.rng.normal(0, 5)),
                "energy_consumption": 18.5 + float(self.rng.normal(0, 1.5)),
                "vibration": 0.45 + float(self.rng.normal(0, 0.05)),
                "online": True,
                "is_synthetic": True,
            }

    def reset(self, machines: List[Dict[str, Any]], seed: Optional[int] = None):
        if seed is not None:
            self.seed = seed
        self.running = False
        self.paused = False
        self.scenario = "normal_operation"
        self.injected_anomaly = None
        self.initialize_from_machines(machines)

    def inject_anomaly(self, machine_code: str, parameter: str = "torque", magnitude: float = 1.45):
        self.injected_anomaly = {
            "machine_code": machine_code,
            "parameter": parameter,
            "magnitude": magnitude,
            "remaining_ticks": 8,
        }

    def step(self) -> Dict[str, Any]:
        self.tick_count += 1
        now = datetime.now(timezone.utc).isoformat()
        updates = []
        alerts = []

        codes = list(self.machines_state.keys())
        target = self.target_machine_code or (codes[0] if codes else None)

        for idx, code in enumerate(codes):
            st = self.machines_state[code]
            is_target = (code == target) or (self.scenario == "multi_machine_anomalies" and idx % 5 == 0)

            # Base random walk
            st["air_temperature"] = round(300.0 + float(self.rng.normal(0, 0.7)), 2)
            st["process_temperature"] = round(st["air_temperature"] + 10.0 + float(self.rng.normal(0, 0.6)), 2)
            st["rotational_speed"] = round(max(900.0, 1520.0 + float(self.rng.normal(0, 40))), 1)
            st["torque"] = round(max(10.0, 40.0 + float(self.rng.normal(0, 3.2))), 2)
            st["tool_wear"] = round(min(250.0, st["tool_wear"] + 0.4), 1)
            st["production_load"] = round(float(np.clip(78.0 + self.rng.normal(0, 4.0), 30.0, 100.0)), 1)
            st["energy_consumption"] = round(max(5.0, 18.5 + (st["torque"] - 40.0) * 0.25 + float(self.rng.normal(0, 0.8))), 2)
            st["vibration"] = round(max(0.1, 0.45 + float(self.rng.normal(0, 0.04))), 3)
            st["online"] = True

            # Apply scenario effects
            if self.scenario == "gradual_degradation" and is_target:
                st["tool_wear"] = round(min(248.0, st["tool_wear"] + 3.5), 1)
                st["vibration"] = round(st["vibration"] + 0.08 * min(10, self.tick_count), 3)
                st["process_temperature"] = round(st["process_temperature"] + 0.5 * min(10, self.tick_count), 2)
            elif self.scenario == "abnormal_temperature" and is_target:
                st["air_temperature"] = round(303.5 + float(self.rng.normal(0, 0.5)), 2)
                st["process_temperature"] = round(311.2 + float(self.rng.normal(0, 0.5)), 2)
                st["rotational_speed"] = round(1310.0 + float(self.rng.normal(0, 20)), 1)
            elif self.scenario == "tool_wear_progression" and is_target:
                st["tool_wear"] = round(min(250.0, st["tool_wear"] + 8.0), 1)
            elif self.scenario == "increased_torque" and is_target:
                st["torque"] = round(64.5 + float(self.rng.normal(0, 2.5)), 2)
                st["energy_consumption"] = round(st["energy_consumption"] + 7.5, 2)
            elif self.scenario == "workload_fluctuation":
                wave = 22.0 * np.sin(self.tick_count * 0.5 + idx)
                st["production_load"] = round(float(np.clip(75.0 + wave, 25.0, 100.0)), 1)
                st["rotational_speed"] = round(1520.0 + wave * 6.0, 1)
            elif self.scenario == "data_interruption" and is_target:
                st["online"] = False
            elif self.scenario == "multi_machine_anomalies" and is_target:
                st["torque"] = round(59.0 + float(self.rng.normal(0, 3.0)), 2)
                st["process_temperature"] = round(314.8 + float(self.rng.normal(0, 0.8)), 2)
            elif self.scenario == "dependency_disruption" and is_target:
                st["rotational_speed"] = 0.0
                st["torque"] = 0.0
                st["online"] = False
            elif self.scenario == "maintenance_recovery" and is_target:
                st["tool_wear"] = round(max(12.0, st["tool_wear"] * 0.65), 1)
                st["torque"] = round(38.0 + float(self.rng.normal(0, 1.5)), 2)
                st["vibration"] = 0.38

            # Apply manual anomaly injection
            if self.injected_anomaly and self.injected_anomaly["machine_code"] == code:
                param = self.injected_anomaly["parameter"]
                mag = self.injected_anomaly["magnitude"]
                if param in st and isinstance(st[param], (int, float)):
                    st[param] = round(float(st[param]) * mag, 2)
                self.injected_anomaly["remaining_ticks"] -= 1
                if self.injected_anomaly["remaining_ticks"] <= 0:
                    self.injected_anomaly = None

            # Compute synthetic health indicator
            wear_penalty = max(0.0, (st["tool_wear"] - 140.0) * 0.35)
            torque_penalty = max(0.0, (st["torque"] - 52.0) * 1.1)
            temp_diff = st["process_temperature"] - st["air_temperature"]
            heat_penalty = max(0.0, (9.2 - temp_diff) * 8.0) if st["online"] else 0.0
            vib_penalty = max(0.0, (st["vibration"] - 0.85) * 25.0)
            health = round(float(np.clip(98.0 - wear_penalty - torque_penalty - heat_penalty - vib_penalty, 12.0, 99.5)), 1)

            if not st["online"]:
                status = "Offline"
            elif health < 55.0:
                status = "Critical"
                alerts.append({"machine_code": code, "severity": "Critical", "message": f"{code} health dropped to {health}%"})
            elif health < 78.0:
                status = "Warning"
                alerts.append({"machine_code": code, "severity": "Warning", "message": f"{code} operating stress elevated ({health}%)"})
            else:
                status = "Healthy"

            updates.append(
                {
                    **st,
                    "health_score": health,
                    "status": status,
                    "timestamp": now,
                    "is_synthetic": True,
                }
            )

        return {
            "tick": self.tick_count,
            "timestamp": now,
            "scenario": self.scenario,
            "seed": self.seed,
            "is_synthetic": True,
            "machines": updates,
            "alerts": alerts[:8],
        }


simulator = FactorySimulator(seed=42)
