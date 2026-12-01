"""Deterministic Chapter 2-3 calculators for Kinh te chinh tri Mac - Lenin (Bo GD&DT 2021)."""

from __future__ import annotations

from decimal import Decimal
import math
from typing import Any


def _dec(val: float) -> Decimal:
    return Decimal(str(val))


def _num(value: Any, name: str, *, positive: bool = False, non_negative: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    num = float(value)
    if not math.isfinite(num):
        raise ValueError(f"{name} must be finite")
    if positive and num <= 0:
        raise ValueError(f"{name} must be positive")
    if non_negative and num < 0:
        raise ValueError(f"{name} must be non-negative")
    return num


def _rnd(val: float) -> float:
    rounded = round(val, 4)
    return 0.0 if rounded == 0 else rounded


def calc_labor_value(
    unit_value: float,
    productivity_factor: float = 1.0,
    intensity_factor: float = 1.0,
    base_quantity: float = 1.0,
) -> dict[str, Any]:
    """Compute unit value and total value under NSLD and CDLD changes (Ch. 2, P37-P38)."""
    uv = _num(unit_value, "unit_value", positive=True)
    pf = _num(productivity_factor, "productivity_factor", positive=True)
    inf = _num(intensity_factor, "intensity_factor", positive=True)
    qty = _num(base_quantity, "base_quantity", positive=True)

    base_total = uv * qty
    new_uv = uv / pf
    new_qty = qty * pf * inf
    new_total = new_uv * new_qty

    return {
        "formula": "new_unit_value = unit_value / NSLD_factor; new_total_value = base_total_value * CDLD_factor",
        "base_unit_value": _rnd(uv),
        "base_quantity": _rnd(qty),
        "base_total_value": _rnd(base_total),
        "productivity_factor": _rnd(pf),
        "intensity_factor": _rnd(inf),
        "new_unit_value": _rnd(new_uv),
        "new_quantity": _rnd(new_qty),
        "new_total_value": _rnd(new_total),
        "steps": [
            f"NSLD factor={_rnd(pf)} scales unit value inversely: {_rnd(uv)} / {_rnd(pf)} = {_rnd(new_uv)}",
            f"CDLD factor={_rnd(inf)} leaves unit value unchanged and scales quantity: {_rnd(qty)} * {_rnd(pf)} * {_rnd(inf)} = {_rnd(new_qty)}",
            f"New total value = {_rnd(new_uv)} * {_rnd(new_qty)} = {_rnd(new_total)}",
        ],
    }


def calc_money_circulation(
    pq: float,
    g1: float = 0.0,
    g2: float = 0.0,
    g3: float = 0.0,
    velocity: float = 1.0,
    actual_money: float | None = None,
) -> dict[str, Any]:
    """Compute required money in circulation M = (P.Q - (G1 + G2) + G3) / V (Ch. 2, P62-P63)."""
    pq_val = _num(pq, "pq", non_negative=True)
    g1_val = _num(g1, "g1", non_negative=True)
    g2_val = _num(g2, "g2", non_negative=True)
    g3_val = _num(g3, "g3", non_negative=True)
    vel_val = _num(velocity, "velocity", positive=True)

    numerator_dec = _dec(pq_val) - (_dec(g1_val) + _dec(g2_val)) + _dec(g3_val)
    if numerator_dec < 0:
        raise ValueError("pq + g3 must be greater than or equal to g1 + g2")
    numerator = float(numerator_dec)
    required = float(numerator_dec / _dec(vel_val))

    out: dict[str, Any] = {
        "formula": "M = (P.Q - (G1 + G2) + G3) / V",
        "pq": _rnd(pq_val),
        "g1": _rnd(g1_val),
        "g2": _rnd(g2_val),
        "g3": _rnd(g3_val),
        "velocity": _rnd(vel_val),
        "required_money": _rnd(required),
        "steps": [
            f"Net cash transaction volume = {_rnd(pq_val)} - ({_rnd(g1_val)} + {_rnd(g2_val)}) + {_rnd(g3_val)} = {_rnd(numerator)}",
            f"Required money M = {_rnd(numerator)} / {_rnd(vel_val)} = {_rnd(required)}",
        ],
    }
    if actual_money is not None:
        act = _num(actual_money, "actual_money", non_negative=True)
        out["actual_money"] = _rnd(act)
        if required > 0:
            ratio = act / required
            out["money_to_required_ratio"] = _rnd(ratio)
            out["steps"].append(f"Actual / Required ratio = {_rnd(act)} / {_rnd(required)} = {_rnd(ratio)}")
    return out


def calc_surplus_value(
    c: float | None = None,
    v: float | None = None,
    m: float | None = None,
    m_prime_pct: float | None = None,
    t: float | None = None,
    t_prime: float | None = None,
    gross_value: float | None = None,
    organic_ratio: float | None = None,
    delta_workday: float = 0.0,
    labor_value_change_pct: float = 0.0,
) -> dict[str, Any]:
    """Compute forward, inverse, and workday-shift surplus-value metrics (Ch. 3, P83, P89-P91)."""
    dw = _num(delta_workday, "delta_workday")
    lv_pct = _num(labor_value_change_pct, "labor_value_change_pct")
    out: dict[str, Any] = {"formula": "G = c + v + m; m' = (m/v)*100% = (t'/t)*100%; M = m'*V", "steps": []}

    if gross_value is not None:
        if (
            c is not None
            or v is not None
            or m is not None
            or t is not None
            or t_prime is not None
            or dw != 0.0
            or lv_pct != 0.0
        ):
            raise ValueError("Cannot combine inverse gross_value mode with direct capital, time, or shift parameters")
        if organic_ratio is None or m_prime_pct is None:
            raise ValueError("Inverse solve from gross_value requires organic_ratio and m_prime_pct")
        g_val = _num(gross_value, "gross_value", positive=True)
        org = _num(organic_ratio, "organic_ratio", non_negative=True)
        mp = _num(m_prime_pct, "m_prime_pct", non_negative=True)
        denom = org + 1.0 + (mp / 100.0)
        v_val = g_val / denom
        c_val = org * v_val
        m_val = v_val * (mp / 100.0)
        out.update(
            {
                "c": _rnd(c_val),
                "v": _rnd(v_val),
                "m": _rnd(m_val),
                "k": _rnd(c_val + v_val),
                "G": _rnd(g_val),
                "organic_ratio": _rnd(org),
                "m_prime_pct": _rnd(mp),
                "p_prime_pct": _rnd((m_val / (c_val + v_val)) * 100.0),
            }
        )
        out["steps"].append(
            f"G = v*(c/v + 1 + m'/100) => v = {_rnd(g_val)} / {_rnd(denom)} = {_rnd(v_val)}, c = {_rnd(c_val)}, m = {_rnd(m_val)}"
        )
        return out

    if c is not None and v is None:
        raise ValueError("c requires v")
    if t is None and t_prime is not None:
        raise ValueError("t_prime requires t")
    if (dw != 0.0 or lv_pct != 0.0) and t is None:
        raise ValueError("delta_workday and labor_value_change_pct require t (and t_prime or m_prime_pct)")

    has_capital = v is not None
    has_time = t is not None

    if not has_capital and not has_time:
        raise ValueError("Provide either (v and m/m_prime_pct), (t and t_prime/m_prime_pct), or (gross_value, organic_ratio, m_prime_pct)")

    mp_time: float | None = None
    if has_time:
        t_val = _num(t, "t", positive=True)
        if t_prime is not None:
            tp_val = _num(t_prime, "t_prime", non_negative=True)
            mp_time = (tp_val / t_val) * 100.0
            if m_prime_pct is not None:
                mp_arg = _num(m_prime_pct, "m_prime_pct", non_negative=True)
                if not math.isclose(mp_time, mp_arg, rel_tol=1e-6, abs_tol=1e-6):
                    raise ValueError("Conflicting t_prime and m_prime_pct values")
        elif m_prime_pct is not None:
            mp_time = _num(m_prime_pct, "m_prime_pct", non_negative=True)
            tp_val = t_val * (mp_time / 100.0)
        else:
            raise ValueError("t requires either t_prime or m_prime_pct")

        workday_dec = _dec(t_val) + _dec(tp_val)
        workday = float(workday_dec)
        out.update(
            {
                "t": _rnd(t_val),
                "t_prime": _rnd(tp_val),
                "workday": _rnd(workday),
                "m_prime_pct": _rnd(mp_time),
            }
        )
        out["steps"].append(f"Initial workday = {_rnd(t_val)} + {_rnd(tp_val)} = {_rnd(workday)}, m' = {_rnd(mp_time)}%")

        if dw != 0.0 or lv_pct != 0.0:
            factor_dec = Decimal("1") + (_dec(lv_pct) / Decimal("100"))
            if factor_dec <= 0:
                raise ValueError("labor_value_change_pct cannot be <= -100")
            new_t_dec = _dec(t_val) * factor_dec
            new_workday_dec = workday_dec + _dec(dw)
            new_tp_dec = new_workday_dec - new_t_dec
            if new_tp_dec < 0:
                raise ValueError("Resulting surplus labor time new_t_prime cannot be negative")
            new_t = float(new_t_dec)
            new_workday = float(new_workday_dec)
            new_tp = float(new_tp_dec)
            new_mp = float((new_tp_dec / new_t_dec) * Decimal("100"))
            out["shifted"] = {
                "new_workday": _rnd(new_workday),
                "new_t": _rnd(new_t),
                "new_t_prime": _rnd(new_tp),
                "new_m_prime_pct": _rnd(new_mp),
            }
            out["steps"].append(
                f"After workday delta={_rnd(dw)} and labor-value change={_rnd(lv_pct)}%: "
                f"new_t={_rnd(new_t)}, new_t'={_rnd(new_tp)}, new_m'={_rnd(new_mp)}%"
            )

    if has_capital:
        v_val = _num(v, "v", positive=True)
        if m is not None:
            m_val = _num(m, "m", non_negative=True)
            mp_val = (m_val / v_val) * 100.0
            if m_prime_pct is not None:
                mp_arg = _num(m_prime_pct, "m_prime_pct", non_negative=True)
                if not math.isclose(mp_val, mp_arg, rel_tol=1e-6, abs_tol=1e-6):
                    raise ValueError("Conflicting m and m_prime_pct values")
        elif m_prime_pct is not None:
            mp_val = _num(m_prime_pct, "m_prime_pct", non_negative=True)
            m_val = v_val * (mp_val / 100.0)
        elif mp_time is not None:
            mp_val = mp_time
            m_val = v_val * (mp_val / 100.0)
        else:
            raise ValueError("v requires either m, m_prime_pct, or (t and t_prime)")

        if mp_time is not None and not math.isclose(mp_val, mp_time, rel_tol=1e-6, abs_tol=1e-6):
            raise ValueError("Conflicting m' between capital inputs (m/v) and time inputs (t'/t)")

        out["v"] = _rnd(v_val)
        out["m"] = _rnd(m_val)
        out["m_prime_pct"] = _rnd(mp_val)
        out["M"] = _rnd(m_val)
        out["steps"].append(f"m' = ({_rnd(m_val)} / {_rnd(v_val)}) * 100% = {_rnd(mp_val)}%")

        if c is not None:
            c_val = _num(c, "c", non_negative=True)
            k_val = c_val + v_val
            g_val = k_val + m_val
            out["c"] = _rnd(c_val)
            out["k"] = _rnd(k_val)
            out["G"] = _rnd(g_val)
            out["organic_ratio"] = _rnd(c_val / v_val)
            if k_val > 0:
                out["p_prime_pct"] = _rnd((m_val / k_val) * 100.0)
            out["steps"].append(f"G = {_rnd(c_val)} + {_rnd(v_val)} + {_rnd(m_val)} = {_rnd(g_val)}")

    return out


def calc_capital_turnover(
    cycle_months: float | None = None,
    year_months: float = 12.0,
    fixed_capital: float | None = None,
    fixed_life_years: float | None = None,
    circulating_capital: float | None = None,
    circulating_cycle_months: float | None = None,
) -> dict[str, Any]:
    """Compute capital turnover rate n = CH / ch and annual fixed/circulating value turnover (Ch. 3, P87)."""
    ch_year = _num(year_months, "year_months", positive=True)
    out: dict[str, Any] = {"formula": "n = CH / ch", "year_months": _rnd(ch_year), "steps": []}

    if cycle_months is not None:
        ch_cycle = _num(cycle_months, "cycle_months", positive=True)
        n_val = ch_year / ch_cycle
        out["cycle_months"] = _rnd(ch_cycle)
        out["n"] = _rnd(n_val)
        out["steps"].append(f"n = {_rnd(ch_year)} / {_rnd(ch_cycle)} = {_rnd(n_val)}")

    has_fixed = fixed_capital is not None or fixed_life_years is not None
    has_circ = circulating_capital is not None or circulating_cycle_months is not None
    if not (cycle_months is not None or has_fixed or has_circ):
        raise ValueError("Provide cycle_months or fixed/circulating capital parameters")

    ann_fixed = 0.0
    ann_circ = 0.0
    adv_total = 0.0

    if has_fixed:
        if fixed_capital is None or fixed_life_years is None:
            raise ValueError("fixed_capital and fixed_life_years must be provided together")
        fc = _num(fixed_capital, "fixed_capital", non_negative=True)
        fly = _num(fixed_life_years, "fixed_life_years", positive=True)
        ann_fixed = fc / fly
        adv_total += fc
        out["fixed_capital"] = _rnd(fc)
        out["fixed_life_years"] = _rnd(fly)
        out["annual_fixed_depreciation"] = _rnd(ann_fixed)
        out["steps"].append(f"Annual fixed depreciation = {_rnd(fc)} / {_rnd(fly)} = {_rnd(ann_fixed)}")

    if has_circ:
        if circulating_capital is None or circulating_cycle_months is None:
            raise ValueError("circulating_capital and circulating_cycle_months must be provided together")
        cc = _num(circulating_capital, "circulating_capital", non_negative=True)
        ccm = _num(circulating_cycle_months, "circulating_cycle_months", positive=True)
        circ_n = ch_year / ccm
        ann_circ = cc * circ_n
        adv_total += cc
        out["circulating_capital"] = _rnd(cc)
        out["circulating_n"] = _rnd(circ_n)
        out["annual_circulating_turnover"] = _rnd(ann_circ)
        out["steps"].append(f"Annual circulating turnover = {_rnd(cc)} * ({_rnd(ch_year)}/{_rnd(ccm)}) = {_rnd(ann_circ)}")

    if has_fixed or has_circ:
        total_ann = ann_fixed + ann_circ
        out["total_annual_capital_turnover"] = _rnd(total_ann)
        out["total_advanced_capital"] = _rnd(adv_total)
        if adv_total > 0:
            out["avg_annual_turns"] = _rnd(total_ann / adv_total)

    return out


def calc_profit_rate(
    sectors: list[dict[str, Any]] | None = None,
    c: float | None = None,
    v: float | None = None,
    m: float | None = None,
    p: float | None = None,
) -> dict[str, Any]:
    """Compute profit rate p' = p/(c+v)*100%, multi-sector average profit rate, and GCSX = k + p_bar (Ch. 3, P101-P105)."""
    if sectors is not None:
        if c is not None or v is not None or m is not None or p is not None:
            raise ValueError("Cannot combine multi-sector sectors mode with single-firm c, v, m, or p")
        if not isinstance(sectors, list) or not sectors:
            raise ValueError("sectors must be a non-empty list of sector dicts")
        parsed: list[dict[str, Any]] = []
        raw_ks: list[Decimal] = []
        total_k_dec = Decimal("0")
        total_p_dec = Decimal("0")
        for idx, item in enumerate(sectors, start=1):
            if not isinstance(item, dict):
                raise ValueError(f"sectors[{idx}] must be an object")
            c_val = _num(item.get("c"), f"sectors[{idx}].c", non_negative=True)
            v_val = _num(item.get("v"), f"sectors[{idx}].v", non_negative=True)
            k_dec = _dec(c_val) + _dec(v_val)
            if k_dec <= 0:
                raise ValueError(f"sectors[{idx}] requires c + v > 0")
            raw_m = item.get("m")
            raw_p_explicit = item.get("p")
            if raw_m is not None and raw_p_explicit is not None:
                m_chk = _num(raw_m, f"sectors[{idx}].m", non_negative=True)
                p_chk = _num(raw_p_explicit, f"sectors[{idx}].p", non_negative=True)
                if not math.isclose(m_chk, p_chk, rel_tol=1e-6, abs_tol=1e-6):
                    raise ValueError(f"sectors[{idx}] has conflicting m and p values")
            raw_p = raw_p_explicit if raw_p_explicit is not None else raw_m
            p_val = _num(raw_p, f"sectors[{idx}].m", non_negative=True)
            p_dec = _dec(p_val)
            total_k_dec += k_dec
            total_p_dec += p_dec
            raw_ks.append(k_dec)
            parsed.append(
                {
                    "name": str(item.get("name") or f"Sector {idx}"),
                    "c": _rnd(c_val),
                    "v": _rnd(v_val),
                    "k": _rnd(float(k_dec)),
                    "profit": _rnd(p_val),
                    "sector_p_prime_pct": _rnd(float((p_dec / k_dec) * Decimal("100"))),
                }
            )
        avg_ratio_dec = total_p_dec / total_k_dec
        avg_rate = float(avg_ratio_dec * Decimal("100"))
        for sec, k_dec in zip(parsed, raw_ks):
            avg_profit_dec = k_dec * avg_ratio_dec
            prod_price_dec = k_dec + avg_profit_dec
            sec["avg_profit"] = _rnd(float(avg_profit_dec))
            sec["production_price"] = _rnd(float(prod_price_dec))
        return {
            "formula": "p'_bar = (sum(p) / sum(c+v)) * 100%; p_bar = p'_bar * K; GCSX = k + p_bar",
            "total_capital": _rnd(float(total_k_dec)),
            "total_profit": _rnd(float(total_p_dec)),
            "avg_profit_rate_pct": _rnd(avg_rate),
            "sectors": parsed,
            "steps": [f"p'_bar = ({_rnd(float(total_p_dec))} / {_rnd(float(total_k_dec))}) * 100% = {_rnd(avg_rate)}%"],
        }

    if c is None or v is None or (m is None and p is None):
        raise ValueError("Provide sectors list or single-firm c, v, and m/p")
    c_val = _num(c, "c", non_negative=True)
    v_val = _num(v, "v", non_negative=True)
    if m is not None and p is not None:
        m_chk = _num(m, "m", non_negative=True)
        p_chk = _num(p, "p", non_negative=True)
        if not math.isclose(m_chk, p_chk, rel_tol=1e-6, abs_tol=1e-6):
            raise ValueError("Conflicting m and p values in single-firm profit_rate mode")
    k_val = float(_dec(c_val) + _dec(v_val))
    if k_val <= 0:
        raise ValueError("c + v must be positive")
    p_val = _num(p if p is not None else m, "p", non_negative=True)
    p_prime = (p_val / k_val) * 100.0
    out: dict[str, Any] = {
        "formula": "k = c + v; p' = (p / (c + v)) * 100%",
        "c": _rnd(c_val),
        "v": _rnd(v_val),
        "k": _rnd(k_val),
        "profit": _rnd(p_val),
        "p_prime_pct": _rnd(p_prime),
        "steps": [f"k = {_rnd(k_val)}; p' = ({_rnd(p_val)} / {_rnd(k_val)}) * 100% = {_rnd(p_prime)}%"],
    }
    if v_val > 0:
        out["organic_ratio"] = _rnd(c_val / v_val)
    return out


def calc_interest_share(
    loan_capital: float | None = None,
    interest: float | None = None,
    rent: float | None = None,
    deposit_rate_pct: float | None = None,
    dividend: float | None = None,
) -> dict[str, Any]:
    """Compute interest rate z' = z/TBCV*100%, land price, and dividend capitalization (Ch. 3, P107, P109)."""
    has_interest = loan_capital is not None or interest is not None
    has_land = rent is not None
    has_share = dividend is not None
    if not (has_interest or has_land or has_share):
        raise ValueError("Provide (loan_capital, interest), (rent, deposit_rate_pct), or (dividend, deposit_rate_pct)")

    out: dict[str, Any] = {
        "formula": "z' = (z / TBCV) * 100%; Land price = Rent / deposit_rate; Share price = Dividend / deposit_rate",
        "steps": [],
    }

    if has_interest:
        if loan_capital is None or interest is None:
            raise ValueError("loan_capital and interest must be provided together")
        lc = _num(loan_capital, "loan_capital", positive=True)
        intr = _num(interest, "interest", non_negative=True)
        z_prime = (intr / lc) * 100.0
        out["loan_capital"] = _rnd(lc)
        out["interest"] = _rnd(intr)
        out["interest_rate_pct"] = _rnd(z_prime)
        out["steps"].append(f"z' = ({_rnd(intr)} / {_rnd(lc)}) * 100% = {_rnd(z_prime)}%")

    if has_land or has_share:
        if deposit_rate_pct is None:
            raise ValueError("deposit_rate_pct is required to capitalize rent or dividend")
        rate_pct = _num(deposit_rate_pct, "deposit_rate_pct", positive=True)
        rate_dec = rate_pct / 100.0
        out["deposit_rate_pct"] = _rnd(rate_pct)
        if has_land:
            rent_val = _num(rent, "rent", non_negative=True)
            land_price = rent_val / rate_dec
            out["rent"] = _rnd(rent_val)
            out["land_price"] = _rnd(land_price)
            out["steps"].append(f"Land price = {_rnd(rent_val)} / {_rnd(rate_dec)} = {_rnd(land_price)}")
        if has_share:
            div_val = _num(dividend, "dividend", non_negative=True)
            share_price = div_val / rate_dec
            out["dividend"] = _rnd(div_val)
            out["share_price"] = _rnd(share_price)
            out["steps"].append(f"Share price = {_rnd(div_val)} / {_rnd(rate_dec)} = {_rnd(share_price)}")

    return out
