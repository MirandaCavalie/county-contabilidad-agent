"""Tests parametrizados contra el ground truth (`ground_truth/casos.yaml`).

El YAML es la verdad absoluta, verificada a mano contra la normativa. Cada caso
se corre contra el motor (`src/engine`) y se compara con `Decimal` exacto. Si un
caso falla, se investiga el motor o el cálculo manual — NO se ajusta el expected
para que pase (ver cabecera de casos.yaml).
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest
import yaml

from src.config.tax_params import DeductibleExpenseType, get_tax_params
from src.engine.annual_tax import compute_annual_tax
from src.engine.monthly_payment import compute_monthly_payment
from src.engine.obligations import summarize_obligations
from src.engine.projection import compute_projection
from src.engine.retentions import compute_retention
from src.engine.suspension import suspension_advice
from src.models.income import AnnualIncome, DeductibleExpense
from src.models.taxpayer import TaxpayerProfile

_CASOS_PATH = Path(__file__).resolve().parent.parent / "ground_truth" / "casos.yaml"


def _load_cases() -> list[dict]:
    with _CASOS_PATH.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


ALL_CASES = _load_cases()


def _by_tipo(tipo: str) -> list[dict]:
    return [c for c in ALL_CASES if c["tipo"] == tipo]


def _ids(cases: list[dict]) -> list[str]:
    return [c["id"] for c in cases]


def _D(value) -> Decimal:
    """Convierte el valor del YAML a Decimal sin pasar por float."""
    return Decimal(str(value))


# --- Sanidad del dataset --------------------------------------------------


def test_dataset_no_vacio_e_ids_unicos():
    assert len(ALL_CASES) >= 40, "El ground truth debe ser exhaustivo."
    ids = [c["id"] for c in ALL_CASES]
    assert len(ids) == len(set(ids)), "Hay ids duplicados en el ground truth."
    for c in ALL_CASES:
        assert c.get("verificacion_manual"), f"Falta verificacion_manual en {c['id']}"
        assert c.get("fuente"), f"Falta fuente en {c['id']}"


# --- Cálculo anual --------------------------------------------------------

_ANUAL = _by_tipo("anual")


def _build_annual_income(case: dict) -> AnnualIncome:
    raw = dict(case["inputs"])
    expenses = [
        DeductibleExpense(
            expense_type=DeductibleExpenseType(e["expense_type"]),
            amount_paid=_D(e["amount_paid"]),
            bancarizado=e.get("bancarizado", False),
        )
        for e in raw.pop("deductible_expenses", [])
    ]
    decimal_fields = (
        "gross_33a",
        "gross_33b",
        "fifth_category_net",
        "donations",
        "itf_paid",
        "retentions_total",
        "payments_on_account_total",
    )
    kwargs = {k: _D(v) for k, v in raw.items() if k in decimal_fields}
    return AnnualIncome(year=case["año_fiscal"], deductible_expenses=expenses, **kwargs)


@pytest.mark.parametrize("case", _ANUAL, ids=_ids(_ANUAL))
def test_anual(case: dict):
    result = compute_annual_tax(_build_annual_income(case))
    exp = case["expected"]
    actual = {
        "deduccion_20": result.deduction_20,
        "deduccion_20_capped": result.deduction_20_capped,
        "renta_neta_4ta": result.net_income_4ta,
        "net_work_income": result.net_work_income,
        "deduccion_7uit": result.deduction_7uit,
        "deduccion_3uit": result.deduction_3uit,
        "renta_neta_imponible": result.taxable_income,
        "impuesto_calculado": result.computed_tax,
        "saldo": result.balance,
        "obligado_dj_anual": result.must_declare_annual,
    }
    diffs = []
    for key, expected_value in exp.items():
        got = actual[key]
        want = expected_value if isinstance(expected_value, bool) else _D(expected_value)
        if got != want:
            diffs.append(f"  {key}: esperado {want!r}, obtenido {got!r}")
    assert not diffs, f"[{case['id']}] discrepancias:\n" + "\n".join(diffs)


# --- Retención de un recibo ----------------------------------------------

_RET = _by_tipo("retencion")


@pytest.mark.parametrize("case", _RET, ids=_ids(_RET))
def test_retencion(case: dict):
    params = get_tax_params(case["año_fiscal"])
    inp = case["inputs"]
    res = compute_retention(
        _D(inp["receipt_amount"]),
        params,
        has_active_suspension=inp.get("has_active_suspension", False),
    )
    exp = case["expected"]
    assert res.retention == _D(exp["retention"]), case["id"]
    assert res.applied is exp["applied"], case["id"]


# --- Pago a cuenta mensual ------------------------------------------------

_PAC = _by_tipo("pago_cuenta")


@pytest.mark.parametrize("case", _PAC, ids=_ids(_PAC))
def test_pago_cuenta(case: dict):
    params = get_tax_params(case["año_fiscal"])
    inp = case["inputs"]
    res = compute_monthly_payment(
        _D(inp["gross_income"]),
        _D(inp["retentions"]),
        params,
        month=inp["month"],
        profile=TaxpayerProfile(inp["profile"]),
    )
    exp = case["expected"]
    assert res.gross_tax == _D(exp["gross_tax"]), f"{case['id']} gross_tax"
    assert res.payment_due == _D(exp["payment_due"]), f"{case['id']} payment_due"
    assert res.is_obligated is exp["is_obligated"], f"{case['id']} is_obligated"


# --- Obligaciones ---------------------------------------------------------

_OBL = _by_tipo("obligaciones")


@pytest.mark.parametrize("case", _OBL, ids=_ids(_OBL))
def test_obligaciones(case: dict):
    params = get_tax_params(case["año_fiscal"])
    inp = case["inputs"]
    res = summarize_obligations(
        monthly_income=_D(inp["monthly_income"]),
        projected_annual_income=_D(inp["projected_annual_income"]),
        annual_gross=_D(inp["annual_gross"]),
        profile=TaxpayerProfile(inp["profile"]),
        params=params,
    )
    exp = case["expected"]
    assert res.must_declare_monthly is exp["must_declare_monthly"], f"{case['id']} mensual"
    assert res.must_declare_annual is exp["must_declare_annual"], f"{case['id']} anual"
    assert res.can_request_suspension is exp["can_request_suspension"], f"{case['id']} susp"


# --- Asesor de suspensión de retenciones ---------------------------------

_SUSP = _by_tipo("suspension")


@pytest.mark.parametrize("case", _SUSP, ids=_ids(_SUSP))
def test_suspension(case: dict):
    params = get_tax_params(case["año_fiscal"])
    inp = case["inputs"]
    res = suspension_advice(
        params=params,
        profile=TaxpayerProfile(inp["profile"]),
        projected_annual_income=_D(inp["projected_annual_income"]),
        income_received_so_far=_D(inp.get("income_received_so_far", 0)),
        retentions_so_far=_D(inp.get("retentions_so_far", 0)),
        fifth_category_net=_D(inp.get("fifth_category_net", 0)),
    )
    exp = case["expected"]
    actual = {
        "qualifies": res.qualifies,
        "estimated_annual_tax": res.estimated_annual_tax,
        "projected_future_retention": res.projected_future_retention,
        "projected_total_retention": res.projected_total_retention,
        "projected_saldo_a_favor": res.projected_saldo_a_favor,
        "already_overpaid": res.already_overpaid,
        "cash_savings_by_suspending": res.cash_savings_by_suspending,
        "recommendation": res.recommendation.value,
    }
    diffs = []
    for key, expected_value in exp.items():
        got = actual[key]
        if isinstance(expected_value, bool) or isinstance(expected_value, str):
            want = expected_value
        else:
            want = _D(expected_value)
        if got != want:
            diffs.append(f"  {key}: esperado {want!r}, obtenido {got!r}")
    assert not diffs, f"[{case['id']}] discrepancias:\n" + "\n".join(diffs)


# --- Proyección "sin sorpresas" (F4) -------------------------------------

_PROJ = _by_tipo("projection")


@pytest.mark.parametrize("case", _PROJ, ids=_ids(_PROJ))
def test_projection(case: dict):
    params = get_tax_params(case["año_fiscal"])
    inp = case["inputs"]
    res = compute_projection(
        params=params,
        profile=TaxpayerProfile(inp["profile"]),
        income_received_so_far=_D(inp["income_received_so_far"]),
        remaining_income=_D(inp["remaining_income"]),
        retentions_so_far=_D(inp.get("retentions_so_far", 0)),
        payments_on_account_so_far=_D(inp.get("payments_on_account_so_far", 0)),
        fifth_category_net=_D(inp.get("fifth_category_net", 0)),
        months_remaining=int(inp.get("months_remaining", 0)),
    )
    exp = case["expected"]
    actual = {
        "projected_annual_income": res.projected_annual_income,
        "impuesto_proyectado": res.annual.computed_tax,
        "projected_balance": res.projected_balance,
        "recommended_monthly_reserve": res.recommended_monthly_reserve,
    }
    diffs = []
    for key, expected_value in exp.items():
        got = actual[key]
        want = _D(expected_value)
        if got != want:
            diffs.append(f"  {key}: esperado {want!r}, obtenido {got!r}")
    assert not diffs, f"[{case['id']}] discrepancias:\n" + "\n".join(diffs)
