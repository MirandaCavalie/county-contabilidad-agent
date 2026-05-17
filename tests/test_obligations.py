"""Tests de obligaciones formales (declarar / suspensión)."""

from decimal import Decimal

from src.config.tax_params import get_tax_params
from src.engine.obligations import (
    can_request_suspension,
    is_obligated_annual,
    is_obligated_monthly,
    summarize_obligations,
)
from src.models.taxpayer import TaxpayerProfile

P2026 = get_tax_params(2026)
P2025 = get_tax_params(2025)


def test_annual_declaration_threshold_2026():
    # 7 UIT 2026 = 38,500
    assert is_obligated_annual(Decimal("35000"), P2026) is False
    assert is_obligated_annual(Decimal("38500"), P2026) is False  # en el umbral, no
    assert is_obligated_annual(Decimal("38500.01"), P2026) is True


def test_annual_declaration_threshold_2025():
    # 7 UIT 2025 = 37,450
    assert is_obligated_annual(Decimal("37450"), P2025) is False
    assert is_obligated_annual(Decimal("40000"), P2025) is True


def test_monthly_obligation_only_4ta():
    assert is_obligated_monthly(Decimal("4010"), TaxpayerProfile.ONLY_4TA, P2026) is False
    assert is_obligated_monthly(Decimal("4011"), TaxpayerProfile.ONLY_4TA, P2026) is True


def test_suspension_only_4ta_2026():
    # Umbral 2026 solo 4ta = 48,125
    assert can_request_suspension(Decimal("48125"), TaxpayerProfile.ONLY_4TA, P2026) is True
    assert can_request_suspension(Decimal("48125.01"), TaxpayerProfile.ONLY_4TA, P2026) is False


def test_suspension_director_2026():
    # Umbral 2026 director / 4ta+5ta = 38,500
    assert (
        can_request_suspension(Decimal("38500"), TaxpayerProfile.DIRECTOR, P2026) is True
    )
    assert (
        can_request_suspension(Decimal("40000"), TaxpayerProfile.DIRECTOR, P2026) is False
    )


def test_summarize_obligations():
    summary = summarize_obligations(
        monthly_income=Decimal("5000"),
        projected_annual_income=Decimal("60000"),
        annual_gross=Decimal("60000"),
        profile=TaxpayerProfile.ONLY_4TA,
        params=P2026,
    )
    assert summary.must_declare_monthly is True
    assert summary.must_declare_annual is True
    assert summary.can_request_suspension is False
    assert len(summary.notes) == 3
