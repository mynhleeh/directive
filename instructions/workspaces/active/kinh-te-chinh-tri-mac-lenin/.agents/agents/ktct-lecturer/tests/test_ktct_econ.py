"""Unit tests for KTCT Chapter 2-3 deterministic economic calculators."""

from __future__ import annotations

import math

import pytest

import econ_calc


def test_labor_value_and_money_circulation_formula_and_clearing_sign():
    lv = econ_calc.calc_labor_value(unit_value=10.0, productivity_factor=2.0, intensity_factor=1.5, base_quantity=100.0)
    assert lv["new_unit_value"] == 5.0
    assert lv["new_quantity"] == 300.0
    assert lv["new_total_value"] == 1500.0

    mc = econ_calc.calc_money_circulation(pq=1000.0, g1=200.0, g2=150.0, g3=50.0, velocity=5.0, actual_money=280.0)
    assert mc["required_money"] == 140.0
    assert mc["money_to_required_ratio"] == 2.0


def test_surplus_value_combined_shift_and_error_guards():
    sv = econ_calc.calc_surplus_value(t=4.0, t_prime=4.0, delta_workday=1.0, labor_value_change_pct=-25.0)
    assert sv["m_prime_pct"] == 100.0
    assert sv["shifted"]["new_workday"] == 9.0
    assert sv["shifted"]["new_t"] == 3.0
    assert sv["shifted"]["new_t_prime"] == 6.0
    assert sv["shifted"]["new_m_prime_pct"] == 200.0

    inv = econ_calc.calc_surplus_value(gross_value=600.0, organic_ratio=4.0, m_prime_pct=100.0)
    assert (inv["c"], inv["v"], inv["m"], inv["G"]) == (400.0, 100.0, 100.0, 600.0)

    for bad_fn in [
        lambda: econ_calc.calc_money_circulation(pq=100.0, velocity=0.0),
        lambda: econ_calc.calc_surplus_value(c=100.0, v=0.0, m=50.0),
        lambda: econ_calc.calc_surplus_value(t=4.0, t_prime=4.0, labor_value_change_pct=-100.0),
        lambda: econ_calc.calc_surplus_value(v=True, m=10.0),  # type: ignore[arg-type]
    ]:
        with pytest.raises(ValueError):
            bad_fn()


def test_turnover_profit_rate_and_interest_land_price():
    to = econ_calc.calc_capital_turnover(
        cycle_months=3.0,
        fixed_capital=1200.0,
        fixed_life_years=10.0,
        circulating_capital=300.0,
        circulating_cycle_months=3.0,
    )
    assert to["n"] == 4.0
    assert to["annual_fixed_depreciation"] == 120.0
    assert to["annual_circulating_turnover"] == 1200.0
    assert to["total_annual_capital_turnover"] == 1320.0

    pr = econ_calc.calc_profit_rate(
        sectors=[{"name": "Nganh 1", "c": 80.0, "v": 20.0, "m": 20.0}, {"name": "Nganh 2", "c": 60.0, "v": 40.0, "m": 40.0}]
    )
    assert pr["avg_profit_rate_pct"] == 30.0
    assert pr["sectors"][0]["production_price"] == 130.0
    assert pr["sectors"][1]["production_price"] == 130.0

    it = econ_calc.calc_interest_share(loan_capital=1000.0, interest=60.0, rent=50.0, deposit_rate_pct=5.0, dividend=12.0)
    assert it["interest_rate_pct"] == 6.0
    assert it["land_price"] == 1000.0
    assert it["share_price"] == 240.0

    with pytest.raises(ValueError):
        econ_calc.calc_interest_share(rent=50.0, deposit_rate_pct=0.0)


def test_econ_calc_param_conflicts_and_float_boundaries():
    for bad_fn in [
        lambda: econ_calc.calc_surplus_value(v=100.0, m=100.0, delta_workday=2.0),
        lambda: econ_calc.calc_surplus_value(v=100.0, m=100.0, labor_value_change_pct=-25.0),
        lambda: econ_calc.calc_surplus_value(gross_value=600.0, organic_ratio=4.0, m_prime_pct=100.0, c=400.0),
        lambda: econ_calc.calc_surplus_value(c=80.0, t=4.0, t_prime=4.0),
        lambda: econ_calc.calc_surplus_value(v=100.0, m=100.0, m_prime_pct=200.0),
        lambda: econ_calc.calc_surplus_value(v=100.0, m=100.0, t=4.0, t_prime=6.0),
        lambda: econ_calc.calc_profit_rate(sectors=[{"c": 80.0, "v": 20.0, "m": 20.0}], c=10.0, v=10.0, m=5.0),
        lambda: econ_calc.calc_profit_rate(c=80.0, v=20.0, m=10.0, p=20.0),
        lambda: econ_calc.calc_labor_value(unit_value=math.nan),
        lambda: econ_calc.calc_money_circulation(pq=math.inf, velocity=1.0),
    ]:
        with pytest.raises(ValueError):
            bad_fn()

    derived = econ_calc.calc_surplus_value(c=80.0, v=20.0, t=4.0, t_prime=4.0)
    assert (derived["m"], derived["G"], derived["m_prime_pct"]) == (20.0, 120.0, 100.0)

    fwd = econ_calc.calc_surplus_value(c=80.0, v=20.0, m=20.0)
    assert (fwd["k"], fwd["G"], fwd["p_prime_pct"]) == (100.0, 120.0, 20.0)
    sf_pr = econ_calc.calc_profit_rate(c=80.0, v=20.0, p=20.0)
    assert (sf_pr["k"], sf_pr["p_prime_pct"], sf_pr["organic_ratio"]) == (100.0, 20.0, 4.0)

    mc_exact = econ_calc.calc_money_circulation(pq=0.3, g1=0.1, g2=0.2, velocity=2.0)
    assert mc_exact["required_money"] == 0.0

    sv_exact = econ_calc.calc_surplus_value(t=0.3, t_prime=0.6, delta_workday=-0.3, labor_value_change_pct=100.0)
    assert sv_exact["shifted"]["new_t"] == 0.6
    assert sv_exact["shifted"]["new_t_prime"] == 0.0
    assert sv_exact["shifted"]["new_m_prime_pct"] == 0.0

    pr_unrounded = econ_calc.calc_profit_rate(
        sectors=[{"c": 0.33334, "v": 0.0, "m": 0.33334}, {"c": 0.66666, "v": 0.0, "m": 1.66666}]
    )
    assert pr_unrounded["avg_profit_rate_pct"] == 200.0
    assert pr_unrounded["sectors"][0]["production_price"] == 1.0
