"""Tests de retenciones del 8% (Art. 74 LIR) — Caso de prueba 6."""

from decimal import Decimal

from src.config.tax_params import get_tax_params
from src.engine.retentions import compute_retention

P2026 = get_tax_params(2026)


def test_retention_5000():
    r = compute_retention(Decimal("5000"), P2026)
    assert r.retention == Decimal("400.00")  # 5,000 x 8%
    assert r.applied is True


def test_no_retention_at_1500():
    r = compute_retention(Decimal("1500"), P2026)
    assert r.retention == Decimal("0.00")  # monto <= 1,500
    assert r.applied is False


def test_no_retention_below_threshold():
    r = compute_retention(Decimal("1200"), P2026)
    assert r.retention == Decimal("0.00")
    assert r.applied is False


def test_retention_just_above_threshold():
    r = compute_retention(Decimal("1500.01"), P2026)
    assert r.retention == Decimal("120.00")  # 1500.01 x 8% = 120.0008 -> 120.00
    assert r.applied is True


def test_no_retention_with_active_suspension():
    r = compute_retention(Decimal("10000"), P2026, has_active_suspension=True)
    assert r.retention == Decimal("0.00")
    assert r.applied is False
    assert "suspensión" in r.reason.lower()
