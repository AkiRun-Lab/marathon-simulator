"""
結果画面のHTMLコンポーネント（v1.8 UI刷新）

すべての関数は「1行のHTML文字列」を返す。st.markdown(unsafe_allow_html=True) は
空行や先頭インデントがあるとHTMLをコードブロックとして表示してしまうため
（v1.6.3の事故）、改行を含めずに連結する。
外部由来の文字列（コース名・CTA文言など）は必ず html.escape を通す。
"""

import html

# --- デザイントークン -------------------------------------------------------
BG = "#0B0F17"
CARD = "#131A24"
CARD_INNER = "#182130"
BORDER = "#1E2836"
TEXT = "#E8EDF3"
TEXT_SUB = "#C9D2DE"
MUTED = "#8B97A8"
ACCENT = "#C8F34A"
COMPARE = "#5BC0DE"
WARN = "#FF9F6B"
BAR_NEUTRAL = "#5A6B82"

FONT_NUM = "'Barlow Semi Condensed', 'Noto Sans JP', sans-serif"
FONT_BODY = "'Noto Sans JP', sans-serif"

_FONTS_URL = (
    "https://fonts.googleapis.com/css2?family=Barlow+Semi+Condensed:wght@500;600;700"
    "&family=Noto+Sans+JP:wght@400;500;700&display=swap"
)


def _j(*parts):
    return "".join(parts)


def _e(text):
    return html.escape(str(text), quote=True)


