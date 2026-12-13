"""
気温補正モジュール

El Helou et al. (2012) PLoS ONE 7(5):e37407 の Supplementary Table 3
（6大会・10年分の完走者データから、走力別に走速度と気温の関係を2次式で当てはめた結果）に基づき、
気温がマラソンのタイムに与える影響を計算します。

モデル：
    目標タイムは「その走力の最適気温で走ったときのタイム」とみなす。
    速度低下率 L = k × (T − Tp)²   （Tp：最適気温、k：係数。最適気温の上下どちらでも遅くなる）
    調整後タイム = 目標タイム / (1 − L)

    k と Tp は、目標タイムの平均速度から下表（男子）の4点を線形補間して求める。
    表の範囲外（約2:41より速い・約4:28より遅い）は端の値を使う（外挿しない）。

    | 水準 | 走速度 | 相当タイム | 最適気温 | +5℃ | +10℃ |
    | P1（上位1%）  | 4.36 m/s | 約2:41 | 3.81℃ | 0.36% | 1.44% |
    | Q1（上位25%） | 3.32 m/s | 約3:32 | 6.02℃ | 0.82% | 3.38% |
    | 中央値        | 2.96 m/s | 約3:58 | 6.24℃ | 0.95% | 3.91% |
    | Q3（上位75%） | 2.62 m/s | 約4:28 | 7.42℃ | 1.12% | 4.61% |

    表の「Speed loss (%)」は、最適気温での速度を基準にしたタイムの増加率（vp/v − 1）と一致する。
    そこで各水準の ±5〜20℃ の8点から、速度の低下率 (1 − v/vp) = k × (T − Tp)² を最小二乗で当てはめて k を求めた。
    このモデルで表の値を再計算すると、最大0.19ポイントの差で再現できる（寒い側−10℃の値の差が最大）。

限界：
    - 性別の入力がないため男子の値を使う
    - 大会単位の集計データ（個人を追跡した測定ではない）
"""

MARATHON_DISTANCE_M = 42195.0

# (走速度 m/s, 最適気温 ℃, 係数 k［速度低下率/℃²］) 速い順。El Helou et al. (2012) Table S3 男子
EL_HELOU_MEN = (
    (4.36, 3.81, 0.01414 / 100),
    (3.32, 6.02, 0.03262 / 100),
    (2.96, 6.24, 0.03759 / 100),
    (2.62, 7.42, 0.04402 / 100),
)

MAX_SPEED_LOSS = 0.5  # 数値の安全弁（0〜35℃の範囲では到達しない）


def _model_params(base_time_min: float) -> tuple:
    """目標タイム（分）から (最適気温, 係数k) を線形補間で求める"""
    speed = MARATHON_DISTANCE_M / (float(base_time_min) * 60.0)
    table = EL_HELOU_MEN
    if speed >= table[0][0]:
        return table[0][1], table[0][2]
    if speed <= table[-1][0]:
        return table[-1][1], table[-1][2]
    for (v1, tp1, k1), (v2, tp2, k2) in zip(table, table[1:]):
        if v1 >= speed >= v2:
            r = (v1 - speed) / (v1 - v2)
            return tp1 + (tp2 - tp1) * r, k1 + (k2 - k1) * r
    return table[-1][1], table[-1][2]  # 到達しない


def get_optimal_temperature(base_time_min: float) -> float:
    """目標タイムの走力に対応する最適気温（℃）

    Examples:
        >>> round(get_optimal_temperature(180), 1)  # 3:00
        4.8
    """
    return _model_params(base_time_min)[0]


def adjust_marathon_time(base_time_min: float, temperature: float) -> float:
    """気温によるマラソンタイム調整

    Args:
        base_time_min: その走力の最適気温での目標タイム（分）
        temperature: レース当日の気温（°C）

    Returns:
        調整後のタイム（分）

    Examples:
        >>> round(adjust_marathon_time(180, 20), 1)  # 3:00 @ 20°C
        189.8
    """
    optimal, k = _model_params(base_time_min)
    loss = min(k * (float(temperature) - optimal) ** 2, MAX_SPEED_LOSS)
    return base_time_min / (1.0 - loss)


def format_time(minutes: float) -> str:
    """分を H:MM:SS 形式に変換
    
    Args:
        minutes: 時間（分）
    
    Returns:
        H:MM:SS 形式の文字列
    
    Examples:
        >>> format_time(180)
        '3:00:00'
        >>> format_time(189.2)
        '3:09:11'
    """
    hours = int(minutes // 60)
    mins = int(minutes % 60)
    secs = int((minutes % 1) * 60)
    return f"{hours}:{mins:02d}:{secs:02d}"


def get_delay_minutes(base_time_min: float, temperature: float) -> float:
    """気温による遅延時間（分）を計算
    
    Args:
        base_time_min: その走力の最適気温での目標タイム（分）
        temperature: レース当日の気温（°C）
    
    Returns:
        遅延時間（分）。最適気温より寒くても正の値になる
    
    Examples:
        >>> round(get_delay_minutes(180, 20), 1)
        9.8
    """
    adjusted = adjust_marathon_time(base_time_min, temperature)
    return adjusted - base_time_min


def get_temperature_warning(temperature: float) -> str:
    """気温に応じた警告メッセージを返す
    
    Args:
        temperature: 気温（°C）
    
    Returns:
        警告メッセージ（警告不要の場合は空文字列）
    
    Examples:
        >>> get_temperature_warning(20)
        ''
        >>> get_temperature_warning(26)
        '⚠️ 高温注意：こまめな給水と無理のないペース配分を心がけてください'
    """
    if temperature >= 30:
        return "🚨 危険：熱中症リスクが極めて高いです。レース中止を検討してください"
    elif temperature >= 28:
        return "⚠️ 危険：熱中症リスクが非常に高いです。無理は絶対に避けてください"
    elif temperature >= 25:
        return "⚠️ 高温注意：こまめな給水と無理のないペース配分を心がけてください"
    else:
        return ""
