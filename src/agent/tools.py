"""Definición de tools del agente y dispatcher determinístico.

Cada tool es una envoltura fina sobre el motor (`src.engine`). El esquema
JSON usa tipos simples (number/string/boolean) — la conversión a Decimal y a
modelos Pydantic ocurre aquí, nunca en el LLM.

``execute_tool`` es PURA respecto al LLM: recibe nombre + input (dict) y
devuelve un dict JSON-serializable. Errores de validación se devuelven como
``{"error": ...}`` para que el agente pueda reaccionar.
"""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from src.config.tax_params import DeductibleExpenseType
from src.config.tax_params import get_tax_params as _params
from src.engine.annual_tax import compute_annual_tax
from src.engine.monthly_payment import compute_monthly_payment
from src.engine.obligations import summarize_obligations
from src.engine.retentions import compute_retention
from src.models.income import AnnualIncome, DeductibleExpense
from src.models.taxpayer import TaxpayerProfile
from src.money import D

_PROFILE_VALUES = [p.value for p in TaxpayerProfile]
_EXPENSE_VALUES = [e.value for e in DeductibleExpenseType]

# Las definiciones son ESTÁTICAS y deterministas (orden fijo) para no romper
# el prompt caching: cualquier cambio en `tools` invalida toda la caché.
TOOLS: list[dict[str, Any]] = [
    {
        "name": "compute_annual_tax",
        "description": (
            "Calcula el Impuesto a la Renta anual de cuarta categoría (Perú) "
            "con desglose paso a paso. Úsala cuando el usuario quiera su "
            "liquidación anual o saber si tiene saldo a pagar o a favor."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "year": {"type": "integer", "description": "Año fiscal (p.ej. 2025 o 2026)."},
                "gross_33a": {
                    "type": "number",
                    "description": "Ingreso bruto anual de rentas del Art. 33a (profesión/arte/oficio).",
                },
                "gross_33b": {
                    "type": "number",
                    "description": "Ingreso bruto anual de rentas del Art. 33b (director/síndico). Sin deducción del 20%.",
                },
                "fifth_category_net": {
                    "type": "number",
                    "description": "Renta neta de 5ta categoría, si la hubiera. Default 0.",
                },
                "deductible_expenses": {
                    "type": "array",
                    "description": "Gastos sustentados para la deducción adicional de hasta 3 UIT.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "expense_type": {"type": "string", "enum": _EXPENSE_VALUES},
                            "amount_paid": {"type": "number"},
                            "bancarizado": {
                                "type": "boolean",
                                "description": "Obligatorio True si el pago es >= S/ 2,000.",
                            },
                        },
                        "required": ["expense_type", "amount_paid"],
                    },
                },
                "donations": {"type": "number", "description": "Donaciones (tope 10% renta neta de trabajo). Default 0."},
                "itf_paid": {"type": "number", "description": "ITF pagado en el año. Default 0."},
                "retentions_total": {"type": "number", "description": "Retenciones de 4ta del año. Default 0."},
                "payments_on_account_total": {
                    "type": "number",
                    "description": "Pagos a cuenta ya realizados. Default 0.",
                },
            },
            "required": ["year"],
        },
    },
    {
        "name": "compute_monthly_payment",
        "description": (
            "Calcula el pago a cuenta mensual de cuarta categoría (FV 616, "
            "tributo 3041) e indica si hay obligación de declararlo."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "year": {"type": "integer"},
                "month": {"type": "integer", "minimum": 1, "maximum": 12},
                "gross_income": {"type": "number", "description": "Ingresos brutos del mes."},
                "retentions": {"type": "number", "description": "Retenciones del mes. Default 0."},
                "profile": {
                    "type": "string",
                    "enum": _PROFILE_VALUES,
                    "description": "Perfil del contribuyente (afecta el umbral).",
                },
            },
            "required": ["year", "month", "gross_income"],
        },
    },
    {
        "name": "compute_retention",
        "description": (
            "Calcula la retención del 8% de un recibo por honorarios. No se "
            "retiene si el recibo es <= S/ 1,500 o hay suspensión vigente."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "year": {"type": "integer"},
                "receipt_amount": {"type": "number", "description": "Monto bruto del recibo."},
                "has_active_suspension": {
                    "type": "boolean",
                    "description": "True si tiene constancia de suspensión de retenciones vigente.",
                },
            },
            "required": ["year", "receipt_amount"],
        },
    },
    {
        "name": "summarize_obligations",
        "description": (
            "Resume las obligaciones formales: declarar mensual, declarar "
            "anual y si puede solicitar suspensión de retenciones."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "year": {"type": "integer"},
                "monthly_income": {"type": "number", "description": "Ingreso mensual representativo."},
                "projected_annual_income": {"type": "number", "description": "Ingreso anual proyectado."},
                "annual_gross": {"type": "number", "description": "Ingreso bruto anual percibido."},
                "profile": {"type": "string", "enum": _PROFILE_VALUES},
            },
            "required": [
                "year",
                "monthly_income",
                "projected_annual_income",
                "annual_gross",
            ],
        },
    },
]


