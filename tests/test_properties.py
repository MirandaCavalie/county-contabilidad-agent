"""Tests de propiedad (property-based, Hypothesis) del motor de cálculo.

Verifican invariantes que deben cumplirse para CUALQUIER entrada válida, no solo
para los casos del ground truth. Si alguno falla, Hypothesis reporta el
contraejemplo mínimo.
"""

from __future__ import annotations

from decimal import Decimal

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from src.config.tax_params import get_tax_params
from src.engine.annual_tax import compute_annual_tax, progressive_tax
from src.engine.projection import compute_projection
from src.engine.suspension import suspension_advice
from src.models.income import AnnualIncome
from src.models.tax_result import SuspensionRecommendation
from src.models.taxpayer import TaxpayerProfile

YEARS = (2025, 2026)

# Montos en soles, hasta ~2 millones, con céntimos.
amounts = st.decimals(
    min_value=Decimal("0"),
    max_value=Decimal("2000000"),
    allow_nan=False,
    allow_infinity=False,
    places=2,
)
years = st.sampled_from(YEARS)


@settings(max_examples=300, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(taxable=amounts, year=years)
def test_impuesto_nunca_negativo(taxable: Decimal, year: int):
    params = get_tax_params(year)
    tax, _ = progressive_tax(taxable, params)
    assert tax >= 0


@settings(max_examples=300, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(taxable=st.decimals(min_value=Decimal("-50000"), max_value=Decimal("0"), places=2), year=years)
def test_impuesto_cero_si_base_no_positiva(taxable: Decimal, year: int):
    params = get_tax_params(year)
    tax, brackets = progressive_tax(taxable, params)
    assert tax == Decimal("0.00")
    assert brackets == []


@settings(max_examples=300, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(a=amounts, b=amounts, year=years)
def test_progresivo_monotono(a: Decimal, b: Decimal, year: int):
    """Más base imponible nunca produce menos impuesto."""
    params = get_tax_params(year)
    lo, hi = sorted((a, b))
    tax_lo, _ = progressive_tax(lo, params)
    tax_hi, _ = progressive_tax(hi, params)
    assert tax_hi >= tax_lo


@settings(max_examples=300, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(taxable=amounts, year=years)
def test_progresivo_no_excede_30pct(taxable: Decimal, year: int):
    """La tasa marginal máxima es 30%: el impuesto nunca supera el 30% de la base."""
    params = get_tax_params(year)
    tax, _ = progressive_tax(taxable, params)
    assert tax <= taxable * Decimal("0.30") + Decimal("0.01")


@settings(max_examples=200, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(gross_33a=amounts, year=years)
def test_anual_impuesto_no_negativo_y_cero_si_imponible_cero(gross_33a: Decimal, year: int):
    res = compute_annual_tax(AnnualIncome(year=year, gross_33a=gross_33a))
    assert res.computed_tax >= 0
    if res.taxable_income <= 0:
        assert res.computed_tax == Decimal("0.00")


@settings(max_examples=200, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(gross_33a=amounts, year=years)
def test_anual_deduccion_20_topada_en_24uit(gross_33a: Decimal, year: int):
    params = get_tax_params(year)
    res = compute_annual_tax(AnnualIncome(year=year, gross_33a=gross_33a))
    assert res.deduction_20 <= params.deduction_20_cap
    # Y nunca excede el 20% del bruto.
    assert res.deduction_20 <= gross_33a * Decimal("0.20") + Decimal("0.01")


@settings(max_examples=200, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(
    gross_33a=amounts,
    retentions=amounts,
    pac=amounts,
    year=years,
)
def test_anual_saldo_es_impuesto_menos_creditos(
    gross_33a: Decimal, retentions: Decimal, pac: Decimal, year: int
):
    res = compute_annual_tax(
        AnnualIncome(
            year=year,
            gross_33a=gross_33a,
            retentions_total=retentions,
            payments_on_account_total=pac,
        )
    )
    assert res.balance == res.computed_tax - retentions - pac


@settings(max_examples=200, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(g1=amounts, extra=amounts, year=years)
def test_anual_monotonia_en_ingresos(g1: Decimal, extra: Decimal, year: int):
    """Más ingreso bruto de 4ta nunca reduce el impuesto anual."""
    base = compute_annual_tax(AnnualIncome(year=year, gross_33a=g1))
    more = compute_annual_tax(AnnualIncome(year=year, gross_33a=g1 + extra))
    assert more.computed_tax >= base.computed_tax


# --- Asesor de suspensión -------------------------------------------------

profiles = st.sampled_from(list(TaxpayerProfile))


@settings(max_examples=300, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(
    projected=amounts,
    received=amounts,
    retentions=amounts,
    profile=profiles,
    year=years,
)
def test_suspension_invariantes(
    projected: Decimal,
    received: Decimal,
    retentions: Decimal,
    profile: TaxpayerProfile,
    year: int,
):
    res = suspension_advice(
        params=get_tax_params(year),
        profile=profile,
        projected_annual_income=projected,
        income_received_so_far=received,
        retentions_so_far=retentions,
    )
    # Ningún monto del asesor es negativo.
    assert res.estimated_annual_tax >= 0
    assert res.projected_future_retention >= 0
    assert res.projected_total_retention >= 0
    assert res.projected_saldo_a_favor >= 0
    assert res.already_overpaid >= 0
    assert res.cash_savings_by_suspending >= 0
    # La retención total es exactamente sufrida + futura.
    assert res.projected_total_retention == res.retentions_so_far + res.projected_future_retention
    # Coherencia de la recomendación con la calificación.
    if not res.qualifies:
        assert res.recommendation == SuspensionRecommendation.NO_CALIFICA
    else:
        assert res.recommendation != SuspensionRecommendation.NO_CALIFICA
    # El ahorro por suspender nunca supera la retención futura evitable.
    assert res.cash_savings_by_suspending <= res.projected_future_retention


# --- Proyección -----------------------------------------------------------


@settings(max_examples=200, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(received=amounts, remaining=amounts, year=years)
def test_proyeccion_impuesto_no_negativo(received: Decimal, remaining: Decimal, year: int):
    res = compute_projection(
        params=get_tax_params(year),
        income_received_so_far=received,
        remaining_income=remaining,
    )
    assert res.annual.computed_tax >= 0
    assert res.recommended_monthly_reserve >= 0
    assert res.projected_annual_income == received + remaining


@settings(max_examples=200, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(received=amounts, remaining=amounts, extra=amounts, year=years)
def test_proyeccion_monotona_en_ingreso(
    received: Decimal, remaining: Decimal, extra: Decimal, year: int
):
    """Más ingreso proyectado nunca reduce el impuesto proyectado."""
    params = get_tax_params(year)
    base = compute_projection(
        params=params, income_received_so_far=received, remaining_income=remaining
    )
    more = compute_projection(
        params=params, income_received_so_far=received, remaining_income=remaining + extra
    )
    assert more.annual.computed_tax >= base.annual.computed_tax
