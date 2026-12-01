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
        f"a.mss-btn-alt,a.mss-btn-alt:visited{{display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:44px;padding:0 22px;border-radius:999px;background:{COMPARE};color:{BG} !important;font-weight:700;font-size:14px;text-decoration:none !important;white-space:nowrap}}",
        f"a.mss-btn-alt:hover{{background:#8AD6EC;color:{BG} !important}}",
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
        f".st-key-mss-chart-card,.st-key-mss-splits-card,.st-key-mss-map-card,.st-key-mss-chart-card-elev,.st-key-mss-chart-card-gap{{background:{CARD};border-radius:16px;padding:22px 26px 14px;box-sizing:border-box}}",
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
        ".st-key-mss-chart-card,.st-key-mss-splits-card,.st-key-mss-map-card,.st-key-mss-chart-card-elev,.st-key-mss-chart-card-gap{padding:16px 12px 10px}",
        ".mss-tbl{min-width:0}",
        ".mss-tr{grid-template-columns:76px 46px minmax(24px,1fr) 46px 66px;gap:8px}",
        ".mss-col-lap{display:none}",
        ".mss-td-seg,.mss-td-r,.mss-td-m{font-size:14px}",
        ".mss-td-pace{font-size:16px}",
        "a.mss-btn,a.mss-btn-ghost,a.mss-btn-alt{white-space:normal;text-align:center;max-width:100%;padding:10px 18px;line-height:1.4}",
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
    """シューマッチング診断（AkiRun内蔵ツール・アフィリエイトではない）への誘導カード。"""
    return _j(
        f'<div class="mss-card" style="border:1px solid #2B5B6E"><div class="mss-row">',
        '<div class="mss-row-text">',
        f'<div style="font-size:12px;font-weight:700;letter-spacing:0.08em;color:{COMPARE}">無料ツール ／ シューマッチング診断</div>',
        '<div class="t">あなたの練習ペースに合うシューズは？</div>',
        '<div class="d">VDOTから練習ペース帯を算出し、レース用・スピード練用・デイリー用のおすすめを診断します。</div>',
        '</div>',
        f'<a class="mss-btn-alt" href="{_e(url)}" target="_blank" rel="noopener noreferrer">シューズ診断を開く ›</a>',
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


# ---------------------------------------------------------------------------
# 入力画面（v1.8 Phase 2）
# ---------------------------------------------------------------------------

def _svg_data_uri(svg):
    from urllib.parse import quote
    return "data:image/svg+xml," + quote(svg)


def _split_icon(points, color):
    return _svg_data_uri(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 40" width="120" height="40">'
        '<line x1="0" y1="36" x2="120" y2="36" stroke="#263142" stroke-width="1"/>'
        f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="3" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>'
    )


_SPLIT_ICON_POINTS = ["4,20 116,20", "4,8 60,18 116,32", "4,32 60,22 116,8"]


def input_css():
    """入力画面のスタイル（<style> 1ブロック）。global_css と併用する。"""
    icon_rules = []
    for i, pts in enumerate(_SPLIT_ICON_POINTS, start=1):
        off = _split_icon(pts, "#5A6578")
        on = _split_icon(pts, ACCENT)
        icon_rules.append(
            f'.st-key-split_choice label[data-baseweb=radio]:nth-of-type({i})::before{{background-image:url("{off}")}}'
        )
        icon_rules.append(
            f'.st-key-split_choice label[data-baseweb=radio]:nth-of-type({i}):has(input:checked)::before{{background-image:url("{on}")}}'
        )
    css = _j(
        # タイトル
        ".mss-title{text-align:center;margin:8px 0 20px}",
        f".mss-title .k{{font-size:12px;font-weight:700;letter-spacing:0.14em;color:{MUTED}}}",
        f".mss-title .h{{font-size:34px;font-weight:700;color:{TEXT};line-height:1.3;margin:4px 0}}",
        f".mss-title .s{{font-size:14px;color:{TEXT_SUB}}}",
        f".mss-title .v{{font-family:{FONT_NUM};font-size:12px;color:{MUTED};margin-top:4px}}",
        # ステップカード・入力フィールドのカード
        f'[class*="st-key-mss-step-"]{{background:{CARD};border-radius:16px;padding:22px 26px;box-sizing:border-box;margin-bottom:4px}}',
        f'[class*="st-key-mss-field-"]{{background:{CARD_INNER};border-radius:12px;padding:14px 18px 14px;box-sizing:border-box;min-height:132px}}',
        '.st-key-mss-field-hill{min-height:0}',
        # Streamlitはmarkdownの末尾に margin-bottom:-1rem を付ける（<p>の余白を打ち消す前提）。
        # 自前の<div>だけのmarkdownでは下の要素と重なり、カード下端の注記が切れるので打ち消す
        '[class*="st-key-mss-field-"] [data-testid=stMarkdownContainer]{margin-bottom:0 !important}',
        ".mss-step{display:flex;align-items:center;gap:12px;margin-bottom:6px}",
        f".mss-step .n{{display:inline-flex;align-items:center;justify-content:center;width:32px;height:32px;border-radius:50%;background:{ACCENT};color:{BG};font-family:{FONT_NUM};font-size:18px;font-weight:700}}",
        f".mss-step .t{{font-size:18px;font-weight:700;color:{TEXT}}}",
        ".mss-fh{display:flex;justify-content:space-between;align-items:baseline;gap:8px}",
        f".mss-fh .l{{font-size:14px;font-weight:500;color:{TEXT}}}",
        f".mss-fh .v{{font-family:{FONT_NUM};font-size:30px;font-weight:700;color:{TEXT};font-variant-numeric:tabular-nums}}",
        f".mss-fh .v small{{font-size:15px;color:{MUTED};font-weight:500}}",
        f".mss-fh .tag{{font-size:13px;color:{ACCENT};margin-right:8px}}",
        f".mss-fnote{{font-size:12px;color:{MUTED};margin:0 0 4px;line-height:1.5}}",
        f".mss-flabel{{font-size:13px;color:{MUTED};margin:0 0 6px}}",
        ".mss-eq{display:flex;flex-direction:column;gap:2px;padding-top:6px}",
        f".mss-eq .v{{font-family:{FONT_NUM};font-size:26px;font-weight:600;color:{ACCENT}}}",
        f".mss-eq .err{{font-size:13px;color:{WARN}}}",
        # コースのプレビュー
        f".mss-preview{{display:flex;gap:18px;align-items:center;background:{CARD_INNER};border-radius:12px;padding:14px 18px;min-height:52px}}",
        ".mss-preview svg{flex:1 1 140px;min-width:0;height:56px}",
        ".mss-preview .stats{display:flex;gap:18px}",
        f".mss-preview .stats .v{{font-family:{FONT_NUM};font-size:24px;font-weight:600;color:{TEXT}}}",
        f".mss-preview .stats .v small{{font-size:13px;color:{MUTED}}}",
        # カード上の入力欄は背景を一段暗くして輪郭を出す（テーマの二次背景がカード色と同じため）
        '[class*="st-key-mss-step-"] [data-baseweb=input],[class*="st-key-mss-step-"] [data-baseweb=select] > div{background:#0B0F17 !important;border:1px solid #263142 !important;border-radius:12px}',
        '[class*="st-key-mss-step-"] [data-baseweb=input] input,[class*="st-key-mss-step-"] [data-baseweb=base-input]{background:transparent !important}',
        # 目標タイム・VDOTの大きい入力欄
        ".st-key-target_time [data-baseweb=input],.st-key-vdot_input [data-baseweb=input]{height:60px;border-radius:12px}",
        f".st-key-target_time input,.st-key-vdot_input input{{font-family:{FONT_NUM} !important;font-size:36px !important;font-weight:700 !important}}",
        # ピル型ラジオ（設定方法・区間単位）
        ".st-key-target_mode [role=radiogroup]{display:inline-flex;gap:4px;padding:4px;background:#0B0F17;border-radius:999px}",
        ".st-key-target_mode label[data-baseweb=radio]{margin:0;padding:0 18px;min-height:44px;border-radius:999px;cursor:pointer;align-items:center}",
        ".st-key-target_mode label[data-baseweb=radio] > div:first-of-type{display:none}",
        ".st-key-target_mode label[data-baseweb=radio]:has(input:checked){background:#263142}",
        f".st-key-target_mode label[data-baseweb=radio] p{{font-size:14px;font-weight:500;color:{MUTED}}}",
        f".st-key-target_mode label[data-baseweb=radio]:has(input:checked) p{{color:{TEXT}}}",
        # ペース配分のカード型ラジオ
        ".st-key-split_choice,.st-key-split_choice [data-testid=stRadio],.st-key-split_choice [data-testid=stRadio] > div{width:100% !important;max-width:100% !important}",
        ".st-key-split_choice [role=radiogroup]{display:grid !important;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;width:100%}",
        f".st-key-split_choice label[data-baseweb=radio]{{margin:0;display:flex;flex-direction:column;align-items:flex-start;gap:6px;padding:14px 16px;border-radius:12px;background:{CARD_INNER};border:2px solid transparent;cursor:pointer}}",
        f".st-key-split_choice label[data-baseweb=radio]:has(input:checked){{border-color:{ACCENT};background:#1C2636}}",
        ".st-key-split_choice label[data-baseweb=radio] > div:first-of-type{display:none}",
        ".st-key-split_choice label[data-baseweb=radio]::before{content:'';display:block;width:120px;height:40px;background-repeat:no-repeat}",
        f".st-key-split_choice label[data-baseweb=radio] p{{font-size:15px;font-weight:700;color:{TEXT}}}",
        "".join(icon_rules),
        # スライダーのつまみ上の数値は見出し側に大きく出すので隠す
        '[class*="st-key-mss-field-"] [data-testid=stSliderThumbValue]{display:none}',
        '[class*="st-key-mss-field-"] [data-testid=stSliderTickBarMin],[class*="st-key-mss-field-"] [data-testid=stSliderTickBarMax]{font-family:' + FONT_NUM + '}',
        # コース比較の「比較する」ボタン
        f".st-key-compare_btn button{{min-height:42px;border-radius:12px;background:{TEXT};border:0}}",
        f".st-key-compare_btn button p{{font-weight:700;color:{BG}}}",
        ".st-key-compare_btn button:hover{background:#FFFFFF;border:0}",
        # 実行ボタン
        f".st-key-run_sim button{{min-height:60px;border-radius:16px;background:{ACCENT};border:0;color:{BG}}}",
        f".st-key-run_sim button p{{font-size:18px;font-weight:700;color:{BG}}}",
        ".st-key-run_sim button:hover{background:#E2FF8A;border:0}",
        f".st-key-run_sim button:hover p{{color:{BG}}}",
        "@media (max-width:768px){",
        '[class*="st-key-mss-step-"]{padding:16px 14px}',
        '[class*="st-key-mss-field-"]{min-height:0}',
        ".mss-preview{margin-bottom:8px}",
        ".mss-title .h{font-size:24px}",
        "}",
    )
    return f"<style>{css}</style>"


def title_html(version):
    return _j(
        '<div class="mss-title">',
        '<div class="k">MARATHON PACE CALCULATOR</div>',
        '<div class="h" role="heading" aria-level="1">マラソンペース計算ツール</div>',
        '<div class="s">走力・コース・天気・作戦の3ステップで、当日の予想タイムと区間ペースを計算します</div>',
        f'<div class="v">v{_e(version)}</div>',
        '</div>',
    )


def step_header_html(number, title):
    return (f'<div class="mss-step"><span class="n">{int(number)}</span>'
            f'<span class="t" role="heading" aria-level="2">{_e(title)}</span></div>')


def field_header_html(label, value, unit="", tag=""):
    unit_html = f"<small> {_e(unit)}</small>" if unit else ""
    tag_html = f'<span class="tag">{_e(tag)}</span>' if tag else ""
    return (f'<div class="mss-fh"><span class="l">{_e(label)}</span>'
            f'<span>{tag_html}<span class="v">{_e(value)}{unit_html}</span></span></div>')


def field_note_html(text, color=None):
    style = f' style="color:{color}"' if color else ""
    return f'<div class="mss-fnote"{style}>{_e(text)}</div>'


def equivalent_html(label, value=None, error=None):
    body = f'<span class="v">{_e(value)}</span>' if error is None else f'<span class="err">{_e(error)}</span>'
    return f'<div class="mss-eq"><span class="mss-label">{_e(label)}</span>{body}</div>'


def compass_html(deg, accent=ACCENT):
    """風向きコンパス。deg＝風が吹いてくる方角。矢印は風の流れ（吹いていく向き）を示す。"""
    return _j(
        f'<svg viewBox="0 0 120 120" width="104" height="104" role="img" aria-label="風向きのコンパス（{int(deg)}度から吹く風）">',
        '<circle cx="60" cy="60" r="52" fill="#0B0F17" stroke="#263142" stroke-width="2"/>',
        f'<g font-family="Noto Sans JP, sans-serif" font-size="12" font-weight="700" fill="{MUTED}" text-anchor="middle">',
        '<text x="60" y="20">北</text><text x="104" y="64">東</text><text x="60" y="110">南</text><text x="16" y="64">西</text></g>',
        f'<g transform="rotate({float(deg):.1f} 60 60)">',
        f'<line x1="60" y1="24" x2="60" y2="86" stroke="{accent}" stroke-width="4" stroke-linecap="round"/>',
        f'<path d="M48 76 L60 94 L72 76 Z" fill="{accent}"/></g></svg>',
    )


def course_preview_html(km, elev, gain_m, mean_elev_m):
    """選択中コースの起伏シルエットと獲得標高・平均標高。"""
    import numpy as np
    km = np.asarray(km, dtype=float)
    elev = np.asarray(elev, dtype=float)
    if len(km) < 2:
        poly = ""
    else:
        span = max(float(elev.max() - elev.min()), 20.0)
        mid = (float(elev.max()) + float(elev.min())) / 2.0
        xs = (km - km.min()) / max(km.max() - km.min(), 1e-9) * 240.0
        ys = 58.0 - ((elev - (mid - span / 2.0)) / span) * 50.0
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
        poly = (f'<polygon points="0,64 {pts} 240,64" fill="#2B5B6E"/>'
                f'<polyline points="{pts}" fill="none" stroke="{COMPARE}" stroke-width="2" stroke-linejoin="round"/>')
    return _j(
        '<div class="mss-preview">',
        f'<svg viewBox="0 0 240 64" preserveAspectRatio="none" role="img" aria-label="選択中コースの起伏">{poly}</svg>',
        '<div class="stats">',
        # 結果画面（hero_card_html・コース比較）と同じく切り捨てで表示し、値の食い違いを防ぐ
        f'<div><div class="mss-label">獲得標高</div><div class="v">{int(gain_m)}<small> m</small></div></div>',
        f'<div><div class="mss-label">平均標高</div><div class="v">{int(mean_elev_m)}<small> m</small></div></div>',
        '</div></div>',
    )


# ---------------------------------------------------------------------------
# 補正の根拠・コース比較・CTA③（v1.8 Phase 1 STEP F）
# ---------------------------------------------------------------------------

def _md_bold(text):
    """エスケープ後、**太字** を <b> に変換する（注記文言用）。"""
    import re
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", _e(text))


def adjustment_notes_html(items):
    """気温・標高補正の注記カード。items: [(kind, text)]  kind: info / warn / danger / caption"""
    if not items:
        return ""
    colors = {"info": TEXT_SUB, "warn": "#F5C451", "danger": "#FF6B6B", "caption": MUTED}
    sizes = {"info": "14px", "warn": "14px", "danger": "14px", "caption": "12px"}
    rows = "".join(
        f'<div style="font-size:{sizes.get(k, "14px")};color:{colors.get(k, TEXT_SUB)};line-height:1.7;margin:2px 0">{_md_bold(t)}</div>'
        for k, t in items
    )
    return _j(
        '<div class="mss-card" style="padding:18px 24px">',
        '<div class="mss-label" style="font-weight:700;letter-spacing:0.08em;margin-bottom:6px">補正の内訳と根拠</div>',
        rows, '</div>',
    )


def compare_head_html():
    return _j(
        '<div style="margin:28px 0 8px">',
        '<div class="mss-h2" role="heading" aria-level="2" style="font-size:24px">コース比較</div>',
        f'<div style="font-size:14px;color:{TEXT_SUB};margin-top:4px">気温・風・ペース配分は今の条件のまま、別のコースで走った場合と比べます。</div>',
        '</div>',
    )


def current_course_chip_html(name):
    return _j(
        '<div class="mss-flabel">今のコース</div>',
        f'<div style="display:flex;align-items:center;gap:10px;min-height:40px;padding:0 14px;border-radius:10px;background:{CARD_INNER}">',
        f'<span style="width:12px;height:12px;border-radius:50%;background:{ACCENT};flex:0 0 auto"></span>',
        f'<span style="font-size:15px;font-weight:500;color:{TEXT}">{_e(name)}</span></div>',
    )


def compare_verdict_html(*, compare_name, current_name, diff_sec, current_time, compare_time):
    a = abs(int(diff_sec))
    amount = f"{a // 60}:{a % 60:02d}" if a >= 60 else f"{a}秒"
    if diff_sec < 0:
        lead, word, word_color, tail = f"{compare_name}なら", "速い", COMPARE, "PR狙いにおすすめのコースです"
        num = amount
    elif diff_sec > 0:
        lead, word, word_color, tail = f"{compare_name}は", "遅い", WARN, f"記録狙いなら {current_name} がおすすめです"
        num = amount
    else:
        lead, word, word_color, tail = "", "同等", TEXT, "両コースのタイムは同等です"
        num = ""
    num_html = f'<span class="mss-num" style="font-size:64px;line-height:1;font-weight:700;color:{word_color}">{_e(num)}</span>' if num else ""
    return _j(
        f'<div class="mss-card" style="border:1px solid #2B5B6E">',
        '<div class="mss-row">',
        '<div style="display:flex;flex-direction:column;gap:6px">',
        f'<div style="font-size:14px;color:{TEXT_SUB}">{_e(lead)}</div>',
        f'<div style="display:flex;align-items:baseline;gap:12px">{num_html}<span style="font-size:22px;font-weight:700;color:{TEXT}">{_e(word)}</span></div>',
        f'<div style="font-size:14px;color:{TEXT_SUB}">{_e(tail)}</div>',
        '</div>',
        '<div style="display:flex;gap:28px">',
        f'<div><div class="mss-label">今のコース</div><div class="mss-num" style="font-size:34px;font-weight:600;color:{ACCENT}">{_e(current_time)}</div></div>',
        f'<div><div class="mss-label">比べるコース</div><div class="mss-num" style="font-size:34px;font-weight:600;color:{COMPARE}">{_e(compare_time)}</div></div>',
        '</div></div></div>',
    )


def compare_table_html(rows):
    """rows: [{label, a, b, pct_a, pct_b, delta, delta_color}]"""
    def bar(pct, color):
        return (f'<div style="flex:1 1 auto;height:10px;border-radius:5px;background:{BORDER}">'
                f'<div style="height:10px;border-radius:5px;width:{max(min(float(pct), 100.0), 2.0):.1f}%;background:{color}"></div></div>')
    body = "".join(_j(
        '<div style="display:grid;grid-template-columns:minmax(84px,130px) minmax(0,1fr) 76px;gap:14px;align-items:center;padding:12px 0;border-bottom:1px solid #1A2230">',
        f'<span style="font-size:14px;color:{TEXT_SUB}">{_e(r["label"])}</span>',
        '<div style="display:flex;flex-direction:column;gap:6px">',
        f'<div style="display:flex;align-items:center;gap:10px">{bar(r["pct_a"], ACCENT)}<span class="mss-num" style="width:76px;text-align:right;font-size:17px;font-weight:600;color:{TEXT}">{_e(r["a"])}</span></div>',
        f'<div style="display:flex;align-items:center;gap:10px">{bar(r["pct_b"], COMPARE)}<span class="mss-num" style="width:76px;text-align:right;font-size:17px;font-weight:600;color:{TEXT}">{_e(r["b"])}</span></div>',
        '</div>',
        f'<span class="mss-num" style="text-align:right;font-size:17px;font-weight:600;color:{r["delta_color"]}">{_e(r["delta"])}</span>',
        '</div>',
    ) for r in rows)
    legend = _j(
        f'<div style="display:flex;flex-wrap:wrap;gap:18px;padding-top:10px;font-size:13px;color:{TEXT_SUB}">',
        f'<span style="display:flex;gap:6px;align-items:center"><span style="width:16px;height:6px;border-radius:3px;background:{ACCENT}"></span>今のコース（上段）</span>',
        f'<span style="display:flex;gap:6px;align-items:center"><span style="width:16px;height:6px;border-radius:3px;background:{COMPARE}"></span>比べるコース（下段）</span>',
        '</div>',
    )
    return _j('<div class="mss-card">', '<div class="mss-h2" role="heading" aria-level="3" style="margin-bottom:6px">数値で比べる</div>',
              body, legend, '</div>')


def store_cta_html(url):
    """CTA③（コース比較の後・Amazonストアトップ固定・アソシエイト表記つき）。"""
    return _j(
        f'<div class="mss-card" style="background:{CARD_INNER};margin-top:24px"><div class="mss-row">',
        '<div class="mss-row-text">',
        f'<div style="font-size:12px;font-weight:700;letter-spacing:0.08em;color:{ACCENT}">ランナーに人気</div>',
        '<div class="t" style="font-size:21px">PB更新に効くシューズ＆ギア</div>',
        '<div class="d">私が実走で検証して使っているシューズ・ウェア・補給を、用途別にAmazonのおすすめリストにまとめました。自分に合う一足を探す入口にどうぞ。</div>',
        f'<div style="font-size:12px;color:{MUTED};margin-top:4px">※ Amazonのアソシエイトとして適格販売により収入を得ています</div>',
        '</div>',
        f'<a class="mss-btn" style="min-height:52px;font-size:15px" href="{_e(url)}" target="_blank" rel="noopener noreferrer sponsored">🛒 おすすめギア一覧（Amazon）を見る ›</a>',
        '</div></div>',
    )


# ---------------------------------------------------------------------------
# 使い方ガイド・フッター
# ---------------------------------------------------------------------------

GUIDE_URL = "https://akirun.net/marathon-simulator-guide/"
BLOG_URL = "https://akirun.net/"


def guide_card_html(url=GUIDE_URL):
    return _j(
        f'<div class="mss-card" style="background:{CARD_INNER};margin:8px 0 0"><div class="mss-row">',
        '<div class="mss-row-text">',
        '<div class="t" style="font-size:15px">もっと詳しい使い方をブログで解説しています</div>',
        '</div>',
        f'<a class="mss-btn-ghost" href="{_e(url)}" target="_blank" rel="noopener noreferrer">使い方ガイドを読む ›</a>',
        '</div></div>',
    )


def footer_html(version, blog_url=BLOG_URL, guide_url=GUIDE_URL):
    return _j(
        f'<div style="text-align:center;padding:20px 0 8px;font-family:{FONT_BODY}">',
        f'<div style="font-size:14px;color:{TEXT}"><b>開発者：</b>あきら</div>',
        f'<div style="font-size:13px;color:{TEXT_SUB};margin-top:2px">フルマラソンPB <span class="mss-num" style="font-size:15px;font-weight:600;color:{TEXT}">2:46:27</span></div>',
        '<div style="display:flex;justify-content:center;gap:10px;flex-wrap:wrap;margin:16px 0">',
        f'<a class="mss-btn-alt" href="{_e(blog_url)}" target="_blank" rel="noopener noreferrer">AkiRun ブログ ›</a>',
        f'<a class="mss-btn-ghost" href="{_e(guide_url)}" target="_blank" rel="noopener noreferrer">使い方ガイド ›</a>',
        '</div>',
        f'<div style="font-size:12px;color:{MUTED}">マラソンペース計算ツール <span class="mss-num">v{_e(version)}</span> ｜ © 2025 AkiRun</div>',
        '</div>',
    )
