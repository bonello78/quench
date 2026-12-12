"""Calcoli puri."""

from custom_components.quench import calc


def test_units():
    assert calc.to_minutes(6, "mm", 12) == 30
    assert calc.from_minutes(30, "mm", 12) == 6
    assert calc.to_minutes(10, "min", None) == 10
    assert calc.to_minutes(6, "mm", None) is None
    assert calc.rain_in_unit(4, "mm", None) == 4
    assert calc.rain_in_unit(4, "min", 8) == 30
    assert calc.rain_in_unit(4, "min", None) == 0


def test_weekly_need():
    assert calc.weekly_need("mm_week", 20, "mm", 12, None) == 20
    assert calc.weekly_need("mm_week", 20, "min", 10, None) == 120
    assert calc.weekly_need("min_day", 10, "min", None, None) == 70
    assert calc.weekly_need("min_day", 10, "mm", 12, None) == 14
    assert calc.weekly_need("multiplier", 1.5, "mm", 12, 20) == 30
    assert calc.weekly_need("multiplier", 1.5, "mm", 12, None) is None


def test_balance():
    b = calc.balance(20, 5, 3)
    assert b.residual == 12 and round(b.coverage) == 40
    b = calc.balance(20, 15, 10)
    assert b.residual == 0 and b.coverage == 125
    assert calc.balance(None, 1, 1).coverage is None


def _decide(**kw):
    base = dict(
        winter=False, paused=False, area_enabled=True, rain_forecast=None,
        rain_skip_threshold=3, residual=6, unit="mm", rate=12,
        min_duration=2, max_duration=60,
    )
    base.update(kw)
    return calc.decide(**base)


def test_decide_order():
    assert _decide().reason == "run" and _decide().minutes == 30
    assert _decide(winter=True).reason == "winter"
    assert _decide(winter=True, paused=True, area_enabled=False).reason == "winter"
    assert _decide(paused=True).reason == "paused"
    assert _decide(area_enabled=False).reason == "area_disabled"
    assert _decide(rain_forecast=5).reason == "rain_forecast"
    assert _decide(rain_forecast=5, rain_skip_threshold=0).reason == "run"
    assert _decide(residual=0).reason == "covered"
    assert _decide(residual=0.2).reason == "below_min"
    assert _decide(residual=None).reason == "no_data"
    assert _decide(residual=50).minutes == 60  # tetto di sicurezza
