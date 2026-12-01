"""
結果画面のPlotlyチャート（v1.8 UI刷新）

st.plotly_chart(..., theme=None) で使う前提。Streamlitテーマに配色を上書きさせない。
"""

import numpy as np
import plotly.graph_objects as go

from lib.result_view import downsample_profile, fmt_pace
from lib.ui_components import ACCENT, CARD, MUTED, TEXT, TEXT_SUB

CRUISE_FILL = "#2A3547"
FONT_FAMILY = "Barlow Semi Condensed, Noto Sans JP, sans-serif"

# 平坦コースで数mの起伏がノイズのように誇張されないよう、縦軸の最小レンジ（m）
MIN_ELEV_SPAN_M = 20.0


def course_pace_figure(df, splits, slow_flags, accent=ACCENT, step_km=0.1):
    """コース起伏を区間ごとに塗り分け、区間ペースを書き込んだ図。

    df: generate_pace_table の出力（5m刻み）
    splits: aggregate_splits(df, 5) の出力
    slow_flags: 区間ごとの「ペースが落ちる」判定（splits と同じ長さ）
    """
    km, elev = downsample_profile(df, step_km=step_km)
    e_min, e_max = float(np.min(elev)), float(np.max(elev))
    span = max(e_max - e_min, MIN_ELEV_SPAN_M)
    mid = (e_min + e_max) / 2.0
    lo = mid - span / 2.0
    hi = mid + span / 2.0
    base = lo - span * 0.25          # 塗りつぶしの底
    top = hi + span * 0.55           # ペースラベル用の余白

    fig = go.Figure()
    annotations = []
    total_km = float(splits["end_km"].iloc[-1]) if len(splits) else float(km[-1])

    for i, row in splits.reset_index(drop=True).iterrows():
        s, e = float(row["start_km"]), min(float(row["end_km"]), total_km)
        inner = km[(km > s) & (km < e)]
        xs = np.concatenate(([s], inner, [e]))
        ys = np.interp(xs, km, elev)
        slow = bool(slow_flags[i]) if i < len(slow_flags) else False
        color = accent if slow else CRUISE_FILL
        pace = fmt_pace(row["pace_sec_km"])
        up = int(round(row["elev_up_m"]))
        down = int(round(-row["elev_down_m"]))
        hover = (f"{s:g}–{e:.3g}km<br>ペース {pace}/km<br>"
                 f"上り +{up}m ／ 下り −{down}m")
        fig.add_trace(go.Scatter(
            x=np.concatenate((xs, [e, s])),
            y=np.concatenate((ys, [base, base])),
            fill="toself", fillcolor=color, mode="lines",
            line=dict(color=CARD, width=1.5),
            hoverinfo="text", text=hover, hoveron="fills",
            showlegend=False,
        ))
        label_y = float(np.max(ys)) + span * 0.10
        annotations.append(dict(
            x=(s + e) / 2.0, y=label_y, xref="x", yref="y",
            text=f"<b>{pace}</b>", showarrow=False, yanchor="bottom",
            font=dict(family=FONT_FAMILY, size=17, color=accent if slow else TEXT),
        ))
        if slow and up > 0:
            annotations.append(dict(
                x=(s + e) / 2.0, y=label_y + span * 0.22, xref="x", yref="y",
                text=f"上り +{up}m", showarrow=False, yanchor="bottom",
                font=dict(family=FONT_FAMILY, size=12, color=TEXT_SUB),
            ))

    tick_vals = list(range(0, int(total_km) + 1, 5))
    fig.update_layout(
        paper_bgcolor=CARD, plot_bgcolor=CARD,
        margin=dict(l=8, r=8, t=8, b=28), height=340,
        font=dict(family=FONT_FAMILY, color=MUTED, size=13),
        annotations=annotations,
        hoverlabel=dict(bgcolor="#0B0F17", bordercolor="#33415A",
                        font=dict(family=FONT_FAMILY, color=TEXT)),
        xaxis=dict(range=[0, total_km], tickvals=tick_vals,
                   ticktext=[f"{v}" for v in tick_vals[:-1]] + [f"{tick_vals[-1]} km"],
                   showgrid=False, zeroline=False, fixedrange=True),
        yaxis=dict(range=[base, top], visible=False, fixedrange=True),
        dragmode=False,
    )
    return fig


def legend_html(accent=ACCENT):
    return (
        '<div style="display:flex;gap:16px;font-size:13px;color:#C9D2DE;flex-wrap:wrap">'
        f'<span style="display:flex;gap:6px;align-items:center"><span style="width:12px;height:12px;border-radius:3px;background:{CRUISE_FILL}"></span>巡航区間</span>'
        f'<span style="display:flex;gap:6px;align-items:center"><span style="width:12px;height:12px;border-radius:3px;background:{accent}"></span>ペースが落ちる区間（平均より3秒/km以上遅い）</span>'
        '</div>'
    )
