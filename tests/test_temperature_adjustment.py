"""
気温補正機能のテスト

El Helou et al. (2012) Supplementary Table 3（男子）を再現できるかを検証します。
"""

import pytest
from lib.temperature_adjustment import (
    EL_HELOU_MEN,
    MARATHON_DISTANCE_M,
    adjust_marathon_time,
    format_time,
    get_delay_minutes,
    get_optimal_temperature,
    get_temperature_warning
)


def _time_min_at(speed_ms):
    return MARATHON_DISTANCE_M / speed_ms / 60.0


class TestAdjustMarathonTime:
    """adjust_marathon_time() のテスト"""

    def test_no_adjustment_at_optimal_temp(self):
        """走力別の最適気温では調整なし"""
        for base in (150, 180, 210, 240, 300):
            assert adjust_marathon_time(base, get_optimal_temperature(base)) == pytest.approx(base)

    def test_cold_side_also_slows(self):
        """最適気温より寒くても遅くなる（論文の2次曲線）"""
        assert adjust_marathon_time(180, 0) > 180
        assert adjust_marathon_time(240, 0) > 240

    def test_symmetric_around_optimum(self):
        """最適気温から同じ温度差なら、暑くても寒くても同じ遅れ"""
        tp = get_optimal_temperature(210)
        assert adjust_marathon_time(210, tp + 4) == pytest.approx(adjust_marathon_time(210, tp - 4))

    def test_adjustment_at_20c(self):
        """3:00 @ 20°C → 約3:09:48"""
        assert adjust_marathon_time(180, 20) == pytest.approx(189.8, abs=0.1)

    def test_slower_runners_more_affected(self):
        """遅いランナーほど影響が大きい（ただし旧式のように数倍にはならない）"""
        fast = adjust_marathon_time(150, 20) - 150  # 2:30
        slow = adjust_marathon_time(240, 20) - 240  # 4:00
        assert fast < slow < fast * 4

    def test_monotonic_above_optimum(self):
        """最適気温より上では、気温が高いほど遅い"""
        times = [adjust_marathon_time(210, t) for t in range(7, 36)]
        assert all(x < y for x, y in zip(times, times[1:]))


class TestElHelouTable:
    """El Helou et al. (2012) Table S3 男子の再現（タイム増加率、許容差0.2ポイント）"""

    TABLE = {
        4.36: {-10: 1.41, -5: 0.35, 5: 0.36, 10: 1.44, 15: 3.29, 20: 6.00},
        3.32: {-10: 3.27, -5: 0.82, 5: 0.82, 10: 3.38, 15: 7.93, 20: 15.03},
        2.96: {-10: 3.77, -5: 0.94, 5: 0.95, 10: 3.91, 15: 9.26, 20: 17.73},
        2.62: {-10: 4.41, -5: 1.10, 5: 1.12, 10: 4.61, 15: 11.01, 20: 21.42},
    }

    @pytest.mark.parametrize("speed", [4.36, 3.32, 2.96, 2.62])
    def test_reproduces_table(self, speed):
        base = _time_min_at(speed)
        tp = get_optimal_temperature(base)
        for diff, pct in self.TABLE[speed].items():
            got = (adjust_marathon_time(base, tp + diff) / base - 1) * 100
            assert got == pytest.approx(pct, abs=0.2), (speed, diff)

    def test_optimal_temperatures_match_table(self):
        for speed, tp, _ in EL_HELOU_MEN:
            assert get_optimal_temperature(_time_min_at(speed)) == pytest.approx(tp)

    def test_interpolation_between_levels(self):
        """3:00は上位1%と上位25%の間の値になる"""
        tp = get_optimal_temperature(180)
        assert 3.81 < tp < 6.02

    def test_clamped_outside_table(self):
        """表の範囲外は端の値（外挿しない）"""
        assert get_optimal_temperature(130) == pytest.approx(3.81)
        assert get_optimal_temperature(360) == pytest.approx(7.42)
        assert (adjust_marathon_time(360, 20) / 360) == pytest.approx(adjust_marathon_time(_time_min_at(2.62), 20) / _time_min_at(2.62))


class TestFormatTime:
    """format_time() のテスト"""
    
    def test_format_exact_hours(self):
        """整数時間のフォーマット"""
        assert format_time(180) == "3:00:00"
        assert format_time(240) == "4:00:00"
    
    def test_format_with_minutes(self):
        """分を含むフォーマット"""
        assert format_time(189.2) == "3:09:11"  # 0.2*60=12だが、intで切り捨て
        assert format_time(210.5) == "3:30:30"


class TestGetDelayMinutes:
    """get_delay_minutes() のテスト"""

    def test_no_delay_at_optimal(self):
        """最適気温では遅延なし"""
        assert get_delay_minutes(180, get_optimal_temperature(180)) == pytest.approx(0)

    def test_delay_at_20c(self):
        """3:00 @ 20°C → 約9.8分"""
        assert get_delay_minutes(180, 20) == pytest.approx(9.8, abs=0.1)

    def test_delay_positive_on_cold_side(self):
        assert get_delay_minutes(240, 0) > 0


class TestGetTemperatureWarning:
    """get_temperature_warning() のテスト"""
    
    def test_no_warning_below_25c(self):
        """25°C未満では警告なし"""
        assert get_temperature_warning(20) == ""
        assert get_temperature_warning(24) == ""
    
    def test_warning_at_25c(self):
        """25°C以上で高温注意警告"""
        warning = get_temperature_warning(26)
        assert "高温注意" in warning
    
    def test_danger_at_28c(self):
        """28°C以上で危険警告"""
        warning = get_temperature_warning(28)
        assert "危険" in warning
    
    def test_extreme_danger_at_30c(self):
        """30°C以上で極めて危険警告"""
        warning = get_temperature_warning(31)
        assert "レース中止" in warning


# 早見表（記事・マニュアルで使う代表値）
class TestLookupTable:
    """走力別・気温別の代表値（El Helou 2012ベース）"""

    @pytest.mark.parametrize("base_time_min,temp,expected_min", [
        (150, 20, 155.8),  # 2:30 @ 20°C
        (180, 20, 189.8),  # 3:00 @ 20°C
        (210, 20, 224.2),  # 3:30 @ 20°C
        (240, 20, 258.4),  # 4:00 @ 20°C
    ])
    def test_lookup_table_values(self, base_time_min, temp, expected_min):
        assert adjust_marathon_time(base_time_min, temp) == pytest.approx(expected_min, abs=0.1)
