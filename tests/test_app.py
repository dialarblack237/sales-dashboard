"""UI tests with Streamlit's AppTest (runs app.py headlessly, no browser)."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


@pytest.fixture
def app():
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    return at


def test_app_runs_without_exception(app):
    assert not app.exception


def test_shows_four_kpis_and_synthetic_notice(app):
    assert [m.label for m in app.metric] == ["Revenue", "Orders", "Average order", "Discount given"]
    assert any("SYNTHETIC" in i.value for i in app.info)


def test_total_kpis_match_the_data(app):
    values = {m.label: m.value for m in app.metric}
    assert values["Orders"] == "12,635"
    assert values["Revenue"] == "249.2 M XAF"


def test_region_filter_reduces_orders(app):
    app.multiselect[0].select("Douala").run()
    assert not app.exception
    orders = int(next(m.value for m in app.metric if m.label == "Orders").replace(",", ""))
    assert 0 < orders < 12635


def test_filters_with_no_match_show_a_warning_not_a_crash(app):
    # With seed 42 this combination has zero orders (checked against the generated data).
    app.multiselect[0].select("Garoua")
    app.multiselect[1].select("WhatsApp")
    app.multiselect[2].select("Household")
    app.multiselect[3].select("Wholesale")
    app.run()
    assert not app.exception
    assert any("No orders match" in w.value for w in app.warning)
    assert len(app.metric) == 0


def test_seed_changes_the_data(app):
    before = next(m.value for m in app.metric if m.label == "Revenue")
    app.number_input[0].set_value(7).run()
    assert not app.exception
    assert next(m.value for m in app.metric if m.label == "Revenue") != before
