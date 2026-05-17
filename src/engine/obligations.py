"""Obligaciones formales: declarar mensual, declarar anual, suspensión.

- Pago a cuenta mensual obligatorio si el ingreso del mes supera el umbral.
- Declaración anual obligatoria si el ingreso bruto anual supera 7 UIT.
- Suspensión de retenciones (FV 1609) solicitable si el ingreso proyectado
  anual no supera el umbral.
"""

from __future__ import annotations

from decimal import Decimal

from src.config.tax_params import TaxParams
from src.models.tax_result import ObligationsResult
from src.models.taxpayer import TaxpayerProfile
from src.money import money


def _monthly_threshold(profile: TaxpayerProfile, params: TaxParams) -> Decimal:
    if profile == TaxpayerProfile.ONLY_4TA:
        return params.monthly_threshold_only_4ta
    return params.monthly_threshold_director_or_4ta5ta


def _suspension_threshold(profile: TaxpayerProfile, params: TaxParams) -> Decimal:
    if profile == TaxpayerProfile.ONLY_4TA:
        return params.annual_suspension_only_4ta
    return params.annual_suspension_director_or_4ta5ta


def is_obligated_monthly(
    monthly_income: Decimal, profile: TaxpayerProfile, params: TaxParams
) -> bool:
    """¿Está obligado a presentar pago a cuenta este mes?

    Obligado si el ingreso del mes supera (estrictamente) el umbral del
    perfil. En el umbral exacto no hay obligación.
    """
    return Decimal(monthly_income) > _monthly_threshold(profile, params)


def is_obligated_annual(annual_gross: Decimal, params: TaxParams) -> bool:
    """¿Está obligado a presentar la declaración jurada anual?

    Obligado si el ingreso bruto anual supera 7 UIT.
    """
    return Decimal(annual_gross) > params.annual_declaration_threshold


def can_request_suspension(
    projected_annual_income: Decimal, profile: TaxpayerProfile, params: TaxParams
) -> bool:
    """¿Puede solicitar suspensión de retenciones (FV 1609)?

    Procede si el ingreso proyectado anual no supera el umbral del perfil
    (en el umbral exacto todavía procede).
    """
    return Decimal(projected_annual_income) <= _suspension_threshold(profile, params)


def summarize_obligations(
    *,
    monthly_income: Decimal,
    projected_annual_income: Decimal,
    annual_gross: Decimal,
    profile: TaxpayerProfile,
    params: TaxParams,
) -> ObligationsResult:
    """Resumen consolidado de las tres obligaciones formales."""
    monthly_thr = _monthly_threshold(profile, params)
    suspension_thr = _suspension_threshold(profile, params)
    annual_thr = params.annual_declaration_threshold

    must_monthly = is_obligated_monthly(monthly_income, profile, params)
    must_annual = is_obligated_annual(annual_gross, params)
    can_suspend = can_request_suspension(projected_annual_income, profile, params)

    notes: list[str] = []
    notes.append(
        f"Pago a cuenta mensual {'OBLIGATORIO' if must_monthly else 'no obligatorio'}: "
        f"ingreso mensual S/ {money(monthly_income)} vs umbral S/ {money(monthly_thr)}."
    )
    notes.append(
        f"Declaración anual {'OBLIGATORIA' if must_annual else 'no obligatoria'}: "
        f"bruto anual S/ {money(annual_gross)} vs umbral 7 UIT S/ {money(annual_thr)}."
    )
    notes.append(
        f"Suspensión de retenciones {'PROCEDE' if can_suspend else 'NO procede'}: "
        f"proyección anual S/ {money(projected_annual_income)} vs umbral "
        f"S/ {money(suspension_thr)}."
    )

    return ObligationsResult(
        year=params.year,
        must_declare_monthly=must_monthly,
        monthly_threshold=money(monthly_thr),
        must_declare_annual=must_annual,
        annual_threshold=money(annual_thr),
        can_request_suspension=can_suspend,
        suspension_threshold=money(suspension_thr),
        notes=notes,
    )
