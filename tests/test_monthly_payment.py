"""Tests de pagos a cuenta mensuales (Art. 86 LIR) — Caso de prueba 7."""

from decimal import Decimal

from src.config.tax_params import get_tax_params
from src.engine.monthly_payment import compute_monthly_payment
from src.models.taxpayer import TaxpayerProfile

P2026 = get_tax_params(2026)


def test_monthly_payment_test7():
    # Ingresos 8,000; retenciones 400 -> (8000 x 8%) - 400 = 240
    r = compute_monthly_payment(
        Decimal("8000"), Decimal("400"), P2026, month=3
    )
    assert r.gross_tax == Decimal("640.00")
    assert r.payment_due == Decimal("240.00")
    assert r.is_obligated is True  # 8,000 > 4,010


def test_monthly_payment_never_negative():
    # Retención mayor al 8%: el pago a cuenta es 0, no negativo
    r = compute_monthly_payment(
        Decimal("5000"), Decimal("1000"), P2026, month=1
    )
    assert r.payment_due == Decimal("0.00")


def test_monthly_not_obligated_below_threshold():
    r = compute_monthly_payment(
        Decimal("3000"), Decimal("0"), P2026, month=1
    )
    assert r.is_obligated is False  # 3,000 <= 4,010 (solo 4ta)


def test_monthly_director_lower_threshold():
    r = compute_monthly_payment(
        Decimal("3500"),
        Decimal("0"),
        P2026,
        month=1,
        profile=TaxpayerProfile.DIRECTOR,
    )
    assert r.is_obligated is True  # 3,500 > 3,208 (director)
