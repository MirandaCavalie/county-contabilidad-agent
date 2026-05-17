"""Tests end-to-end: un freelancer real a lo largo de un año fiscal."""

from decimal import Decimal

from src.config.tax_params import get_tax_params
from src.engine.annual_tax import compute_annual_tax
from src.engine.monthly_payment import compute_monthly_payment
from src.engine.obligations import summarize_obligations
from src.engine.retentions import compute_retention
from src.models.income import AnnualIncome, HonorariumReceipt
from src.models.taxpayer import RentaType, TaxpayerProfile

P2026 = get_tax_params(2026)


def test_end_to_end_freelancer_2026():
    """Freelancer 33a: 12 recibos de S/ 6,000 (S/ 72,000 anuales).

    Flujo completo: retención por recibo -> pago a cuenta mensual ->
    obligaciones -> liquidación anual con créditos.
    """
    monthly_gross = Decimal("6000")
    receipts = [
        HonorariumReceipt(amount=monthly_gross, month=m, renta_type=RentaType.ART_33A)
        for m in range(1, 13)
    ]

    # 1) Retención por recibo: 6,000 x 8% = 480
    ret = compute_retention(monthly_gross, P2026)
    assert ret.retention == Decimal("480.00")
    total_retentions = ret.retention * 12  # 5,760

    # 2) Pago a cuenta mensual: (6,000 x 8%) - 480 = 0
    mp = compute_monthly_payment(monthly_gross, ret.retention, P2026, month=1)
    assert mp.gross_tax == Decimal("480.00")
    assert mp.payment_due == Decimal("0.00")
    assert mp.is_obligated is True  # 6,000 > 4,010

    # 3) Obligaciones
    obligations = summarize_obligations(
        monthly_income=monthly_gross,
        projected_annual_income=Decimal("72000"),
        annual_gross=Decimal("72000"),
        profile=TaxpayerProfile.ONLY_4TA,
        params=P2026,
    )
    assert obligations.must_declare_annual is True  # 72,000 > 38,500
    assert obligations.can_request_suspension is False  # 72,000 > 48,125

    # 4) Liquidación anual
    annual = compute_annual_tax(
        AnnualIncome(
            year=2026,
            receipts=receipts,
            retentions_total=total_retentions,
        )
    )
    # Bruto 72,000 - 20% (14,400) = 57,600 neto 4ta
    assert annual.gross_total == Decimal("72000.00")
    assert annual.deduction_20 == Decimal("14400.00")
    assert annual.net_income_4ta == Decimal("57600.00")
    # 57,600 - 38,500 (7 UIT) = 19,100 imponible
    assert annual.taxable_income == Decimal("19100.00")
    # Primer tramo 8%: 19,100 x 8% = 1,528
    assert annual.computed_tax == Decimal("1528.00")
    # Saldo: 1,528 - 5,760 retenciones = -4,232 (saldo a favor)
    assert annual.balance == Decimal("-4232.00")
    assert annual.must_declare_annual is True


def test_steps_are_auditable():
    """Cada cálculo expone un desglose paso a paso no vacío."""
    annual = compute_annual_tax(AnnualIncome(year=2026, gross_33a=Decimal("200000")))
    codes = [s.code for s in annual.steps]
    assert "PASO_1" in codes
    assert "PASO_7C" in codes
    # El último paso es el saldo final
    assert annual.steps[-1].amount == annual.balance
