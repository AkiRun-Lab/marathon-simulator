"""
結果画面・コース比較の表示用データ整形（純粋関数）

計算ロジック（PacingStrategy）の出力 DataFrame を受け取り、
UIが描画に使う集計値・ラベル・書式済み文字列を作ります。
ここでは値を新しく推定しません。すべて既存の出力列（km / gradient /
time_sec / cumulative_time_sec）から決定的に導きます。
"""

import numpy as np
import pandas as pd

# ペース表の刻み（generate_pace_table(interval_meters=5) と一致させる）
INTERVAL_M = 5

# 風向き（風が吹いてくる方角）→ 度
WIND_DIRECTIONS = {
    "北": 0, "北北東": 22.5, "北東": 45, "東北東": 67.5,
    "東": 90, "東南東": 112.5, "南東": 135, "南南東": 157.5,
    "南": 180, "南南西": 202.5, "南西": 225, "西南西": 247.5,
    "西": 270, "西北西": 292.5, "北西": 315, "北北西": 337.5,
}

# スプリット配分の表示ラベル → 内部値
SPLIT_OPTIONS = {
    "イーブン (一定)": "even",
    "ポジティブ (前半貯金)": "positive",
    "ネガティブ (後半追い上げ)": "negative",
}

# 条件チップ用の短いラベル
SPLIT_SHORT_LABELS = {
    "even": "イーブン配分",
    "positive": "ポジティブ配分",
    "negative": "ネガティブ配分",
}

# 「ペースが落ちる区間」とみなす、平均ペースからの遅れ（秒/km）の最小値。
# 平坦コースで数秒以内の微差まで強調しないための下限。
SLOW_SEGMENT_THRESHOLD_SEC = 3.0


# ---------------------------------------------------------------------------
# ラベル
# ---------------------------------------------------------------------------

def wind_label_from_degrees(deg):
    """度 → 風向きラベル（最も近い16方位）。"""
    deg = float(deg) % 360
    best = min(WIND_DIRECTIONS.items(),
               key=lambda kv: min(abs(kv[1] - deg), 360 - abs(kv[1] - deg)))
    return best[0]


def split_short_label(pacing_pref):
    return SPLIT_SHORT_LABELS.get(pacing_pref, "イーブン配分")


# ---------------------------------------------------------------------------
# 書式
# ---------------------------------------------------------------------------

def fmt_hms(sec):
    """秒 → h:mm:ss（切り捨て。既存の予想タイム表示と同じ丸め）。"""
    sec = int(sec)
    return f"{sec // 3600}:{(sec % 3600) // 60:02d}:{sec % 60:02d}"


def fmt_pace(sec_per_km):
    """秒/km → m:ss（切り捨て）。"""
    sec = int(sec_per_km)
    return f"{sec // 60}:{sec % 60:02d}"


def fmt_signed_ms(sec):
    """秒差 → +m:ss / −m:ss / ±0:00。h を超える場合は +h:mm:ss。"""
    sec = int(round(sec))
    if sec == 0:
        return "±0:00"
    sign = "+" if sec > 0 else "−"
    a = abs(sec)
    if a >= 3600:
        return f"{sign}{a // 3600}:{(a % 3600) // 60:02d}:{a % 60:02d}"
    return f"{sign}{a // 60}:{a % 60:02d}"


# ---------------------------------------------------------------------------
# 集計
# ---------------------------------------------------------------------------

def relative_elevation(df, interval_m=INTERVAL_M):
    """各行の始点における相対標高（m、始点=0）。

    既存チャートと同じ定義：行 i の標高 = 行 0..i-1 の (interval_m × gradient) の累積和。
    """
    rise = df["gradient"].to_numpy(dtype=float) * interval_m
    return np.concatenate(([0.0], np.cumsum(rise)[:-1]))