def _profile(value: str | None) -> TaxpayerProfile:
    return TaxpayerProfile(value) if value else TaxpayerProfile.ONLY_4TA


def execute_tool(name: str, tool_input: dict[str, Any]) -> dict[str, Any]:
    """Ejecuta una tool por nombre. Devuelve un dict JSON-serializable.

    Toda la aritmética ocurre en el motor determinístico; aquí solo se
    adaptan tipos. Los errores se devuelven como ``{"error": "..."}``.
    """
    try:
        if name == "compute_annual_tax":
            expenses = [
                DeductibleExpense(
                    expense_type=DeductibleExpenseType(e["expense_type"]),
                    amount_paid=D(e["amount_paid"]),
                    bancarizado=bool(e.get("bancarizado", False)),
                )
                for e in tool_input.get("deductible_expenses", [])
            ]
            annual = AnnualIncome(
                year=int(tool_input["year"]),
                gross_33a=D(tool_input["gross_33a"]) if "gross_33a" in tool_input else None,
                gross_33b=D(tool_input["gross_33b"]) if "gross_33b" in tool_input else None,
                fifth_category_net=D(tool_input.get("fifth_category_net", 0)),
                deductible_expenses=expenses,
                donations=D(tool_input.get("donations", 0)),
                itf_paid=D(tool_input.get("itf_paid", 0)),
                retentions_total=D(tool_input.get("retentions_total", 0)),
                payments_on_account_total=D(tool_input.get("payments_on_account_total", 0)),
            )
            return compute_annual_tax(annual).model_dump(mode="json")

        if name == "compute_monthly_payment":
            result = compute_monthly_payment(
                D(tool_input["gross_income"]),
                D(tool_input.get("retentions", 0)),
                _params(int(tool_input["year"])),
                month=int(tool_input["month"]),
                profile=_profile(tool_input.get("profile")),
            )
            return result.model_dump(mode="json")

        if name == "compute_retention":
            result = compute_retention(
                D(tool_input["receipt_amount"]),
                _params(int(tool_input["year"])),
                has_active_suspension=bool(tool_input.get("has_active_suspension", False)),
            )
            return result.model_dump(mode="json")

        if name == "summarize_obligations":
            result = summarize_obligations(
                monthly_income=D(tool_input["monthly_income"]),
                projected_annual_income=D(tool_input["projected_annual_income"]),
                annual_gross=D(tool_input["annual_gross"]),
                profile=_profile(tool_input.get("profile")),
                params=_params(int(tool_input["year"])),
            )
            return result.model_dump(mode="json")

        return {"error": f"Tool desconocida: {name}"}

    except (ValidationError, ValueError, KeyError, TypeError) as exc:
        return {"error": f"Entrada inválida para {name}: {exc}"}
