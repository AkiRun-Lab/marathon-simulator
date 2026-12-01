import html
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import os
from lib.pacing_strategy import PacingStrategy
from lib.gpx_handler import GPXHandler
from lib.vdot_handler import VDOTHandler
from lib.temperature_adjustment import adjust_marathon_time, get_delay_minutes, get_temperature_warning
from lib.altitude_adjustment import (
    adjust_marathon_time as altitude_adjust_time,
    get_delay_minutes as altitude_get_delay,
    get_altitude_warning,
)
from lib.cta_selector import judge_cta_category
from lib.shoe_finder import build_shoe_finder_url
from lib.result_view import (
    WIND_DIRECTIONS, SPLIT_OPTIONS, aggregate_splits, slow_segment_flags, goal_diff_sec,
    fmt_hms, fmt_pace, fmt_signed_ms, wind_label_from_degrees, split_short_label, build_split_rows,
)
from lib.ui_components import (
    global_css, hero_card_html, shoe_finder_card_html, splits_table_html, gadget_cta_html,
    input_css, title_html, step_header_html, field_header_html, field_note_html,
    equivalent_html, compass_html, course_preview_html, WARN as WARN_COLOR,
)
from lib.charts import course_pace_figure, legend_html as chart_legend_html

# Version
__version__ = "1.7.1"

# シューマッチング診断ツール（akirun.net内蔵アプリ・アフィリエイトではない）への送客先。
# VDOTをクエリパラメータで渡し、練習ペース帯に合うシューズを診断する。
SHOE_FINDER_URL = "https://akirun.net/lp/shoe-finder/"

# Amazonストアフロント（おすすめギア一覧）への送客先。
# 汎用CTAはストアトップ、シミュレーション結果連動CTAは下のカテゴリ別アイデアリストを使う。
AMAZON_STORE_URL = "https://www.amazon.co.jp/shop/yancearmstron"

# カテゴリ別Amazonアイデアリスト
AMAZON_RACE_SHOES_LIST_URL = "https://amzn.to/44ZTgZQ"   # ①レースシューズ
AMAZON_DAILY_TRAINER_LIST_URL = "https://amzn.to/4wBLAsD" # ②デイリートレーナー
AMAZON_WEAR_LIST_URL = "https://amzn.to/4aRsy9f"          # ③ウェア（2026-07-15発行）
AMAZON_GADGET_LIST_URL = "https://amzn.to/4gzOg5l"        # ④ギア・ガジェット（2026-07-15発行）
AMAZON_FUEL_LIST_URL = "https://amzn.to/4ym5olj"          # ⑤補給・サプリ（2026-07-15発行）
AMAZON_ACCESSORIES_LIST_URL = "https://amzn.to/4wmTerj"   # ⑥ゼッケン・小物（2026-07-15発行）
AMAZON_STRENGTH_LIST_URL = "https://amzn.to/4fxnEAV"      # 臀筋・体幹リスト（起伏コースの脚づくり・2026-07-15差し替え済／トラッキングID akirun-rfd-22）

# シミュレーション結果連動CTA①の文言バリアント（cta_selector.judge_cta_category の戻り値がキー）
# heat_severe/heat_moderate/wind/hilly はcaption付きの専用訴求。
# shoes_race/shoes_daily は目標タイム帯別ラベル（app.py内で動的生成）をそのまま使うため
# caption/labelはNone（呼び出し側で判定してフォールバックする）
CTA_VARIANTS = {
    "heat_severe": {
        "caption": "気温{temp}℃の想定で+{delay}分。暑いレースは補給・電解質の準備で差がつきます",
        "label": "🥤 補給・サプリのおすすめを見る →",
        "url": AMAZON_FUEL_LIST_URL,
    },
    "heat_moderate": {
        "caption": "気温{temp}℃の想定で+{delay}分。通気・冷却ウェアで消耗を抑えられます",
        "label": "👕 ランニングウェアのおすすめを見る →",
        "url": AMAZON_WEAR_LIST_URL,
    },
    "wind": {
        "caption": "風速{wind}m/sの想定。ゼッケンのばたつきや防風の小物で備えられます",
        "label": "🎽 ゼッケン・小物のおすすめを見る →",
        "url": AMAZON_ACCESSORIES_LIST_URL,
    },
    "hilly": {
        "caption": "獲得標高{gain}m。下りの着地衝撃に耐える殿筋・体幹が武器になります",
        "label": "💪 補強・筋トレグッズを見る →",
        "url": AMAZON_STRENGTH_LIST_URL,
    },
    "shoes_race": {
        "caption": None,
        "label": None,
        "url": AMAZON_RACE_SHOES_LIST_URL,
    },
    "shoes_daily": {
        "caption": None,
        "label": None,
        "url": AMAZON_DAILY_TRAINER_LIST_URL,
    },
}


def _fmt_num_or_int(value) -> str:
    """整数値ならint表示、小数値なら小数1桁で表示する（例: 28.0→"28"、3.5→"3.5"）"""
    v = float(value)
    if v == int(v):
        return str(int(v))
    return f"{v:.1f}"


st.set_page_config(page_title="マラソンペース計算ツール（MPC）", layout="wide")

def load_vdot_data():
    if os.path.exists("data/VDOT一覧表.csv"):
        return VDOTHandler("data/VDOT一覧表.csv")
    return None