def global_css():
    """結果画面のスタイル一式（<style> 1ブロック）。"""
    css = _j(
        f"@import url('{_FONTS_URL}');",
        f".mss-card{{background:{CARD};border-radius:16px;padding:24px 28px;margin:12px 0;color:{TEXT};font-family:{FONT_BODY};box-sizing:border-box}}",
        f".mss-num{{font-family:{FONT_NUM};font-variant-numeric:tabular-nums;letter-spacing:0.01em}}",
        f".mss-label{{font-size:12px;color:{MUTED};margin:0;line-height:1.5}}",
        f".mss-h2{{font-size:18px;font-weight:700;margin:0;color:{TEXT}}}",
        f".mss-head{{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;margin-bottom:20px}}",
        f".mss-kicker{{font-size:12px;font-weight:700;letter-spacing:0.12em;color:{MUTED};margin:0 0 4px}}",
        f".mss-course{{font-size:24px;font-weight:700;margin:0;color:{TEXT};line-height:1.3}}",
        ".mss-chips{display:flex;flex-wrap:wrap;gap:8px}",
        f".mss-chip{{padding:6px 12px;border-radius:999px;background:{CARD_INNER};font-size:13px;color:{TEXT_SUB};white-space:nowrap}}",
        f".mss-chip b{{font-family:{FONT_NUM};font-size:15px;font-weight:600;color:{TEXT}}}",
        ".mss-hero{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:24px;align-items:center}",
        f".mss-time{{font-family:{FONT_NUM};font-size:84px;line-height:1;font-weight:700;color:{ACCENT};margin:4px 0 6px;font-variant-numeric:tabular-nums}}",
        f".mss-sub{{font-size:14px;color:{TEXT_SUB};margin:0}}",
        ".mss-sub .mss-num{font-size:18px;font-weight:600}",
        ".mss-metrics{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px 24px}",
        f".mss-metric-v{{font-family:{FONT_NUM};font-size:34px;font-weight:600;line-height:1.15;color:{TEXT};margin:0;font-variant-numeric:tabular-nums}}",
        f".mss-metric-v small{{font-size:16px;color:{MUTED};font-weight:500}}",
        f".mss-note{{font-size:11px;color:{MUTED};margin:2px 0 0;line-height:1.4}}",
        f".mss-cta-row{{display:flex;flex-wrap:wrap;gap:12px 20px;align-items:center;justify-content:space-between;margin-top:22px;padding-top:18px;border-top:1px solid {BORDER}}}",
        f".mss-cta-text{{margin:0;font-size:13px;color:{TEXT_SUB};flex:1 1 280px}}",
        f"a.mss-btn,a.mss-btn:visited{{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 22px;border-radius:999px;background:{ACCENT};color:{BG} !important;font-weight:700;font-size:14px;text-decoration:none !important;white-space:nowrap}}",
        f"a.mss-btn:hover{{background:#E2FF8A;color:{BG} !important}}",
        f"a.mss-btn-ghost,a.mss-btn-ghost:visited{{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 22px;border-radius:999px;border:1px solid #33415A;color:{TEXT} !important;font-weight:700;font-size:14px;text-decoration:none !important;white-space:nowrap}}",
        f"a.mss-btn-ghost:hover{{border-color:{ACCENT};color:{ACCENT} !important}}",
        ".mss-row{display:flex;flex-wrap:wrap;gap:16px 24px;align-items:center;justify-content:space-between}",
        ".mss-row-text{flex:1 1 360px;display:flex;flex-direction:column;gap:4px}",
        f".mss-row-text .t{{font-size:17px;font-weight:700;color:{TEXT};margin:0}}",
        f".mss-row-text .d{{font-size:13px;color:{TEXT_SUB};margin:0;line-height:1.6}}",
        # スプリット表
        ".mss-tbl-wrap{overflow-x:auto}",
        ".mss-tbl{min-width:620px;display:flex;flex-direction:column}",
        f".mss-tr{{display:grid;grid-template-columns:104px 64px minmax(80px,1fr) 72px 64px 84px;gap:14px;align-items:center;padding:9px 0;border-bottom:1px solid #1A2230;font-family:{FONT_NUM};font-variant-numeric:tabular-nums}}",
        f".mss-th{{font-family:{FONT_BODY};font-size:12px;color:{MUTED};padding:6px 0;border-bottom:1px solid {BORDER}}}",
        f".mss-td-seg{{font-size:15px;color:{TEXT_SUB}}}",
        f".mss-td-pace{{font-size:18px;font-weight:600;color:{TEXT}}}",
        f".mss-td-r{{font-size:15px;text-align:right;color:{TEXT_SUB}}}",
        f".mss-td-m{{font-size:15px;text-align:right;color:{MUTED}}}",
        f".mss-bar{{height:10px;border-radius:5px;background:{BORDER}}}",
        ".mss-bar > div{height:10px;border-radius:5px}",
        # Streamlit 要素のカード化（st.container(key=...) が付与するクラス）
        f".st-key-mss-chart-card,.st-key-mss-splits-card,.st-key-mss-map-card{{background:{CARD};border-radius:16px;padding:22px 26px 14px;box-sizing:border-box}}",
        # 5km/1km 切替（st.radio をピル型に）
        ".st-key-split_unit [role=radiogroup]{display:inline-flex;gap:4px;padding:3px;background:#0B0F17;border-radius:999px;float:right}",
        ".st-key-split_unit label[data-baseweb=radio]{margin:0;padding:0 16px;min-height:36px;border-radius:999px;cursor:pointer;align-items:center}",
        ".st-key-split_unit label[data-baseweb=radio] > div:first-of-type{display:none}",
        f".st-key-split_unit label[data-baseweb=radio]:has(input:checked){{background:#263142}}",
        f".st-key-split_unit label[data-baseweb=radio] p{{font-size:13px;font-weight:500;color:{MUTED}}}",
        f".st-key-split_unit label[data-baseweb=radio]:has(input:checked) p{{color:{TEXT}}}",
        # 地図の出典表記（© OpenStreetMap / CARTO）は地図の下にはみ出すため、カード内に収める余白を取る
        ".st-key-mss-map-card{padding-bottom:44px !important;position:relative}",
        ".st-key-mss-map-card .maplibregl-ctrl-attrib{font-size:11px}",
        # スマホではコース図を横スクロールにして、区間ペースのラベルが重ならない幅を確保
        ".st-key-mss-chart-card{overflow-x:auto}",
        ".st-key-mss-chart-card [data-testid=stElementContainer]:has([data-testid=stPlotlyChart]){min-width:660px}",
        "@media (max-width:768px){",
        ".mss-card{padding:18px 16px;border-radius:14px}",
        ".mss-hero{grid-template-columns:1fr;gap:18px}",
        ".mss-time{font-size:60px}",
        ".mss-metric-v{font-size:28px}",
        ".mss-course{font-size:20px}",
        ".st-key-mss-chart-card,.st-key-mss-splits-card,.st-key-mss-map-card{padding:16px 12px 10px}",
        ".mss-tbl{min-width:0}",
        ".mss-tr{grid-template-columns:76px 46px minmax(24px,1fr) 46px 66px;gap:8px}",
        ".mss-col-lap{display:none}",
        ".mss-td-seg,.mss-td-r,.mss-td-m{font-size:14px}",
        ".mss-td-pace{font-size:16px}",
        "a.mss-btn,a.mss-btn-ghost{white-space:normal;text-align:center;max-width:100%;padding:10px 18px;line-height:1.4}",
        "}",
    )
    return f"<style>{css}</style>"


def section_head_html(title, note=""):
    note_html = f'<div class="mss-label">{_e(note)}</div>' if note else ""
    return f'<div class="mss-head" style="margin-bottom:8px"><div class="mss-h2" role="heading" aria-level="3">{_e(title)}</div>{note_html}</div>'


