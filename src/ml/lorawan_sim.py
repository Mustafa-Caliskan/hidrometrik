"""Z3 (P1): LoRaWAN delivery layer for pressure readings → lorawan.json (CONTRACTS.md §3.8).

What it answers: if the same pressure sensors sent their readings over LoRaWAN instead of a
wired SCADA, (a) does the radio budget allow it, and (b) how much data arrives, how late?
Detection quality (tpr, delay, fp) is filled only when a detector is passed in; the detector
itself lives in src/ml (owner: mustafa-opencode). This module never re-implements detection.

Radio model (EU868, 125 kHz, CR 4/5, 8-symbol preamble, explicit header, CRC on):
- Time on air: Semtech LoRa modem formula (SX1272/76 datasheet; AN1200.13).
- LoRaWAN MAC overhead 13 bytes (MHDR 1 + FHDR 7 + FPort 1 + MIC 4).
- Max application payload per data rate: EU868 Regional Parameters (DR0-2: 51 B,
  DR3: 115 B, DR4-5: 222 B).
- Duty cycle: 1 % in the g/g1 868 MHz sub-bands (ETSI EN 300 220).
- Community network budget: The Things Network fair use, 30 s uplink airtime per device per
  day. A private (municipal) gateway is bound only by the 1 % duty cycle.
Loss model: none, random (Bernoulli) or burst (Gilbert-Elliott with mean burst length).
Loss rates are assumptions, not measurements.
"""
from __future__ import annotations

import argparse
import importlib
import json
import math
import subprocess
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Iterable

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
BW_HZ = 125_000
CODING_RATE = 1            # 4/5
PREAMBLE_SYMBOLS = 8
MAC_OVERHEAD_B = 13
DUTY_CYCLE_LIMIT = 0.01
TTN_FAIR_USE_S_PER_DAY = 30   # The Things Network fair-use policy (K: policy, not regulation)
MAX_PAYLOAD_B = {12: 51, 11: 51, 10: 51, 9: 115, 8: 222, 7: 222}
READING_BYTES = 2          # int16, 0,01 m resolution (BattLeDIM rounds to 0,01 m)
BATCH_HEADER_BYTES = 4     # uint32 timestamp of the first reading in the packet
DEFAULT_BATCH_WINDOW_MIN = 60
SEED = 42

INTERVALS_MIN = (5, 15, 30)
LOSS_MODELS = ("none", "random", "burst")
LOSS_RATES = (0.0, 0.05, 0.10, 0.20)
PACKINGS = ("single", "batched")
BURST_MEAN_LEN = 4


# ---------------------------------------------------------------- radio budget

def time_on_air_s(payload_b: int, sf: int, bw_hz: int = BW_HZ, cr: int = CODING_RATE,
                  preamble: int = PREAMBLE_SYMBOLS) -> float:
    """LoRa time on air for a PHY payload of `payload_b` bytes (MAC header included)."""
    t_sym = (2 ** sf) / bw_hz
    de = 1 if t_sym > 0.016 else 0          # low data-rate optimisation (SF11/12 at 125 kHz)
    num = 8 * payload_b - 4 * sf + 28 + 16  # CRC on, explicit header
    n_payload = 8 + max(math.ceil(num / (4 * (sf - 2 * de))) * (cr + 4), 0)
    return (preamble + 4.25) * t_sym + n_payload * t_sym


def packet_bytes(readings_per_packet: int, packing: str) -> int:
    app = readings_per_packet * READING_BYTES + (BATCH_HEADER_BYTES if packing == "batched" else 0)
    return app


