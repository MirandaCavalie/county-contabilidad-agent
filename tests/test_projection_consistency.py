"""Invariante de consistencia de la proyección (F4).

Si la proyección se alimenta con los ingresos REALES del año completo
(remaining_income = 0), su resultado debe ser IDÉNTICO al de la calculadora
anual: es el mismo motor, el mismo número. Este test lo blinda.
"""

from __future__ import annotations

from decimal import Decimal

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from src.config.tax_params import get_tax_params
from src.engine.annual_tax import compute_annual_tax
from src.engine.projection import compute_projection
from src.models.income import AnnualIncome
from src.models.taxpayer import TaxpayerProfile

amounts = st.decimals(
    min_value=Decimal("0"), max_value=Decimal("1000000"), allow_nan=False,
    allow_infinity=False, places=2,
)
years = st.sampled_from((2025, 2026))


@settings(max_examples=200, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(income=amounts, retentions=amounts, pac=amounts, year=years)
def test_proyeccion_año_completo_iguala_calculadora_anual(
    income: Decimal, retentions: Decimal, pac: Decimal, year: int
):
    params = get_tax_params(year)
    proj = compute_projection(
        params=params,
        profile=TaxpayerProfile.ONLY_4TA,
        income_received_so_far=income,
        remaining_income=Decimal("0"),
        retentions_so_far=retentions,
        payments_on_account_so_far=pac,
    )
    annual = compute_annual_tax(
        AnnualIncome(
            year=year,
            gross_33a=income,
            retentions_total=retentions,
            payments_on_account_total=pac,
        )
    )
    assert proj.projected_annual_income == annual.gross_total
    assert proj.annual.computed_tax == annual.computed_tax
    assert proj.projected_balance == annual.balance


def test_proyeccion_director_usa_33b():
    """El perfil director proyecta como 33b (sin deducción del 20%)."""
    params = get_tax_params(2026)
    proj = compute_projection(
        params=params,
        profile=TaxpayerProfile.DIRECTOR,
        income_received_so_far=Decimal("40000"),
        remaining_income=Decimal("0"),
    )
    annual = compute_annual_tax(AnnualIncome(year=2026, gross_33b=Decimal("40000")))
    assert proj.annual.computed_tax == annual.computed_tax
    assert proj.annual.deduction_20 == Decimal("0.00")