def hero_card_html(*, course_name, chips, time_str, goal_diff_str, goal_diff_sec,
                   difficulty_str, avg_pace_str, flat_pace_str, gain_m, mean_elev_m,
                   cta_url, cta_label, cta_caption=""):
    """予想タイムのヒーローカード（条件チップ・4指標・CTA①一体型）。

    chips: [(ラベル, 値, 後置テキスト), ...]
    """
    chip_html = "".join(
        f'<span class="mss-chip">{(_e(label) + " ") if label else ""}<b>{_e(value)}</b>{(" " + _e(suffix)) if suffix else ""}</span>'
        for label, value, suffix in chips
    )
    if goal_diff_sec > 0:
        diff_color = WARN
    elif goal_diff_sec < 0:
        diff_color = COMPARE
    else:
        diff_color = MUTED

    def metric(label, value, unit="", note=""):
        unit_html = f"<small> {_e(unit)}</small>" if unit else ""
        note_html = f'<div class="mss-note">{_e(note)}</div>' if note else ""
        return _j('<div>', f'<div class="mss-label">{_e(label)}</div>',
                  f'<div class="mss-metric-v">{_e(value)}{unit_html}</div>', note_html, '</div>')

    caption_html = f'<div class="mss-cta-text">{_e(cta_caption)}</div>' if cta_caption else '<div class="mss-cta-text">この条件のレースに合わせた装備をチェック</div>'
    return _j(
        '<div class="mss-card">',
        '<div class="mss-head">',
        '<div>',
        '<div class="mss-kicker">シミュレーション結果</div>',
        f'<div class="mss-course">{_e(course_name)}</div>',
        '</div>',
        f'<div class="mss-chips">{chip_html}</div>',
        '</div>',
        '<div class="mss-hero">',
        '<div>',
        '<div class="mss-label" style="font-size:13px">予想タイム</div>',
        f'<div class="mss-time">{_e(time_str)}</div>',
        f'<div class="mss-sub">目標より <span class="mss-num" style="color:{diff_color}">{_e(goal_diff_str)}</span>',
        f'（コース難易度 <span class="mss-num">{_e(difficulty_str)}</span>）</div>',
        '<div class="mss-note">コース難易度＝シミュレーション結果 ÷ 目標タイム（気象・標高の影響込み）</div>',
        '</div>',
        '<div class="mss-metrics">',
        metric("平均ペース", avg_pace_str, "/km"),
        metric("平地相当ペース（体感）", flat_pace_str, "/km", "このペース感覚を維持してください"),
        metric("獲得標高", f"{int(gain_m)}", "m"),
        metric("平均標高", f"{int(mean_elev_m)}", "m", "コース平均海抜"),
        '</div>',
        '</div>',
        '<div class="mss-cta-row">',
        caption_html,
        f'<a class="mss-btn" href="{_e(cta_url)}" target="_blank" rel="noopener noreferrer sponsored">{_e(cta_label)}</a>',
        '</div>',
        '</div>',
    )


def shoe_finder_card_html(url):
    return _j(
        '<div class="mss-card"><div class="mss-row">',
        '<div class="mss-row-text">',
        '<div class="t">あなたの練習ペースに合うシューズは？</div>',
        '<div class="d">VDOTから練習ペース帯を算出し、レース用・スピード練用・デイリー用のおすすめを診断します。</div>',
        '</div>',
        f'<a class="mss-btn-ghost" href="{_e(url)}" target="_blank" rel="noopener noreferrer">シューズ診断を開く ›</a>',
        '</div></div>',
    )


def splits_table_html(rows):
    """スプリット表。

    rows: [{seg, pace, bar_pct, slow, lap, elev, split}, ...]
    """
    head = _j(
        '<div class="mss-tr mss-th">',
        '<span>区間</span><span>ペース</span><span></span>',
        '<span class="mss-col-lap" style="text-align:right">区間タイム</span>',
        '<span style="text-align:right">標高差</span>',
        '<span style="text-align:right">通過</span>',
        '</div>',
    )
    body = []
    for r in rows:
        color = ACCENT if r["slow"] else BAR_NEUTRAL
        pace_color = ACCENT if r["slow"] else TEXT
        body.append(_j(
            '<div class="mss-tr">',
            f'<span class="mss-td-seg">{_e(r["seg"])}</span>',
            f'<span class="mss-td-pace" style="color:{pace_color}">{_e(r["pace"])}</span>',
            f'<div class="mss-bar"><div style="width:{float(r["bar_pct"]):.1f}%;background:{color}"></div></div>',
            f'<span class="mss-td-r mss-col-lap">{_e(r["lap"])}</span>',
            f'<span class="mss-td-m">{_e(r["elev"])}</span>',
            f'<span class="mss-td-r">{_e(r["split"])}</span>',
            '</div>',
        ))
    return _j('<div class="mss-tbl-wrap"><div class="mss-tbl">', head, "".join(body), '</div></div>')


def gadget_cta_html(url):
    """CTA②（ラップ表の下・ガジェットリスト固定）。"""
    return _j(
        '<div class="mss-card"><div class="mss-row">',
        '<div class="mss-row-text">',
        '<div class="t">ラップ表をメモしたら、次はペースを守る道具</div>',
        '<div class="d">1kmごとのラップを本番で刻むには、GPSウォッチと使い慣れたギアが支えになります</div>',
        '</div>',
        f'<a class="mss-btn" href="{_e(url)}" target="_blank" rel="noopener noreferrer sponsored">⌚ ランニングギア・ガジェット一覧（Amazon）</a>',
        '</div></div>',
    )