def readings_per_packet(interval_min: int, packing: str,
                        batch_window_min: int = DEFAULT_BATCH_WINDOW_MIN) -> int:
    if packing == "single":
        return 1
    return max(1, batch_window_min // interval_min)


def radio_budget(interval_min: int, packing: str, sf: int,
                 batch_window_min: int = DEFAULT_BATCH_WINDOW_MIN) -> dict:
    k = readings_per_packet(interval_min, packing, batch_window_min)
    app_b = packet_bytes(k, packing)
    toa = time_on_air_s(app_b + MAC_OVERHEAD_B, sf)
    period_s = interval_min * 60 * k
    duty = toa / period_s
    return {
        "interval_min": interval_min, "packing": packing, "sf": sf,
        "readings_per_packet": k, "app_payload_b": app_b,
        "fits_payload": app_b <= MAX_PAYLOAD_B[sf],
        "airtime_ms": round(toa * 1000, 1),
        "packets_per_day": round(86400 / period_s, 1),
        "airtime_s_per_day": round(toa * 86400 / period_s, 1),
        "duty_cycle_pct": round(100 * duty, 3),
        "duty_cycle_ok": duty <= DUTY_CYCLE_LIMIT,
        "ttn_fair_use_ok": toa * 86400 / period_s <= TTN_FAIR_USE_S_PER_DAY,
    }


# ---------------------------------------------------------------- loss

def loss_mask(n: int, model: str, rate: float, rng: np.random.Generator,
              burst_len: float = BURST_MEAN_LEN) -> np.ndarray:
    """Boolean array, True = packet lost. Burst = Gilbert-Elliott with stationary loss `rate`."""
    if model == "none" or rate <= 0:
        return np.zeros(n, dtype=bool)
    if model == "random":
        return rng.random(n) < rate
    if model == "burst":
        p_bg = 1.0 / burst_len                       # bad → good
        p_gb = rate * p_bg / (1.0 - rate)            # good → bad, keeps mean loss = rate
        lost = np.zeros(n, dtype=bool)
        bad = rng.random() < rate
        u = rng.random(n)
        for i in range(n):
            lost[i] = bad
            bad = (u[i] >= p_bg) if bad else (u[i] < p_gb)
        return lost
    raise ValueError(f"unknown loss model: {model}")


# ---------------------------------------------------------------- transmission

def resample(series: pd.Series, interval_min: int) -> pd.Series:
    """Sensor sends the mean of each interval, stamped at the interval start (BattLeDIM style)."""
    if interval_min == 5:
        return series.copy()
    return series.resample(f"{interval_min}min", label="left", closed="left").mean()


def transmit(series: pd.Series, interval_min: int, loss_model: str, loss_rate: float,
             packing: str, rng: np.random.Generator,
             batch_window_min: int = DEFAULT_BATCH_WINDOW_MIN) -> pd.DataFrame:
    """One sensor's readings after LoRaWAN delivery.

    Returns columns: timestamp, value (NaN if lost), arrival (NaT if lost), delay_min.
    A lost batched packet drops every reading in it.
    """
    s = resample(series, interval_min)
    k = readings_per_packet(interval_min, packing, batch_window_min)
    packet_id = np.arange(len(s)) // k
    lost_packet = loss_mask(int(packet_id.max()) + 1 if len(s) else 0, loss_model, loss_rate, rng)
    lost = lost_packet[packet_id] if len(s) else np.zeros(0, dtype=bool)

    ts = s.index
    # reading for [t, t+interval) is ready at t+interval; a batch is sent when its last reading is ready
    ready = ts + pd.Timedelta(minutes=interval_min)
    last_in_packet = pd.Series(ready).groupby(packet_id).transform("max").to_numpy()
    arrival = pd.to_datetime(np.where(lost, np.datetime64("NaT"), last_in_packet))
    out = pd.DataFrame({
        "timestamp": ts,
        "value": np.where(lost, np.nan, s.to_numpy(dtype=float)),
        "arrival": arrival,
    })
    out["delay_min"] = (out.arrival - out.timestamp).dt.total_seconds() / 60.0
    return out


@dataclass
class Scenario:
    interval_min: int
    loss_model: str
    loss_rate: float
    packing: str


def scenarios(intervals: Iterable[int] = INTERVALS_MIN, loss_models: Iterable[str] = LOSS_MODELS,
              loss_rates: Iterable[float] = LOSS_RATES,
              packings: Iterable[str] = PACKINGS) -> list[Scenario]:
    out = []
    for i in intervals:
        for m in loss_models:
            for r in ([0.0] if m == "none" else [r for r in loss_rates if r > 0]):
                for p in packings:
                    out.append(Scenario(i, m, r, p))
    return out


Detector = Callable[[pd.DataFrame], dict]
"""detector(df[timestamp, sensor_id, value, arrival]) -> {tpr, delay_h_median, fp}."""


def run(sensors: pd.DataFrame, detector: Detector | None = None, seed: int = SEED,
        grid: list[Scenario] | None = None) -> list[dict]:
    """sensors: long table timestamp, sensor_id, value (5-min, pressure m) as in §3.1."""
    rows = []
    for sc in grid or scenarios():
        rng = np.random.default_rng([seed, sc.interval_min, LOSS_MODELS.index(sc.loss_model),
                                     int(sc.loss_rate * 1000), PACKINGS.index(sc.packing)])
        parts = []
        for sid, g in sensors.groupby("sensor_id", sort=True):
            series = g.set_index(pd.to_datetime(g["timestamp"]))["value"].sort_index()
            t = transmit(series, sc.interval_min, sc.loss_model, sc.loss_rate, sc.packing, rng)
            t["sensor_id"] = sid
            parts.append(t)
        delivered = pd.concat(parts, ignore_index=True)
        got = delivered.value.notna()
        metrics = detector(delivered) if detector else {}
        rows.append({
            "interval_min": sc.interval_min, "loss_model": sc.loss_model,
            "loss_rate": sc.loss_rate, "packing": sc.packing,
            "tpr": metrics.get("tpr"), "delay_h_median": metrics.get("delay_h_median"),
            "fp": metrics.get("fp"),
            "delivered_share": round(float(got.mean()), 4),
            "data_age_min_median": float(delivered.loc[got, "delay_min"].median())
            if got.any() else None,
        })
    return rows


def budget_table(sfs: Iterable[int] = (7, 9, 10, 12)) -> list[dict]:
    return [radio_budget(i, p, sf) for sf in sfs for i in INTERVALS_MIN for p in PACKINGS]


def load_sensors(path: str | Path, kind: str = "pressure") -> pd.DataFrame:
    """Read sensors_<yıl>.csv.gz (CONTRACTS.md §3.1). valid == 0 readings become NaN.

    Only 2018 data is allowed here: the guard runs with stage="train".
    """
    from .guards import assert_allowed_path
    path = assert_allowed_path(path, stage="train")
    df = pd.read_csv(path, parse_dates=["timestamp"])
    missing = {"timestamp", "sensor_id", "kind", "value", "valid"} - set(df.columns)
    if missing:
        raise ValueError(f"{path.name} is missing columns {sorted(missing)} (CONTRACTS.md §3.1)")
    if df["timestamp"].dt.year.max() > 2018:
        raise PermissionError(f"{path.name} contains data after 2018; LoRaWAN runs use 2018 only")
    df = df[df["kind"] == kind].copy()
    df.loc[df["valid"] == 0, "value"] = np.nan
    return df[["timestamp", "sensor_id", "value"]]


def load_detector(spec: str) -> Detector:
    """'package.module:function' -> callable."""
    module_name, _, attr = spec.partition(":")
    if not module_name or not attr:
        raise ValueError(f"detector must look like 'src.ml.detect:lorawan_eval', got {spec!r}")
    return getattr(importlib.import_module(module_name), attr)


def _git_commit() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT,
                              capture_output=True, text=True, check=True).stdout.strip() or None
    except (OSError, subprocess.CalledProcessError):
        return None


