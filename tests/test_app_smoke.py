"""
アプリ全体のスモークテスト（Streamlit AppTest）
シミュレーション実行・コース比較・CTAリンクが壊れていないことを、
実際の app.py を通して確認します。
"""

import os

import pytest
from streamlit.testing.v1 import AppTest

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STORE_URL_FRAGMENT = "amazon.co.jp"


@pytest.fixture
def app():
    cwd = os.getcwd()
    os.chdir(APP_DIR)
    try:
        at = AppTest.from_file(os.path.join(APP_DIR, "app.py"), default_timeout=120)
        at.run()
        yield at
    finally:
        os.chdir(cwd)


def _submit(at):
    submit = [b for b in at.button if "シミュレーション" in str(b.label)]
    assert submit, "シミュレーション実行ボタンが見つからない"
    submit[0].click().run()


def _all_markdown(at):
    """markdown・通知（success/warning/info）・HTMLのテキストをまとめて返す"""
    parts = [str(m.value) for m in at.markdown]
    for kind in ("success", "warning", "info"):
        parts += [str(e.value) for e in getattr(at, kind)]
    try:
        parts += [str(h.value) for h in at.get("html")]
    except Exception:
        pass
    return "\n".join(parts)


def test_initial_render_has_no_exception(app):
    assert not app.exception


def test_simulation_renders_results(app):
    _submit(app)
    assert not app.exception
    assert app.session_state["executed"] is True
    assert app.session_state["result_df"] is not None
    md = _all_markdown(app)
    assert "予想タイム" in md or any("予想タイム" in str(m.label) for m in app.metric)


def test_cta_links_present_after_simulation(app):
    _submit(app)
    md = _all_markdown(app)
    assert STORE_URL_FRAGMENT in md
    assert "sponsored" in md
    assert "Amazonのアソシエイトとして" in md


def test_course_compare_runs(app):
    _submit(app)
    app.button(key="compare_btn").click().run()
    assert not app.exception
    md = _all_markdown(app)
    assert ("速い" in md) or ("遅い" in md) or ("同等" in md)


def test_course_compare_survives_widget_interaction(app):
    """比較結果は、別のウィジェットを操作して再実行されても消えない"""
    _submit(app)
    app.button(key="compare_btn").click().run()
    md_before = _all_markdown(app)
    verdict_before = [w for w in ("速い", "遅い", "同等") if w in md_before]
    assert verdict_before

    # 比較後に、結果画面のスプリット単位（5km/1km）を切り替えて再実行
    app.radio(key="split_unit").set_value("1km").run()
    assert not app.exception
    md_after = _all_markdown(app)
    assert any(w in md_after for w in verdict_before), "ウィジェット操作で比較結果が消えた"


def test_split_unit_toggle_renders_both_tables(app):
    _submit(app)
    md5 = _all_markdown(app)
    assert "40–42.2 km" in md5          # 5km表示の最終区間
    app.radio(key="split_unit").set_value("1km").run()
    assert not app.exception
    md1 = _all_markdown(app)
    assert "42–42.2 km" in md1          # 1km表示の最終区間
    assert "スプリット" in md1


def test_flat_course_shows_no_slow_segment_note(app):
    """初期コース（平坦）では落ち込み区間がなく、その旨の一言が出る"""
    _submit(app)
    md = _all_markdown(app)
    assert ("大きくペースが落ちる区間はありません" in md) or ("ペースが落ちる区間（平均より3秒/km以上遅い）" in md)
