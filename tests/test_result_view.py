"""
結果画面の表示用データ整形（lib/result_view.py）のテスト
"""

import os

import numpy as np
import pandas as pd
import pytest

from lib.result_view import (
    WIND_DIRECTIONS,
    aggregate_splits,
    cumulative_gap,
    downsample_profile,
    fmt_hms,
    fmt_pace,
    fmt_signed_ms,
    goal_diff_sec,
    relative_elevation,
    slow_segment_flags,
    split_short_label,
    wind_label_from_degrees,
)

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _synthetic_df(total_km=42.195, pace_sec_km=300.0, gradient=0.0):
    n = int(round(total_km * 1000 / 5))
    km = np.arange(n) * 0.005
    t = np.full(n, pace_sec_km * 0.005)
    return pd.DataFrame({
        "km": km,
        "gradient": np.full(n, gradient),
        "time_sec": t,
        "cumulative_time_sec": np.cumsum(t),
    })


def _real_df(course="domestic"):
    from lib.gpx_handler import GPXHandler
    from lib.pacing_strategy import PacingStrategy
    d = os.path.join(APP_DIR, "data", course)
    gpx = sorted(f for f in os.listdir(d) if f.endswith(".gpx"))[0]
    data = GPXHandler(os.path.join(d, gpx)).to_course_data(smoothing_window_m=130)
    s = PacingStrategy(mass_kg=60, wind_speed_ms=0, wind_dir_degrees=0,
                       target_time_sec=3 * 3600 + 30 * 60, hill_preference=100,
                       pacing_preference="even")
    return s.generate_pace_table(data, interval_meters=5)


class TestFormat:
    def test_fmt_hms(self):
        assert fmt_hms(10708.9) == "2:58:28"
        assert fmt_hms(3600) == "1:00:00"

    def test_fmt_pace(self):
        assert fmt_pace(253.8) == "4:13"
        assert fmt_pace(300) == "5:00"

    def test_fmt_signed(self):
        assert fmt_signed_ms(148) == "+2:28"
        assert fmt_signed_ms(-72) == "−1:12"
        assert fmt_signed_ms(0) == "±0:00"
        assert fmt_signed_ms(3725) == "+1:02:05"


class TestLabels:
    def test_wind_round_trip(self):
        for label, deg in WIND_DIRECTIONS.items():
            assert wind_label_from_degrees(deg) == label

    def test_wind_wraps(self):
        assert wind_label_from_degrees(359) == "北"
        assert wind_label_from_degrees(720 + 90) == "東"

    def test_split_label(self):
        assert split_short_label("negative") == "ネガティブ配分"
        assert split_short_label("unknown") == "イーブン配分"


class TestAggregate:
    def test_5km_bins_cover_full_distance(self):
        df = _synthetic_df()
        s = aggregate_splits(df, 5)
        assert len(s) == 9
        assert s["dist_km"].iloc[-1] == pytest.approx(2.195, abs=0.006)
        assert s["dist_km"].sum() == pytest.approx(42.195, abs=0.006)
        assert s["time_sec"].sum() == pytest.approx(df["time_sec"].sum())
        assert s["pace_sec_km"].tolist() == pytest.approx([300.0] * 9)
        assert s["cumulative_time_sec"].iloc[-1] == pytest.approx(df["cumulative_time_sec"].iloc[-1])

    def test_1km_matches_existing_table_formula(self):
        """既存の1kmラップ表（app.py）の集計式と一致する"""
        df = _real_df()
        s = aggregate_splits(df, 1)
        work = df.copy()
        work["km_bin"] = work["km"].apply(np.floor).astype(int)
        legacy = work.groupby("km_bin").agg({"time_sec": "sum"}).reset_index()
        legacy["pace"] = legacy["time_sec"] / (work.groupby("km_bin").size().to_numpy() * 0.005)
        assert len(s) == len(legacy)
        assert s["pace_sec_km"].to_numpy() == pytest.approx(legacy["pace"].to_numpy())

    def test_elevation_sums(self):
        df = _synthetic_df(total_km=10, gradient=0.01)  # 1% 上り
        s = aggregate_splits(df, 5)
        assert s["elev_up_m"].tolist() == pytest.approx([50.0, 50.0])
        assert s["elev_down_m"].tolist() == pytest.approx([0.0, 0.0])
        assert s["elev_net_m"].sum() == pytest.approx(100.0)

    def test_empty(self):
        assert len(aggregate_splits(pd.DataFrame(), 5)) == 0


class TestElevation:
    def test_relative_starts_at_zero_and_matches_legacy(self):
        df = _real_df()
        rel = relative_elevation(df)
        legacy = [0]
        for g in df["gradient"]:
            legacy.append(legacy[-1] + 5 * g)
        assert rel[0] == 0
        assert rel == pytest.approx(np.array(legacy[:-1]))

    def test_downsample(self):
        df = _synthetic_df(total_km=10, gradient=0.01)
        km, elev = downsample_profile(df, step_km=1.0)
        assert km[0] == 0 and elev[0] == 0
        assert elev[5] == pytest.approx(50.0, abs=0.1)


class TestSlowFlags:
    def test_threshold(self):
        flags = slow_segment_flags([250, 252.9, 253, 260], 250)
        assert flags == [False, False, True, True]

    def test_flat_course_has_no_flags(self):
        flags = slow_segment_flags([299, 300, 301, 302], 300.5)
        assert not any(flags)


class TestGap:
    def test_goal_diff(self):
        assert goal_diff_sec(10708.7, 10560) == 148

    def test_cumulative_gap_sign_and_end(self):
        slow = _synthetic_df(pace_sec_km=300)
        fast = _synthetic_df(pace_sec_km=298)
        km, gap = cumulative_gap(slow, fast, step_km=1.0)
        assert gap[0] == pytest.approx(0, abs=1)
        assert gap[-1] < 0
        assert gap[10] == pytest.approx(-20, abs=1)

    def test_cumulative_gap_with_different_lengths(self):
        a = _synthetic_df(total_km=42.195)
        b = _synthetic_df(total_km=42.0)
        km, gap = cumulative_gap(a, b)
        assert km[-1] <= 42.0
        assert np.all(np.isfinite(gap))