@st.cache_data(show_spinner=False)
def course_preview(gpx_rel_path, smoothing_m=130, n_points=120):
    """入力画面のコースプレビュー用：起伏シルエット（海抜）・獲得標高・平均標高。"""
    data = GPXHandler(os.path.join("data", gpx_rel_path)).to_course_data(smoothing_window_m=smoothing_m)
    segs = [sg for sg in data.segments if sg.start_elevation is not None]
    if not segs:
        return [], [], data.calculate_elevation_gain(), data.calculate_mean_elevation()
    xs = np.array([sg.start_km for sg in segs], dtype=float)
    ys = np.array([sg.start_elevation for sg in segs], dtype=float)
    grid = np.linspace(xs.min(), xs.max(), n_points)
    return grid.tolist(), np.interp(grid, xs, ys).tolist(), data.calculate_elevation_gain(), data.calculate_mean_elevation()


def main():
    # v1.8 デザイン：共通スタイル（結果画面・入力画面）とタイトル
    st.markdown(global_css() + input_css(), unsafe_allow_html=True)
    st.markdown(title_html(__version__), unsafe_allow_html=True)

    # --- Pre-load VDOT (Static) ---
    vdot_handler = load_vdot_data()

    # --- Initial Instruction (Visible until executed) ---
    # Check if executed
    if 'executed' not in st.session_state:
        st.session_state['executed'] = False
    if 'result_df' not in st.session_state:
        st.session_state['result_df'] = None
    if 'result_meta' not in st.session_state:
        st.session_state['result_meta'] = None
    if 'compare_result' not in st.session_state:
        st.session_state['compare_result'] = None

    # --- Main Area Inputs（v1.8：3ステップのカード型入力。フォームを外し、入力に応じて表示を即時更新） ---
    # Weight fixed to 60kg as per user request (simplification)
    weight = 60.0

    # Scan for GPX files (domestic first, then international)
    domestic_dir = os.path.join("data", "domestic")
    intl_dir = os.path.join("data", "international")
    domestic_files = sorted([os.path.join("domestic", f) for f in os.listdir(domestic_dir) if f.endswith(".gpx")]) if os.path.exists(domestic_dir) else []
    intl_files = sorted([os.path.join("international", f) for f in os.listdir(intl_dir) if f.endswith(".gpx")]) if os.path.exists(intl_dir) else []
    gpx_files = domestic_files + intl_files
    if not gpx_files:
        st.error("コースファイル（GPX）が見つかりません。data/domestic または data/international に配置してください。")
        st.stop()

    # ---------- STEP 1：基礎走力 ----------
    target_time_sec = None
    with st.container(key="mss-step-1"):
        st.markdown(step_header_html(1, "基礎走力"), unsafe_allow_html=True)
        c1, c2 = st.columns([2, 3], vertical_alignment="bottom")
        with c1:
            st.markdown('<div class="mss-flabel">設定方法</div>', unsafe_allow_html=True)
            target_mode = st.radio(
                "設定モード",
                ["フルマラソンタイム", "VDOT"],
                horizontal=True, key="target_mode", label_visibility="collapsed",
                help="【VDOT】ダニエルズ式の走力指標を直接指定。\n【タイム】目標タイムから逆算してVDOTを決定します。"
            )
        with c2:
            if vdot_handler:
                in_col, eq_col = st.columns([3, 2], vertical_alignment="bottom")
                if target_mode == "VDOT":
                    with in_col:
                        selected_vdot_float = st.number_input(
                            "VDOT（30.0〜85.0・小数点入力可）",
                            min_value=30.0, max_value=85.0, value=45.0, step=0.1, format="%.2f",
                            key="vdot_input",
                            help="ダニエルズ式の走力指標(30.0〜85.0)。数値が高いほど走力が高い判定になります。"
                        )
                    exact_sec = vdot_handler.get_time_for_exact_vdot(selected_vdot_float)
                    target_time_sec = exact_sec
                    with eq_col:
                        st.markdown(equivalent_html("相当タイム", fmt_hms(exact_sec)), unsafe_allow_html=True)
                else:
                    with in_col:
                        target_time_str = st.text_input(
                            "目標タイム（h:mm:ss）", "3:30:00", key="target_time",
                            help="目標とする、または現在の実力のフルマラソンタイムを入力してください。"
                        )
                    try:
                        parts = list(map(int, target_time_str.split(':')))
                        if len(parts) == 3: h, m, s = parts
                        elif len(parts) == 2: h, m = parts; s = 0
                        else: raise ValueError
                        if not (0 <= m <= 59 and 0 <= s <= 59):
                            raise ValueError
                        total_sec = h * 3600 + m * 60 + s
                        # フルマラソンとして現実的な範囲のみ受け付ける
                        if not (1 * 3600 <= total_sec <= 7 * 3600):
                            raise ValueError
                        target_time_sec = total_sec
                        s_vdot = vdot_handler.get_exact_vdot_from_time(target_time_sec)
                        with eq_col:
                            st.markdown(equivalent_html("相当VDOT", f"{s_vdot:.2f}"), unsafe_allow_html=True)
                    except ValueError:
                        target_time_sec = None
                        with eq_col:
                            st.markdown(equivalent_html("相当VDOT", error="h:mm:ss 形式（1:00:00〜7:00:00）で入力してください"), unsafe_allow_html=True)
            else:
                st.error("VDOTデータ（data/VDOT一覧表.csv）が見つかりません。実行できません。")

    # ---------- STEP 2：コース・天気 ----------
    with st.container(key="mss-step-2"):
        st.markdown(step_header_html(2, "コース・天気"), unsafe_allow_html=True)

        # Advanced Smoothing (Hidden by default, enabled via ?dev=true)
        is_dev = "dev" in st.query_params

        cc1, cc2 = st.columns([1, 1], vertical_alignment="bottom")
        with cc1:
            selected_gpx = st.selectbox(
                "コース", gpx_files,
                format_func=lambda x: os.path.basename(x).replace(".gpx", ""),
                key="course_select",
                help="国内・海外のコースから選べます。42.195km前後に自動補正されます。"
            )
        preview_slot = cc2.empty()

        f1, f2, f3 = st.columns(3)
        with f1:
            with st.container(key="mss-field-temp"):
                temp_head = st.empty()
                temperature = st.slider(
                    "気温 (°C)", min_value=0, max_value=35, value=10, key="temp_slider",
                    label_visibility="collapsed",
                    help="レース当日の予報気温。10°C未満では調整なし。10°C以上では気温に応じてタイムが調整されます。"
                )
                temp_head.markdown(field_header_html("気温", f"{temperature}", "℃"), unsafe_allow_html=True)
                if temperature > 10:
                    st.markdown(field_note_html("10℃を超えるため、気温に応じてタイムを補正します", WARN_COLOR), unsafe_allow_html=True)
                else:
                    st.markdown(field_note_html("10℃以下のため気温補正なし"), unsafe_allow_html=True)
        with f2:
            with st.container(key="mss-field-wind"):
                wind_head = st.empty()
                wind_speed = st.slider(
                    "風速 (m/s)", 0.0, 10.0, 0.0, key="wind_slider",
                    label_visibility="collapsed",
                    help="当日の予報風速。内部計算で地表摩擦や遮蔽効果を考慮し、50%に減衰させて適用します。"
                )
                wind_head.markdown(field_header_html("風速", f"{wind_speed:.1f}", "m/s"), unsafe_allow_html=True)
                st.markdown(field_note_html("予報値を入力（地表の影響を考慮して減衰させて計算）"), unsafe_allow_html=True)
        with f3:
            with st.container(key="mss-field-winddir"):
                wd1, wd2 = st.columns([2, 3], vertical_alignment="center")
                compass_slot = wd1.empty()
                with wd2:
                    wind_options = WIND_DIRECTIONS
                    wind_label = st.selectbox(
                        "風向き", list(wind_options.keys()), key="wind_dir_select",
                        help="風が吹いてくる方向を選択してください。"
                    )
                    st.markdown(field_note_html("風が吹いてくる方角（矢印は風の流れ）"), unsafe_allow_html=True)
                wind_dir = wind_options[wind_label]
                compass_slot.markdown(compass_html(wind_dir), unsafe_allow_html=True)

        # 標高補正トグル
        apply_altitude_correction = st.toggle(
            "標高補正を適用（Péronnet et al. 1991）",
            value=True, key="alt_toggle",
            help="GPX の平均標高（海抜 m）に基づき、有酸素パワーの低下分をタイムに反映します。閾値 500m 未満は影響ゼロ。"
        )

        if is_dev:
            smoothing_m = st.slider(
                "詳細設定: 標高平滑化範囲 (m) [開発者用]",
                min_value=100, max_value=200, value=130, step=5,
                help="値を大きくすると、細かい坂を無視して滑らかにします。"
            )
            altitude_threshold_m = st.slider(
                "詳細設定: 標高補正の閾値 (m) [開発者用]",
                min_value=0, max_value=1500, value=500, step=50,
                help="この値以下の平均標高は補正係数 1.0（補正ゼロ）。デフォルト 500m。"
            )
        else:
            smoothing_m = 130  # Default value
            altitude_threshold_m = 500  # Default value

        # 選択中コースのプレビュー（GPX解析はキャッシュ）
        try:
            pv_km, pv_elev, pv_gain, pv_mean = course_preview(selected_gpx, smoothing_m)
            preview_slot.markdown(course_preview_html(pv_km, pv_elev, pv_gain, pv_mean), unsafe_allow_html=True)
        except Exception:
            preview_slot.empty()

    # ---------- STEP 3：レース戦略 ----------
    with st.container(key="mss-step-3"):
        st.markdown(step_header_html(3, "レース戦略"), unsafe_allow_html=True)
        split_map = SPLIT_OPTIONS
        st.markdown('<div class="mss-flabel" style="color:#E8EDF3;font-size:14px;font-weight:500">ペース配分</div>', unsafe_allow_html=True)
        split_label = st.radio(
            "スプリット配分", list(split_map.keys()), key="split_choice",
            horizontal=True, label_visibility="collapsed",
            captions=["一定ペースで押す", "前半に貯金して後半粘る", "後半にペースを上げる"],
            help="ペース配分の傾向を選びます。\n【イーブン】一定ペース\n【ポジティブ】前半速く後半粘る\n【ネガティブ】後半にペースアップ"
        )
        with st.container(key="mss-field-hill"):
            hill_head = st.empty()
            hill_power_param = st.slider(
                "坂道強度 (平地比 %)", min_value=70, max_value=130, value=100, step=5,
                key="hill_slider", label_visibility="collapsed",
                help="100%より高いと坂で頑張り、低いと休みます"
            )
            hill_tag = "坂では抑える" if hill_power_param < 100 else ("坂で攻める" if hill_power_param > 100 else "平地と同じ強度")
            hill_head.markdown(field_header_html("坂道での頑張り度（平地比）", f"{hill_power_param}", "%", hill_tag), unsafe_allow_html=True)
            st.markdown(field_note_html("70% 坂では抑える ／ 100% 平地と同じ ／ 130% 坂で攻める"), unsafe_allow_html=True)

    submit_btn = st.button("シミュレーションを実行 →", type="primary", key="run_sim", use_container_width=True)

    pacing_preference = split_map[split_label]

    # --- Calculation Engine (Runs ONLY on Submit) ---
    if submit_btn:
        if target_time_sec is None:
            st.error("目標タイムまたはVDOTの設定を確認してください。")
            st.stop()

        # Load Course Data（読み込めない場合は黙ってフォールバックせず明示エラー）
        gpx_path = os.path.join("data", selected_gpx)
        if not os.path.exists(gpx_path):
            st.error(f"コースファイルが見つかりません: {selected_gpx}")
            st.stop()
        try:
            handler = GPXHandler(gpx_path)
            course_data = handler.to_course_data(smoothing_window_m=smoothing_m)
        except ValueError as e:
            st.error(f"コースファイルを読み込めませんでした: {e}")
            st.stop()
        if not course_data.segments:
            st.error(f"コースファイルに座標データがありません: {selected_gpx}")
            st.stop()

        st.session_state['executed'] = True

        # Temperature Adjustment
        base_time_sec = target_time_sec  # 補正前のタイムを保存
        base_time_min = target_time_sec / 60

        # 気温補正を適用
        adjusted_time_min = adjust_marathon_time(base_time_min, temperature)
        temp_delay_min = get_delay_minutes(base_time_min, temperature)
        temp_adjusted_time_min = adjusted_time_min  # 標高補正前のタイム（コース比較で使用）

        # 標高補正を適用
        mean_elevation = course_data.calculate_mean_elevation()
        altitude_delay_min = altitude_get_delay(base_time_min, mean_elevation, threshold_m=altitude_threshold_m) if apply_altitude_correction else 0.0
        if apply_altitude_correction:
            adjusted_time_min = altitude_adjust_time(adjusted_time_min, mean_elevation, threshold_m=altitude_threshold_m)

        adjusted_time_sec = adjusted_time_min * 60

        # Strategy Calculation (補正後のタイムを使用)
        strategy = PacingStrategy(
            mass_kg=weight, 
            wind_speed_ms=wind_speed, 
            wind_dir_degrees=wind_dir,
            target_time_sec=adjusted_time_sec,  # 気温補正後のタイム
            hill_preference=hill_power_param, 
            pacing_preference=pacing_preference
        )
        
        # Generate Table
        df_high_res = strategy.generate_pace_table(course_data, interval_meters=5)
        
        # Store Results
        st.session_state['result_df'] = df_high_res
        st.session_state['compare_result'] = None  # 新しいシミュレーションでは古い比較結果を破棄
        st.session_state['result_meta'] = {
            'course_name': selected_gpx,
            'base_speed_ms': strategy.base_speed_ms,
            'target_time_sec': adjusted_time_sec,  # 補正後のタイム
            'temp_adjusted_time_sec': temp_adjusted_time_min * 60,  # 気温補正のみ（標高補正前）のタイム
            'base_time_sec': base_time_sec,  # 補正前のタイム（表示用）
            'temperature': temperature,  # 気温
            'temp_delay_min': temp_delay_min,  # 気温による遅延 
            'weight': weight,
            'wind_speed': wind_speed,
            'wind_dir': wind_dir,
            'hill_param': hill_power_param,
            'pacing_pref': pacing_preference,
            'smoothing_m': smoothing_m,
            # Pre-calculate metrics for current course
            'elevation_gain': course_data.calculate_elevation_gain(),
            'mean_elevation': mean_elevation,
            'altitude_delay_min': altitude_delay_min,
            'altitude_correction_applied': apply_altitude_correction,
            'altitude_threshold_m': altitude_threshold_m,
        }

    # --- Rendering Engine (Uses Cached Data) ---
    if st.session_state['executed'] and st.session_state['result_df'] is not None:
        
        # Retrieve Data
        df_high_res = st.session_state['result_df']
        meta = st.session_state['result_meta']
        
        # --- Results Metrics ---
        total_seconds = df_high_res['time_sec'].sum()
        hours = int(total_seconds // 3600)
        minutes = int((total_seconds % 3600) // 60)
        seconds = int(total_seconds % 60)
        formatted_time = f"{hours}:{minutes:02d}:{seconds:02d}"
        
        avg_pace_sec = total_seconds / 42.195
        avg_min = int(avg_pace_sec // 60)
        avg_sec = int(avg_pace_sec % 60)
        formatted_pace = f"{avg_min}:{avg_sec:02d}/km"
        
        # Summary Metrics - Featured Time Display + CTA①（カード一体型・カテゴリ別送客）
        # 目標タイム帯別ラベル（従来ロジック。shoes_race/shoes_daily カテゴリ・フォールバック時に使用）
        target_h = int(meta['base_time_sec'] // 3600)
        target_m = int((meta['base_time_sec'] % 3600) // 60)
        if target_h >= 4:
            fallback_cta_label = "👟 完走を支えるギアをAmazonで見る →"
        elif target_h >= 3 and target_m >= 30:
            fallback_cta_label = "👟 サブ3.5向けシューズ＆ギアを見る →"
        elif target_h >= 3:
            fallback_cta_label = "👟 サブ3に効くギアをAmazonで見る →"
        else:
            fallback_cta_label = "👟 2時間台ランナーの装備を見る →"

        # シミュレーション結果（st.session_state由来のmetaのみ使用・rerun耐性）からCTAカテゴリを判定
        cta_category = judge_cta_category(
            meta.get('temp_delay_min'),
            meta.get('wind_speed'),
            meta.get('elevation_gain'),
            meta.get('base_time_sec'),
        )

        cta_url = AMAZON_STORE_URL
        cta_label = fallback_cta_label
        cta_caption_text = ""

        variant = CTA_VARIANTS.get(cta_category)
        try:
            if cta_category in ("shoes_race", "shoes_daily") and variant is not None:
                cta_url = variant["url"]
                cta_label = fallback_cta_label
            elif variant is not None and variant.get("caption"):
                caption_text = variant["caption"].format(
                    temp=_fmt_num_or_int(meta.get('temperature')),
                    delay=f"{float(meta.get('temp_delay_min', 0.0)):.1f}",
                    wind=_fmt_num_or_int(meta.get('wind_speed')),
                    gain=int(round(float(meta.get('elevation_gain', 0.0)))),
                )
                cta_url = variant["url"]
                cta_label = variant["label"]
                cta_caption_text = caption_text
        except Exception:
            # 失敗時は現行どおりのタイム帯別ラベル＋ストアトップにフォールバック（アプリを絶対に壊さない）
            cta_url = AMAZON_STORE_URL
            cta_label = fallback_cta_label
            cta_caption_text = ""

        course_name = os.path.basename(meta['course_name']).replace('.gpx', '')

        # --- v1.8 結果画面：表示用の値（計算値は変えず、既存の出力から整形するだけ） ---
        goal_diff = goal_diff_sec(total_seconds, meta['base_time_sec'])
        difficulty = total_seconds / meta['base_time_sec']
        flat_pace_sec = 1000.0 / meta['base_speed_ms']
        wind_chip = (
            ("風", f"{_fmt_num_or_int(meta.get('wind_speed', 0))}m/s", wind_label_from_degrees(meta.get('wind_dir', 0)))
            if float(meta.get('wind_speed', 0) or 0) > 0 else ("風", "なし", "")
        )
        chips = [
            ("目標", fmt_hms(meta['base_time_sec']), ""),
            ("気温", f"{_fmt_num_or_int(meta.get('temperature', 0))}℃", ""),
            wind_chip,
            ("", split_short_label(meta.get('pacing_pref')), ""),
        ]
        st.markdown(hero_card_html(
            course_name=course_name,
            chips=chips,
            time_str=formatted_time,
            goal_diff_str=fmt_signed_ms(goal_diff),
            goal_diff_sec=goal_diff,
            difficulty_str=f"{difficulty:.4g}",
            avg_pace_str=fmt_pace(avg_pace_sec),
            flat_pace_str=fmt_pace(flat_pace_sec),
            gain_m=meta.get('elevation_gain', 0),
            mean_elev_m=meta.get('mean_elevation', 0.0),
            cta_url=cta_url,
            cta_label=cta_label,
            cta_caption=cta_caption_text,
        ), unsafe_allow_html=True)

        # シューマッチング診断ツールへの誘導CTA（描画時にVDOTを都度計算・result_metaへの保存はしない）
        # meta・base_time_sec・vdot_handlerが揃わない場合はカード自体を非表示（アプリ本体は壊さない）
        try:
            if vdot_handler is not None and meta.get('base_time_sec'):
                shoe_finder_vdot = vdot_handler.get_exact_vdot_from_time(meta['base_time_sec'])
                shoe_finder_url = build_shoe_finder_url(shoe_finder_vdot, SHOE_FINDER_URL)
            else:
                shoe_finder_url = None
        except Exception:
            shoe_finder_url = None

        if shoe_finder_url:
            st.markdown(shoe_finder_card_html(shoe_finder_url), unsafe_allow_html=True)

        # Temperature Adjustment Info
        if meta['temperature'] > 10:
            delay_min = meta['temp_delay_min']
            temp = meta['temperature']
            base_time_sec = meta['base_time_sec']
            
            # 補正情報の表示
            st.info(f"""
🌡️ **気温補正適用済み**: {temp}°C の条件で、約 **{delay_min:.1f}分** の遅延を考慮した予想タイムです。

※ 10°C（最適気温）の場合、約 **{delay_min:.1f}分** 短縮される見込みです。
            """)
            
            # 警告メッセージ
            warning = get_temperature_warning(temp)
            if warning:
                if temp >= 30:
                    st.error(warning)
                elif temp >= 25:
                    st.warning(warning)
            
            # 免責文言
            st.caption("⚠️ この調整値は学術研究に基づく統計的推定です。個人差や当日のコンディションにより実際のタイムは異なる場合があります。")

        # Altitude Adjustment Info
        if meta.get('altitude_correction_applied'):
            mean_elev = meta.get('mean_elevation', 0.0)
            alt_delay = meta.get('altitude_delay_min', 0.0)
            if alt_delay > 0.0:
                st.info(f"🏔️ **標高補正適用済み**：平均標高 {int(mean_elev)}m → 約 **{alt_delay:.1f}分** の遅延を考慮した予想タイムです。")
            else:
                applied_threshold = int(meta.get('altitude_threshold_m', 500))
                st.info(f"🏔️ **標高補正適用済み**：平均標高 {int(mean_elev)}m（{applied_threshold}m 以下のため影響なし）")
            warning = get_altitude_warning(mean_elev)
            if warning:
                st.warning(warning)
            st.caption("⚠️ 標高補正は非高地順化ランナーを想定した理論値です（Péronnet et al. 1991）。高地に慣れたランナーへの影響は小さくなります。")

        # --- ペース × コース起伏（5km区間ごとに塗り分け・区間ペースを書き込み） ---
        splits_5km = aggregate_splits(df_high_res, 5)
        slow_5km = slow_segment_flags(splits_5km['pace_sec_km'], avg_pace_sec)
        with st.container(key="mss-chart-card"):
            st.markdown(
                '<div class="mss-head" style="margin-bottom:4px"><div class="mss-h2" role="heading" aria-level="3">ペース × コース起伏</div>'
                + chart_legend_html() + '</div>',
                unsafe_allow_html=True,
            )
            st.plotly_chart(
                course_pace_figure(df_high_res, splits_5km, slow_5km),
                use_container_width=True, theme=None,
                config={"displayModeBar": False},
            )

        # --- Course Map ---
        if 'lat' in df_high_res.columns and df_high_res['lat'].notnull().any():
            
            # Filter valid coords
            map_df = df_high_res.dropna(subset=['lat', 'lon'])
            
            map_fig = go.Figure(go.Scattermap(
                mode = "lines",
                lon = map_df['lon'],
                lat = map_df['lat'],
                marker = {'size': 10},
                line = dict(width=4, color="#E5484D"),
                text = map_df['km'].apply(lambda x: f"{x:.1f}km"),
                hoverinfo='text'
            ))
            
            # Auto-Zoom Calculation
            min_lat, max_lat = map_df['lat'].min(), map_df['lat'].max()
            min_lon, max_lon = map_df['lon'].min(), map_df['lon'].max()
            
            mid_lat = (min_lat + max_lat) / 2
            mid_lon = (min_lon + max_lon) / 2
            
            # Heuristic for Zoom Level
            # 0.1 deg diff ~ 11km. Typically requires Zoom ~12.
            lat_diff = max_lat - min_lat
            lon_diff = max_lon - min_lon
            max_diff = max(lat_diff, lon_diff)
            
            # Base zoom 11 for ~0.3 deg. +1 zoom for half size.
            # zoom = 11 - log2(max_diff / 0.3)
            # Safe clamp between 8 and 15
            if max_diff > 0:
                # Log2(max_diff / 0.2) -> if diff=0.2, 0. if diff=0.4, 1.
                # If diff=0.4 (40km), we want Zoom ~10.
                # 11.5 - 1 = 10.5. 
                # User reported too zoomed in, so let's be conservative.
                # Subtract 1.5 extra padding.
                zoom_level = 11.5 - np.log2(max_diff / 0.2) - 1.2
                zoom_level = max(8, min(15, zoom_level))
            else:
                zoom_level = 12
            
            map_fig.update_layout(
                map_style="open-street-map",
                map = dict(
                    center=dict(lat=mid_lat, lon=mid_lon),
                    zoom=zoom_level
                ),
                margin={"r":0,"t":0,"l":0,"b":0},
                height=400
            )
            with st.container(key="mss-map-card"):
                st.markdown('<div class="mss-h2" role="heading" aria-level="3" style="margin-bottom:8px">コース平面図</div>', unsafe_allow_html=True)
                st.plotly_chart(map_fig, use_container_width=True, config={"displayModeBar": False})

        # --- スプリット表（5km / 1km 切替・ペースバー付き） ---
        with st.container(key="mss-splits-card"):
            head_l, head_r = st.columns([3, 2], vertical_alignment="center")
            with head_l:
                st.markdown('<div class="mss-h2" role="heading" aria-level="3">スプリット</div>', unsafe_allow_html=True)
            with head_r:
                # st.radio をCSSでピル型に見せる（segmented_control は AppTest で値を扱えないため）
                split_unit = st.radio(
                    "区間の単位", ["5km", "1km"], index=0, horizontal=True,
                    key="split_unit", label_visibility="collapsed",
                )
            bin_km = 1 if split_unit == "1km" else 5
            splits_tbl = splits_5km if bin_km == 5 else aggregate_splits(df_high_res, 1)
            flags_tbl = slow_5km if bin_km == 5 else slow_segment_flags(splits_tbl['pace_sec_km'], avg_pace_sec)
            st.markdown(splits_table_html(build_split_rows(splits_tbl, flags_tbl)), unsafe_allow_html=True)

        # CTA② ラップ表の下 - ランニングギア・ガジェットCTA（分岐なしの固定訴求）
        st.markdown(gadget_cta_html(AMAZON_GADGET_LIST_URL), unsafe_allow_html=True)

        # --- Course Comparison Section ---
        st.divider()
        st.subheader("📊 コース比較")
        st.markdown("現在の設定条件（気象・レース戦略）を維持したまま、別コースのシミュレーション結果と比較します。")
        
        current_course = meta['course_name']
        compare_files = [f for f in gpx_files if f != current_course]
        
        if compare_files:
            compare_gpx = st.selectbox(
                "比較対象のコース", compare_files,
                format_func=lambda x: os.path.basename(x).replace(".gpx", "")
            )
            
            if st.button("コース比較を実行", key="compare_btn"):
                # Load comparison course（読み込めない場合は明示エラー）
                comp_gpx_path = os.path.join("data", compare_gpx)
                if not os.path.exists(comp_gpx_path):
                    st.error(f"比較コースファイルが見つかりません: {compare_gpx}")
                    st.stop()
                try:
                    comp_handler = GPXHandler(comp_gpx_path)
                    # Use the same smoothing parameter as the current simulation
                    sm_m = meta.get('smoothing_m', 130)
                    comp_data = comp_handler.to_course_data(smoothing_window_m=sm_m)
                except ValueError as e:
                    st.error(f"比較コースを読み込めませんでした: {e}")
                    st.stop()
                if not comp_data.segments:
                    st.error(f"比較コースに座標データがありません: {compare_gpx}")
                    st.stop()
                
                # 標高補正は比較先コース自身の平均標高で再計算する（気温補正は気象条件なので共通）
                comp_target_sec = meta.get('temp_adjusted_time_sec', meta['target_time_sec'])
                comp_mean_elev = comp_data.calculate_mean_elevation()
                if meta.get('altitude_correction_applied'):
                    comp_target_sec = altitude_adjust_time(
                        comp_target_sec / 60.0,
                        comp_mean_elev,
                        threshold_m=meta.get('altitude_threshold_m', 500),
                    ) * 60.0

                # Run Strategy
                comp_strategy = PacingStrategy(
                    mass_kg=meta['weight'],
                    wind_speed_ms=meta['wind_speed'],
                    wind_dir_degrees=meta['wind_dir'],
                    target_time_sec=comp_target_sec,
                    hill_preference=meta['hill_param'],
                    pacing_preference=meta['pacing_pref']
                )
                
                comp_df = comp_strategy.generate_pace_table(comp_data, interval_meters=5)
                comp_total = comp_df['time_sec'].sum()
                comp_gain = comp_data.calculate_elevation_gain()

                # 比較結果は session_state に保存し、ウィジェット操作による再実行でも消えないようにする
                st.session_state['compare_result'] = {
                    'base_course': current_course,
                    'compare_gpx': compare_gpx,
                    'comp_df': comp_df,
                    'comp_total': comp_total,
                    'comp_gain': comp_gain,
                    'comp_mean_elev': comp_mean_elev,
                }

            compare_result = st.session_state.get('compare_result')
            if compare_result and compare_result.get('base_course') == current_course:
                compare_gpx = compare_result['compare_gpx']
                comp_total = compare_result['comp_total']
                comp_gain = compare_result['comp_gain']
                comp_mean_elev = compare_result['comp_mean_elev']
            
                # Compare Times
                # Use int() to ensure consistency with displayed formatted times
                diff_sec = int(comp_total) - int(total_seconds)
                sign = "+" if diff_sec >= 0 else "-"
                abs_diff = abs(diff_sec)
                diff_m = int(abs_diff // 60)
                diff_s = int(abs_diff % 60)
                diff_str = f"{sign}{diff_m}分{diff_s}秒"
            
                ch = int(comp_total // 3600)
                cm = int((comp_total % 3600) // 60)
                cs = int(comp_total % 60)
                comp_time_fmt = f"{ch}:{cm:02d}:{cs:02d}"
            
                # Calculate Metrics for Comparison
            
                # コース難易度 = シミュレーション結果 / 目標タイム
                curr_difficulty = total_seconds / meta['base_time_sec']
                comp_difficulty = comp_total / meta['base_time_sec']
            
                curr_gain = meta.get('elevation_gain', 0)
            
                # Display Results with Metrics
                c1, c2 = st.columns(2)
            
                curr_mean_elev = meta.get('mean_elevation', 0.0)

                # Current
                c1.markdown(f"### {os.path.basename(current_course).replace('.gpx', '')}")
                c1.metric("予想タイム", formatted_time)
                c1.metric("獲得標高", f"{int(curr_gain)}m")
                c1.metric("平均標高", f"{int(curr_mean_elev)}m")
                c1.metric("コース難易度", f"{curr_difficulty:.4g}")

                # Comparison
                c2.markdown(f"### {os.path.basename(compare_gpx).replace('.gpx', '')}")
                c2.metric("予想タイム", comp_time_fmt, delta=diff_str, delta_color="inverse")
                c2.metric("獲得標高", f"{int(comp_gain)}m", delta=f"{int(comp_gain - curr_gain)}m", delta_color="off")
                c2.metric("平均標高", f"{int(comp_mean_elev)}m", delta=f"{int(comp_mean_elev - curr_mean_elev)}m", delta_color="off")
                diff_difficulty = comp_difficulty - curr_difficulty
                c2.metric("コース難易度", f"{comp_difficulty:.4g}", delta=f"{diff_difficulty:+.4g}", delta_color="off")
            
                # Recommendation Comment based on time difference
                st.divider()
                compare_name = os.path.basename(compare_gpx).replace('.gpx', '')
                current_name = os.path.basename(current_course).replace('.gpx', '')
            
                if diff_sec < 0:
                    # Comparison course is faster
                    faster_time = f"{diff_m}分{diff_s}秒" if diff_m > 0 else f"{diff_s}秒"
                    st.success(f"🏆 **{compare_name}なら {faster_time} 速い！** PR狙いにおすすめです")
                elif diff_sec > 0:
                    # Current course is faster
                    slower_time = f"{diff_m}分{diff_s}秒" if diff_m > 0 else f"{diff_s}秒"
                    st.warning(f"⚠️ **{compare_name}は {slower_time} 遅い** 記録狙いなら {current_name} がおすすめ")
                else:
                    st.info(f"⏱️ **両コースのタイムは同等です**")

        else:
            st.caption("比較できる他のGPXファイルがありません。")

        # CTA③ コース比較後 - メインCTA（Amazonストア・ゴールドカード）
        st.markdown(f"""
<div style="
    background: linear-gradient(135deg, #F4C66B 0%, #E0A23D 100%);
    border-radius: 16px;
    padding: 2rem 1.5rem 1.6rem;
    margin: 1.8rem 0 0.8rem;
    text-align: center;
    position: relative;
    overflow: hidden;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.28);
">
    <div style="
        position: absolute;
        top: -1px;
        left: 50%;
        transform: translateX(-50%);
        background: linear-gradient(135deg, #FF6B6B, #FF4757);
        color: white;
        padding: 0.25rem 1.2rem;
        border-radius: 0 0 8px 8px;
        font-size: 0.72rem;
        font-weight: bold;
        letter-spacing: 0.5px;
    ">🔥 ランナーに人気</div>
    <p style="font-size: 2.2rem; margin: 1.1rem 0 0.2rem;">👟</p>
    <p style="color: #1F3A6B; font-weight: 800; font-size: clamp(1.15rem, 4.6vw, 1.5rem); margin: 0 0 0.5rem;">
        PB更新に効くシューズ＆ギア
    </p>
    <p style="color: #4a3b14; font-size: clamp(0.85rem, 3.2vw, 0.98rem); line-height: 1.6; margin: 0 auto 1.3rem; max-width: 34em;">
        私が実走で検証して使っているシューズ・ウェア・補給を、用途別にAmazonのおすすめリストにまとめました。自分に合う一足を探す入口にどうぞ。
    </p>
    <a href="{AMAZON_STORE_URL}" target="_blank" rel="noopener noreferrer sponsored" style="
        display: inline-block;
        background: #1F3A6B;
        color: #ffffff;
        padding: 0.95rem 2.4rem;
        border-radius: 10px;
        text-decoration: none;
        font-weight: 800;
        font-size: clamp(1rem, 3.8vw, 1.2rem);
        box-shadow: 0 5px 16px rgba(0, 0, 0, 0.3);
    ">🛒 おすすめギア一覧（Amazon）を見る ›</a>
    <p style="color: #5a4a1f; font-size: 0.72rem; margin: 1rem 0 0;">
        ※ Amazonのアソシエイトとして適格販売により収入を得ています
    </p>
</div>
""", unsafe_allow_html=True)

    # --- App Info (Manual Summary) ---
    st.divider()
    with st.expander("📘 アプリの使い方・仕様要約"):
        st.markdown("""
        **1. 基礎走力の設定**
        VDOTまたは目標タイムを入力し、あなたの走力基準を定めます。
        
        **2. コースと環境**
        GPXデータからコースの起伏を読み取ります。
        風速は予報値を入力してください（内部で地表補正されます）。
        ※「詳細設定」で獲得標高の算出基準（平滑化）を調整できます。
        
        **3. レース戦略**
        *   **スプリット**: 前半・後半のペース配分傾向。
        *   **坂道設定**: 上り坂でどれくらい頑張るか（100%基準）。
        
        **4. 結果の見方**
        *   **平均ペース**: 赤い線に従って走ると、設定した戦略通りにレースを展開できます。
        *   **平滑化**: チャートのチェックボックスで、細かい変動をならしてトレンドを確認できます。
        *   **コース比較**: 別のコースとコース難易度やタイム差を比較できます。
        """)
        
        # ブログ記事への誘導
        st.markdown("""
<div style="
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
    border-radius: 10px;
    padding: 1rem;
    margin-top: 0.5rem;
    text-align: center;
">
    <p style="color: #E2E8F0; font-size: 0.9rem; margin: 0 0 0.5rem 0;">
        📖 もっと詳しい使い方をブログで解説しています
    </p>
    <a href="https://akirun.net/marathon-simulator-guide/" target="_blank" style="
        display: inline-block;
        background: rgba(0, 229, 255, 0.1);
        color: #00E5FF;
        padding: 0.4rem 1.2rem;
        border-radius: 20px;
        border: 1px solid rgba(0, 229, 255, 0.3);
        font-size: 0.85rem;
        font-weight: bold;
        text-decoration: none;
    ">使い方ガイドを読む →</a>
</div>
""", unsafe_allow_html=True)
    
    # --- Footer with Developer Profile ---
    st.divider()
    st.markdown(f"""
    <div style="text-align: center; padding: 1rem 0;">
        <p style="margin: 0.3rem 0;">👤 <strong>開発者:</strong> あきら</p>
        <p style="margin: 0.3rem 0;">🏃 フルマラソンPB 2:46:27</p>
        <div style="
            display: flex;
            justify-content: center;
            gap: 0.8rem;
            flex-wrap: wrap;
            margin: 1rem 0;
        ">
            <a href="https://akirun.net/" target="_blank" style="
                display: inline-block;
                background: rgba(0, 229, 255, 0.1);
                color: #00E5FF;
                padding: 0.5rem 1rem;
                border-radius: 8px;
                border: 1px solid rgba(0, 229, 255, 0.3);
                text-decoration: none;
                font-size: 0.85rem;
                font-weight: bold;
            ">📱 AkiRun ブログ</a>
            <a href="https://akirun.net/marathon-simulator-guide/" target="_blank" style="
                display: inline-block;
                background: rgba(255, 107, 107, 0.1);
                color: #FF6B6B;
                padding: 0.5rem 1rem;
                border-radius: 8px;
                border: 1px solid rgba(255, 107, 107, 0.3);
                text-decoration: none;
                font-size: 0.85rem;
                font-weight: bold;
            ">📖 使い方ガイド</a>
            <a href="https://akirun.net/marathon-gear-recommend/" target="_blank" style="
                display: inline-block;
                background: rgba(255, 107, 107, 0.1);
                color: #FF6B6B;
                padding: 0.5rem 1rem;
                border-radius: 8px;
                border: 1px solid rgba(255, 107, 107, 0.3);
                text-decoration: none;
                font-size: 0.85rem;
                font-weight: bold;
            ">👟 ギアガイド</a>
        </div>
        <p style="margin: 1rem 0 0 0; font-size: 0.8rem; color: #888;">
            マラソンペース計算ツール v{__version__} | © 2025 AkiRun
        </p>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
