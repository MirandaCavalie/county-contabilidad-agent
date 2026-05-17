"""Impuesto a la Renta anual de cuarta categoría — orquestación de los 7 pasos.

PASO 1  Renta bruta (33a + 33b)
PASO 2  Deducción del 20% sobre 33a (tope 24 UIT) -> Renta Neta 4ta
PASO 3  Deducción fija de 7 UIT
PASO 4  Deducción adicional de hasta 3 UIT (gastos sustentados)
PASO 5  Renta Neta Imponible (resta 7 UIT, 3 UIT, donaciones, ITF)
PASO 6  Escala progresiva acumulativa (8/14/17/20/30%)
PASO 7  Créditos: retenciones y pagos a cuenta -> saldo a pagar / a favor
"""

from __future__ import annotations

from decimal import Decimal

from src.config.tax_params import TaxParams, get_tax_params
from src.engine.deductions import (
    additional_3uit_deduction,
    apply_20_percent_deduction,
    seven_uit_deduction,
)
from src.engine.obligations import is_obligated_annual
from src.models.income import AnnualIncome
from src.models.tax_result import AnnualTaxResult, BracketDetail, CalculationStep
from src.money import money

_DONATIONS_CAP_RATE = Decimal("0.10")  # tope donaciones: 10% de la Renta Neta de Trabajo


def progressive_tax(
    taxable_income: Decimal, params: TaxParams
) -> tuple[Decimal, list[BracketDetail]]:
    """Aplica la escala progresiva ACUMULATIVA (Art. 53 LIR).

    Cada tramo grava solo la porción de la base que cae dentro de él; los
    impuestos por tramo se suman. Si la base es <= 0, no hay impuesto.
    """
    base_total = Decimal(taxable_income)
    if base_total <= 0:
        return money(0), []

    details: list[BracketDetail] = []
    tax_total = Decimal("0")
    for bracket in params.progressive_scale:
        lower = bracket.lower_uit * params.uit
        upper = None if bracket.upper_uit is None else bracket.upper_uit * params.uit

        if base_total <= lower:
            break  # los tramos están ordenados; nada más que gravar

        ceiling = base_total if upper is None else min(base_total, upper)
        base_in_bracket = ceiling - lower
        if base_in_bracket <= 0:
            continue

        bracket_tax = base_in_bracket * bracket.rate
        tax_total += bracket_tax
        details.append(
            BracketDetail(
                lower=money(lower),
                upper=None if upper is None else money(upper),
                rate=bracket.rate,
                base=money(base_in_bracket),
                tax=money(bracket_tax),
            )
        )

    return money(tax_total), details


def compute_annual_tax(annual: AnnualIncome) -> AnnualTaxResult:
    """Calcula el IR anual de 4ta categoría con desglose paso a paso."""
    params = get_tax_params(annual.year)

    # PASO 1 — Renta bruta
    gross_33a = annual.resolved_gross_33a()
    gross_33b = annual.resolved_gross_33b()
    gross_total = gross_33a + gross_33b

    # PASO 2 — Deducción del 20% (solo 33a, tope 24 UIT)
    deduction_20, capped = apply_20_percent_deduction(gross_33a, params)
    net_income_4ta = (gross_33a - deduction_20) + gross_33b
    fifth = annual.fifth_category_net
    net_work_income = net_income_4ta + fifth

    # PASO 3 — Deducción fija de 7 UIT
    deduction_7uit = seven_uit_deduction(params)

    # PASO 4 — Deducción adicional de hasta 3 UIT
    deduction_3uit, _expense_breakdown = additional_3uit_deduction(
        annual.deductible_expenses, params
    )

    # PASO 5 — Renta Neta Imponible
    donations_cap = _DONATIONS_CAP_RATE * net_work_income
    donations_deducted = min(annual.donations, donations_cap)
    itf_deducted = annual.itf_paid
    taxable_income = (
        net_work_income
        - deduction_7uit
        - deduction_3uit
        - donations_deducted
        - itf_deducted
    )
    if taxable_income < 0:
        taxable_income = Decimal("0")
    taxable_income = money(taxable_income)

    # PASO 6 — Escala progresiva
    computed_tax, brackets = progressive_tax(taxable_income, params)

    # PASO 7 — Créditos
    balance = money(
        computed_tax - annual.retentions_total - annual.payments_on_account_total
    )

    steps = [
        CalculationStep(code="PASO_1", description="Renta bruta total de 4ta", amount=money(gross_total)),
        CalculationStep(
            code="PASO_2A",
            description="(-) Deducción del 20% sobre Art. 33a"
            + (" (topada en 24 UIT)" if capped else ""),
            amount=deduction_20,
        ),
        CalculationStep(
            code="PASO_2B", description="= Renta Neta de 4ta", amount=money(net_income_4ta)
        ),
        CalculationStep(
            code="PASO_2C",
            description="(+) Renta Neta de 5ta = Renta Neta de Trabajo",
            amount=money(net_work_income),
        ),
        CalculationStep(code="PASO_3", description="(-) Deducción fija 7 UIT", amount=deduction_7uit),
        CalculationStep(
            code="PASO_4", description="(-) Deducción gastos sustentados (máx 3 UIT)", amount=deduction_3uit
        ),
        CalculationStep(
            code="PASO_5A", description="(-) Donaciones deducibles (máx 10%)", amount=money(donations_deducted)
        ),
        CalculationStep(code="PASO_5B", description="(-) ITF pagado", amount=money(itf_deducted)),
        CalculationStep(
            code="PASO_5C", description="= Renta Neta Imponible", amount=taxable_income
        ),
        CalculationStep(
            code="PASO_6", description="Impuesto según escala progresiva", amount=computed_tax
        ),
        CalculationStep(
            code="PASO_7A", description="(-) Retenciones de 4ta", amount=money(annual.retentions_total)
        ),
        CalculationStep(
            code="PASO_7B",
            description="(-) Pagos a cuenta",
            amount=money(annual.payments_on_account_total),
        ),
        CalculationStep(
            code="PASO_7C",
            description="= Saldo a pagar (+) / a favor (-)",
            amount=balance,
        ),
    ]

    return AnnualTaxResult(
        year=annual.year,
        gross_33a=money(gross_33a),
        gross_33b=money(gross_33b),
        gross_total=money(gross_total),
        deduction_20=deduction_20,
        deduction_20_capped=capped,
        net_income_4ta=money(net_income_4ta),
        fifth_category_net=money(fifth),
        net_work_income=money(net_work_income),
        deduction_7uit=deduction_7uit,
        deduction_3uit=deduction_3uit,
        donations_deducted=money(donations_deducted),
        itf_deducted=money(itf_deducted),
        taxable_income=taxable_income,
        brackets=brackets,
        computed_tax=computed_tax,
        retentions_total=money(annual.retentions_total),
        payments_on_account_total=money(annual.payments_on_account_total),
        balance=balance,
        must_declare_annual=is_obligated_annual(gross_total, params),
        steps=steps,
    )
