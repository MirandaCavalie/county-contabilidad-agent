"""Retenciones de cuarta categoría (Art. 74 LIR).

El agente de retención retiene el 8% del monto del recibo, salvo que:
- el recibo sea de S/ 1,500 o menos, o
- el trabajador tenga suspensión de retenciones vigente.
"""

from __future__ import annotations

from decimal import Decimal

from src.config.tax_params import TaxParams
from src.models.tax_result import RetentionResult
from src.money import money


def compute_retention(
    receipt_amount: Decimal,
    params: TaxParams,
    *,
    has_active_suspension: bool = False,
) -> RetentionResult:
    """Calcula la retención de un recibo por honorarios.

    No se retiene si el monto es <= S/ 1,500 o si el contribuyente tiene
    constancia de suspensión vigente. En otro caso, retención = 8% del monto.
    """
    amount = Decimal(receipt_amount)

    if has_active_suspension:
        return RetentionResult(
            receipt_amount=money(amount),
            rate=params.retention_rate,
            retention=money(0),
            applied=False,
            reason="Suspensión de retenciones vigente: no se retiene.",
        )

    if amount <= params.retention_min_amount:
        return RetentionResult(
            receipt_amount=money(amount),
            rate=params.retention_rate,
            retention=money(0),
            applied=False,
            reason=f"Monto <= S/ {money(params.retention_min_amount)}: no se retiene.",
        )

    retention = money(amount * params.retention_rate)
    return RetentionResult(
        receipt_amount=money(amount),
        rate=params.retention_rate,
        retention=retention,
        applied=True,
        reason=(
            f"Retención del {params.retention_rate * 100:.0f}% "
            "sobre el monto del recibo."
        ),
    )