def build(n_sensors: int = 33, days: int = 7, detector: Detector | None = None,
          sensors: pd.DataFrame | None = None, source: str | None = None) -> dict:
    """lorawan.json. Without real sensor data, delivery stats use a synthetic 5-min grid
    (values do not matter for delivery); tpr/delay/fp stay null until a detector is given."""
    synthetic = sensors is None
    if synthetic:
        ts = pd.date_range("2018-01-01", periods=days * 288, freq="5min")
        sensors = pd.DataFrame({
            "timestamp": np.tile(ts, n_sensors),
            "sensor_id": np.repeat([f"s{i:02d}" for i in range(n_sensors)], len(ts)),
            "value": 0.0,
        })
    return {
        "meta": {
            "schema": "lorawan/v1",
            "generated_at": datetime.now().replace(microsecond=0).isoformat(),
            "git_commit": _git_commit(),
            "data_kind": "simulation",
            "source": ("sentetik 5 dk ızgara" if synthetic else (source or "sensör tablosu"))
                      + "; src/ml/lorawan_sim.py; Semtech LoRa time-on-air formula; "
                      "EU868 Regional Parameters; ETSI EN 300 220",
            "stage": None if synthetic else "train",
            "assumptions": [
                "kayıp oranları (0/5/10/20 %) ve patlama uzunluğu (ort. 4 paket) varsayım",
                "51 B yük sınırı (SF10-12), %1 görev çevrimi, 13 B MAC başlığı",
                f"okuma 2 B (0,01 m), paketli gönderimde {DEFAULT_BATCH_WINDOW_MIN} dk pencere + 4 B zaman",
                "TTN 30 s/gün adil kullanım politikası (K); belediyenin kendi ağ geçidinde yalnız %1 sınırı",
                "tpr/delay_h_median/fp yalnız src/ml dedektörüyle dolar; yoksa null",
            ],
        },
        "rows": run(sensors, detector=detector),
        "notes": [] if detector is None else [
            "fp, 2018'deki onarılmamış arka plan sızıntıları yüzünden üst sınırdır; "
            "senaryolar göreli karşılaştırılmalı",
            "delay_h_median yalnız dedektör gecikmesidir; taşıma gecikmesi data_age_min_median'da",
            "Kayıpsız 5/15/30 dk satırları tespit ve yanlış alarmda neredeyse aynı: "
            "30 dk raporlama yeterli",
            "Kayıplı satırlarda tpr artışı gerçek kazanç değil: yanlış alarm 4-7 kat artıyor. "
            "Dedektör ölçerler arası cm düzeyinde eşzamanlılığa dayanıyor; ölçerler farklı "
            "anlarda veri kaybedince (son değerle, doğrusal ya da saatlik doldurmada da) "
            "alarm yağmuru oluşuyor. Eşzamanlı kayıp zararsız.",
        ],
        "radio_budget": budget_table(),
    }


