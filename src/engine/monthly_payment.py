"""Pagos a cuenta mensuales de cuarta categoría (Art. 86 LIR).

Pago a cuenta = (ingresos brutos del mes x 8%) - retenciones del mes.
Se declara con el Formulario Virtual N° 616, código de tributo 3041.
"""

from __future__ import annotations

from decimal import Decimal

from src.config.tax_params import TaxParams
from src.engine.obligations import is_obligated_monthly
from src.models.tax_result import CalculationStep, MonthlyPaymentResult
from src.models.taxpayer import TaxpayerProfile
from src.money import money


def compute_monthly_payment(
    gross_income: Decimal,
    retentions: Decimal,
    params: TaxParams,
    *,
    month: int,
    profile: TaxpayerProfile = TaxpayerProfile.ONLY_4TA,
) -> MonthlyPaymentResult:
    """Calcula el pago a cuenta del mes.

    El pago a cuenta nunca es negativo: si las retenciones superan el 8% del
    ingreso, el pago a abonar es 0 (no genera saldo a favor mensual).
    """
    gross_income = Decimal(gross_income)
    retentions = Decimal(retentions)

    gross_tax = money(gross_income * params.monthly_payment_rate)
    payment_due = gross_tax - retentions
    if payment_due < 0:
        payment_due = Decimal("0")
    payment_due = money(payment_due)

    obligated = is_obligated_monthly(gross_income, profile, params)

    steps = [
        CalculationStep(
            code="PASO_1",
            description="Ingresos brutos del mes",
            amount=money(gross_income),
        ),
        CalculationStep(
            code="PASO_2",
            description=f"Impuesto del mes ({params.monthly_payment_rate * 100:.0f}% de los ingresos)",
            amount=gross_tax,
        ),
        CalculationStep(
            code="PASO_3",
            description="(-) Retenciones del mes",
            amount=money(retentions),
        ),
        CalculationStep(
            code="PASO_4",
            description="Pago a cuenta a abonar (FV 616, tributo 3041)",
            amount=payment_due,
        ),
    ]

    return MonthlyPaymentResult(
        year=params.year,
        month=month,
        gross_income=money(gross_income),
        rate=params.monthly_payment_rate,
        gross_tax=gross_tax,
        retentions=money(retentions),
        payment_due=payment_due,
        is_obligated=obligated,
        steps=steps,
    )