def aggregate_splits(df, bin_km, interval_m=INTERVAL_M):
    """bin_km ごとの区間集計。

    戻り値の列：
      idx, start_km, end_km, dist_km, time_sec, pace_sec_km,
      cumulative_time_sec, elev_up_m, elev_down_m, elev_net_m
    最終区間は実距離（例：5km刻みなら 40〜42.195km）。
    """
    if df is None or len(df) == 0:
        return pd.DataFrame(columns=[
            "idx", "start_km", "end_km", "dist_km", "time_sec", "pace_sec_km",
            "cumulative_time_sec", "elev_up_m", "elev_down_m", "elev_net_m",
        ])
    seg_km = interval_m / 1000.0
    work = pd.DataFrame({
        "bin": np.floor(df["km"].to_numpy(dtype=float) / bin_km + 1e-9).astype(int),
        "time_sec": df["time_sec"].to_numpy(dtype=float),
        "cum": df["cumulative_time_sec"].to_numpy(dtype=float),
        "rise": df["gradient"].to_numpy(dtype=float) * interval_m,
    })
    work["up"] = work["rise"].clip(lower=0)
    work["down"] = work["rise"].clip(upper=0)
    g = work.groupby("bin", sort=True)
    out = pd.DataFrame({
        "idx": g.size().index.to_numpy(),
        "n": g.size().to_numpy(),
        "time_sec": g["time_sec"].sum().to_numpy(),
        "cumulative_time_sec": g["cum"].max().to_numpy(),
        "elev_up_m": g["up"].sum().to_numpy(),
        "elev_down_m": g["down"].sum().to_numpy(),
        "elev_net_m": g["rise"].sum().to_numpy(),
    })
    out["dist_km"] = out["n"] * seg_km
    out["start_km"] = out["idx"] * float(bin_km)
    out["end_km"] = out["start_km"] + out["dist_km"]
    out["pace_sec_km"] = out["time_sec"] / out["dist_km"]
    return out.drop(columns=["n"]).reset_index(drop=True)


def slow_segment_flags(pace_sec_km, avg_pace_sec_km,
                       threshold_sec=SLOW_SEGMENT_THRESHOLD_SEC):
    """平均ペースより threshold_sec 以上遅い区間を True にする。"""
    return [float(p) - float(avg_pace_sec_km) >= threshold_sec for p in pace_sec_km]


def goal_diff_sec(total_sec, base_time_sec):
    """予想タイム − 目標タイム（秒）。正なら目標より遅い。"""
    return int(total_sec) - int(base_time_sec)


def cumulative_gap(curr_df, comp_df, step_km=0.1):
    """距離ごとの累積タイム差（比較コース − 現在コース、秒）。

    2コースの行数が一致する前提は置かず、km 軸で線形補間する。
    負の値は比較コースの方が速いことを意味する。
    戻り値：(km 配列, 差の配列)
    """
    c_km = curr_df["km"].to_numpy(dtype=float)
    c_cum = curr_df["cumulative_time_sec"].to_numpy(dtype=float)
    p_km = comp_df["km"].to_numpy(dtype=float)
    p_cum = comp_df["cumulative_time_sec"].to_numpy(dtype=float)
    end = min(c_km.max(), p_km.max())
    grid = np.arange(0.0, end + 1e-9, step_km)
    gap = np.interp(grid, p_km, p_cum) - np.interp(grid, c_km, c_cum)
    return grid, gap


def downsample_profile(df, step_km=0.1, interval_m=INTERVAL_M):
    """グラフ用の相対標高プロファイル（step_km 間隔に間引く）。"""
    km = df["km"].to_numpy(dtype=float)
    elev = relative_elevation(df, interval_m)
    grid = np.arange(0.0, km.max() + 1e-9, step_km)
    return grid, np.interp(grid, km, elev)


def _fmt_km(v):
    return f"{int(round(v))}" if abs(v - round(v)) < 0.01 else f"{v:.1f}"


def _fmt_lap(sec):
    sec = int(sec)
    if sec >= 3600:
        return fmt_hms(sec)
    return f"{sec // 60}:{sec % 60:02d}"


def _fmt_elev(m):
    m = int(round(m))
    if m == 0:
        return "±0m"
    return f"+{m}m" if m > 0 else f"−{abs(m)}m"


def build_split_rows(splits, slow_flags, min_bar_pct=60.0, min_range_sec=30.0):
    """スプリット表の行データ（表示用文字列とバー幅%）を作る。

    バー幅は速い区間ほど長い：最速=100%。ペース差が min_range_sec（秒/km）に
    達したとき最遅が min_bar_pct% になる尺度で、平坦コースの数秒差を誇張しない。
    """
    if len(splits) == 0:
        return []
    paces = splits["pace_sec_km"].to_numpy(dtype=float)
    fastest, slowest = paces.min(), paces.max()
    rows = []
    for i, r in splits.reset_index(drop=True).iterrows():
        scale = max(slowest - fastest, min_range_sec)
        pct = 100.0 - (r["pace_sec_km"] - fastest) / scale * (100.0 - min_bar_pct)
        rows.append({
            "seg": f"{_fmt_km(r['start_km'])}–{_fmt_km(r['end_km'])} km",
            "pace": fmt_pace(r["pace_sec_km"]),
            "bar_pct": pct,
            "slow": bool(slow_flags[i]) if i < len(slow_flags) else False,
            "lap": _fmt_lap(r["time_sec"]),
            "elev": _fmt_elev(r["elev_net_m"]),
            "split": fmt_hms(r["cumulative_time_sec"]),
        })
    return rows