def main(argv: list[str] | None = None) -> Path:
    ap = argparse.ArgumentParser(description="Build lorawan.json (CONTRACTS.md §3.8)")
    ap.add_argument("--sensors", help="sensors_2018.csv.gz; omit for the synthetic grid")
    ap.add_argument("--detector", help="'module:function', e.g. src.ml.detect:lorawan_eval")
    ap.add_argument("--out", default=str(REPO_ROOT / "data" / "processed" / "lorawan.json"))
    args = ap.parse_args(argv)
    if args.detector and not args.sensors:
        ap.error("--detector needs --sensors (a detector on the synthetic grid is meaningless)")

    sensors = load_sensors(args.sensors) if args.sensors else None
    detector = load_detector(args.detector) if args.detector else None
    data = build(sensors=sensors, detector=detector,
                 source=Path(args.sensors).name if args.sensors else None)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                   encoding="utf-8")
    for r in data["rows"]:
        if r["loss_rate"] in (0.0, 0.1):
            print({k: r[k] for k in ("interval_min", "loss_model", "loss_rate", "packing",
                                     "tpr", "delay_h_median", "fp", "delivered_share")})
    bad = [b for b in data["radio_budget"] if not b["ttn_fair_use_ok"]]
    print("TTN fair-use violations:", [(b["sf"], b["interval_min"], b["packing"],
                                        b["airtime_s_per_day"]) for b in bad])
    print(f"wrote {out}")
    return out


if __name__ == "__main__":
    main()
