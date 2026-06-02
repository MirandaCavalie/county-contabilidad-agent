"""Motor de cálculo determinístico.

Reglas para todo este paquete:
- Funciones PURAS: sin I/O, sin prints, sin llamadas a APIs, sin estado.
- Todo monto es ``Decimal``.
- Todo parámetro tributario llega vía ``TaxParams``; nada se hardcodea.
- El LLM jamás calcula: solo orquesta llamadas a estas funciones.
"""

from src.engine.annual_tax import compute_annual_tax, progressive_tax
from src.engine.deductions import (
    additional_3uit_deduction,
    apply_20_percent_deduction,
    seven_uit_deduction,
)
from src.engine.monthly_payment import compute_monthly_payment
from src.engine.obligations import (
    can_request_suspension,
    is_obligated_annual,
    is_obligated_monthly,
    summarize_obligations,
)
from src.engine.projection import (
    compute_projection,
    project_annual_income,
    project_future_retention,
)
from src.engine.retentions import compute_retention
from src.engine.suspension import suspension_advice

__all__ = [
    "apply_20_percent_deduction",
    "seven_uit_deduction",
    "additional_3uit_deduction",
    "progressive_tax",
    "compute_annual_tax",
    "compute_monthly_payment",
    "compute_retention",
    "is_obligated_monthly",
    "is_obligated_annual",
    "can_request_suspension",
    "summarize_obligations",
    "suspension_advice",
    "project_annual_income",
    "project_future_retention",
    "compute_projection",
]
