"""Deducciones de la renta de cuarta categoría (Art. 45 y 46 LIR).

- Deducción del 20% sobre rentas del Art. 33a, topada en 24 UIT.
- Deducción fija de 7 UIT (sin sustento).
- Deducción adicional de hasta 3 UIT por gastos sustentados.
"""

from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal

from src.config.tax_params import TaxParams
from src.models.income import DeductibleExpense
from src.money import money


def apply_20_percent_deduction(
    gross_33a: Decimal, params: TaxParams
) -> tuple[Decimal, bool]:
    """Deducción del 20% sobre rentas del Art. 33a (Art. 45 LIR).

    Solo aplica a rentas del inciso a) del Art. 33 (profesión/arte/oficio).
    El monto está topado en 24 UIT; si el 20% excede ese tope se aplica el
    tope. Devuelve ``(deduccion, fue_topada)``.
    """
    if gross_33a <= 0:
        return money(0), False
    raw = gross_33a * params.deduction_20_rate
    cap = params.deduction_20_cap
    if raw > cap:
        return money(cap), True
    return money(raw), False


def seven_uit_deduction(params: TaxParams) -> Decimal:
    """Deducción fija de 7 UIT, sin sustento documentario (Art. 46 LIR)."""
    return money(params.deduction_7uit)


def additional_3uit_deduction(
    expenses: Iterable[DeductibleExpense], params: TaxParams
) -> tuple[Decimal, list[dict]]:
    """Deducción adicional por gastos sustentados, tope 3 UIT (Art. 46 LIR).

    Cada gasto aporta ``monto_pagado * porcentaje_del_tipo``. Si el pago es
    >= S/ 2,000 y no fue bancarizado, no es deducible (requisito de
    bancarización). El total se topa en 3 UIT.

    Devuelve ``(deduccion_total, desglose)`` donde el desglose lista, por
    gasto, el aporte computado y si fue aceptado.
    """
    breakdown: list[dict] = []
    total = Decimal("0")
    for exp in expenses:
        rate = params.deductible_expense_rate(exp.expense_type)
        needs_bank = exp.amount_paid >= params.bancarization_threshold
        if needs_bank and not exp.bancarizado:
            breakdown.append(
                {
                    "expense_type": exp.expense_type.value,
                    "amount_paid": money(exp.amount_paid),
                    "rate": rate,
                    "contribution": money(0),
                    "accepted": False,
                    "reason": "Requiere bancarización (pago >= S/ 2,000) y no fue bancarizado.",
                }
            )
            continue
        contribution = exp.amount_paid * rate
        total += contribution
        breakdown.append(
            {
                "expense_type": exp.expense_type.value,
                "amount_paid": money(exp.amount_paid),
                "rate": rate,
                "contribution": money(contribution),
                "accepted": True,
                "reason": "Aceptado.",
            }
        )

    cap = params.deduction_3uit_cap
    capped = total > cap
    deductible = cap if capped else total
    if capped:
        breakdown.append(
            {
                "expense_type": "TOPE_3_UIT",
                "amount_paid": money(total),
                "rate": Decimal("0"),
                "contribution": money(cap),
                "accepted": True,
                "reason": f"Total {money(total)} excede el tope de 3 UIT; se topa en {money(cap)}.",
            }
        )
    return money(deductible), breakdown
