"""Tests de deducciones (Art. 45 y 46 LIR)."""

from decimal import Decimal

from src.config.tax_params import DeductibleExpenseType, get_tax_params
from src.engine.deductions import (
    additional_3uit_deduction,
    apply_20_percent_deduction,
    seven_uit_deduction,
)
from src.models.income import DeductibleExpense

P2026 = get_tax_params(2026)
P2025 = get_tax_params(2025)


def test_20_percent_simple():
    ded, capped = apply_20_percent_deduction(Decimal("60000"), P2025)
    assert ded == Decimal("12000.00")
    assert capped is False


def test_20_percent_capped_at_24_uit():
    # Test 4: 20% de 700,000 = 140,000 pero el tope es 24 UIT = 132,000 (2026)
    ded, capped = apply_20_percent_deduction(Decimal("700000"), P2026)
    assert ded == Decimal("132000.00")
    assert capped is True


def test_20_percent_zero_income():
    ded, capped = apply_20_percent_deduction(Decimal("0"), P2026)
    assert ded == Decimal("0.00")
    assert capped is False


def test_seven_uit():
    assert seven_uit_deduction(P2026) == Decimal("38500.00")  # 7 x 5,500
    assert seven_uit_deduction(P2025) == Decimal("37450.00")  # 7 x 5,350


def test_additional_3uit_test8_breakdown():
    # Test 8: restaurantes 15%, médicos 30%, servicios prof. 30%
    expenses = [
        DeductibleExpense(
            expense_type=DeductibleExpenseType.RESTAURANTES_HOTELES_BARES,
            amount_paid=Decimal("20000"),
            bancarizado=True,
        ),
        DeductibleExpense(
            expense_type=DeductibleExpenseType.HONORARIOS_MEDICOS,
            amount_paid=Decimal("10000"),
            bancarizado=True,
        ),
        DeductibleExpense(
            expense_type=DeductibleExpenseType.SERVICIOS_PROFESIONALES,
            amount_paid=Decimal("15000"),
            bancarizado=True,
        ),
    ]
    total, breakdown = additional_3uit_deduction(expenses, P2026)
    # 3000 + 3000 + 4500 = 10500 (no excede 3 UIT = 16,500)
    assert total == Decimal("10500.00")
    assert all(item["accepted"] for item in breakdown)


def test_additional_3uit_capped():
    expenses = [
        DeductibleExpense(
            expense_type=DeductibleExpenseType.SERVICIOS_PROFESIONALES,
            amount_paid=Decimal("100000"),
            bancarizado=True,
        )
    ]
    total, breakdown = additional_3uit_deduction(expenses, P2026)
    # 100,000 x 30% = 30,000 -> topado en 3 UIT = 16,500
    assert total == Decimal("16500.00")
    assert any(item["expense_type"] == "TOPE_3_UIT" for item in breakdown)


def test_additional_3uit_bancarization_rejected():
    expenses = [
        DeductibleExpense(
            expense_type=DeductibleExpenseType.SERVICIOS_PROFESIONALES,
            amount_paid=Decimal("5000"),
            bancarizado=False,  # >= 2,000 y no bancarizado -> rechazado
        )
    ]
    total, breakdown = additional_3uit_deduction(expenses, P2026)
    assert total == Decimal("0.00")
    assert breakdown[0]["accepted"] is False


def test_additional_3uit_small_payment_no_bancarization_needed():
    expenses = [
        DeductibleExpense(
            expense_type=DeductibleExpenseType.RESTAURANTES_HOTELES_BARES,
            amount_paid=Decimal("1000"),  # < 2,000: no requiere bancarización
            bancarizado=False,
        )
    ]
    total, _ = additional_3uit_deduction(expenses, P2026)
    assert total == Decimal("150.00")  # 1000 x 15%
