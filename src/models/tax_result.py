"""Modelos de salida: resultados con desglose paso a paso para auditoría."""

from __future__ import annotations

from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, Field


class CalculationStep(BaseModel):
    """Una línea del desglose auditable de un cálculo."""

    code: str = Field(description="Identificador corto del paso, p.ej. 'PASO_2'.")
    description: str
    amount: Decimal


class BracketDetail(BaseModel):
    """Detalle de un tramo aplicado de la escala progresiva."""

    lower: Decimal
    upper: Decimal | None
    rate: Decimal
    base: Decimal = Field(description="Base imponible que cae en este tramo.")
    tax: Decimal = Field(description="Impuesto generado por este tramo.")


class AnnualTaxResult(BaseModel):
    """Resultado completo del Impuesto a la Renta anual de 4ta categoría."""

    year: int
    gross_33a: Decimal
    gross_33b: Decimal
    gross_total: Decimal

    deduction_20: Decimal
    deduction_20_capped: bool = Field(
        description="True si la deducción del 20% se topó en 24 UIT."
    )
    net_income_4ta: Decimal
    fifth_category_net: Decimal
    net_work_income: Decimal

    deduction_7uit: Decimal
    deduction_3uit: Decimal
    donations_deducted: Decimal
    itf_deducted: Decimal

    taxable_income: Decimal
    brackets: list[BracketDetail]
    computed_tax: Decimal

    retentions_total: Decimal
    payments_on_account_total: Decimal
    balance: Decimal = Field(
        description="Positivo = saldo a pagar; negativo = saldo a favor."
    )
    must_declare_annual: bool

    steps: list[CalculationStep]


class MonthlyPaymentResult(BaseModel):
    """Resultado del pago a cuenta mensual (FV 616, tributo 3041)."""

    year: int
    month: int
    gross_income: Decimal
    rate: Decimal
    gross_tax: Decimal = Field(description="Ingresos del mes x tasa.")
    retentions: Decimal
    payment_due: Decimal = Field(description="Pago a cuenta a abonar (>= 0).")
    is_obligated: bool
    steps: list[CalculationStep]


class RetentionResult(BaseModel):
    """Resultado del cálculo de retención de un recibo por honorarios."""

    receipt_amount: Decimal
    rate: Decimal
    retention: Decimal
    applied: bool
    reason: str


class ObligationsResult(BaseModel):
    """Resumen de obligaciones formales del contribuyente."""

    year: int
    must_declare_monthly: bool
    monthly_threshold: Decimal
    must_declare_annual: bool
    annual_threshold: Decimal
    can_request_suspension: bool
    suspension_threshold: Decimal
    notes: list[str]


class SuspensionRecommendation(str, Enum):
    """Recomendación del asesor de suspensión de retenciones."""

    SUSPENDER = "suspender"          # califica y hoy estaría pagando de más
    EVALUAR = "evaluar"              # califica, pero la retención no excede el impuesto
    NO_CALIFICA = "no_califica"      # proyección anual supera el umbral


class SuspensionAdvice(BaseModel):
    """Asesoría de suspensión de retenciones de 4ta (FV 1609).

    Es una ESTIMACIÓN orientativa, no la liquidación oficial. Todos los montos
    salen del motor verificado; las proyecciones de retención futura asumen una
    retención del 8% sobre lo que falta percibir en el año (cota superior).
    """

    year: int
    qualifies: bool = Field(description="Proyección anual <= umbral del perfil.")
    suspension_threshold: Decimal
    projected_annual_income: Decimal

    estimated_annual_tax: Decimal = Field(
        description="Impuesto anual estimado con la proyección de ingresos."
    )
    retentions_so_far: Decimal = Field(description="Retenciones ya sufridas en el año.")
    projected_future_retention: Decimal = Field(
        description="Retención estimada de aquí a fin de año si NO suspende (8% de lo que falta percibir)."
    )
    projected_total_retention: Decimal = Field(
        description="Retenciones del año completas si no suspende (sufridas + futuras)."
    )

    projected_saldo_a_favor: Decimal = Field(
        description="Saldo a favor estimado al cierre si no hace nada (retención total - impuesto)."
    )
    already_overpaid: Decimal = Field(
        description="Saldo a favor ya acumulado a la fecha (retenciones sufridas - impuesto estimado)."
    )
    cash_savings_by_suspending: Decimal = Field(
        description="Caja que dejaría de inmovilizar si suspende ahora (retención futura que sería exceso)."
    )

    recommendation: SuspensionRecommendation
    notes: list[str]


class ProjectionResult(BaseModel):
    """Proyección "sin sorpresas" de la liquidación anual a fin de año.

    Reutiliza el motor anual: si se alimenta con los ingresos reales del año
    completo, ``annual`` y ``projected_balance`` coinciden exactamente con la
    calculadora anual.
    """

    year: int
    income_received_so_far: Decimal
    remaining_income: Decimal
    projected_annual_income: Decimal

    annual: AnnualTaxResult = Field(
        description="Liquidación anual proyectada completa (impuesto, saldo, desglose)."
    )
    retentions_so_far: Decimal
    payments_so_far: Decimal
    projected_balance: Decimal = Field(
        description="Saldo proyectado a fin de año: positivo = a pagar; negativo = a favor."
    )
    recommended_monthly_reserve: Decimal = Field(
        description="Cuánto reservar por mes para cubrir el saldo a pagar (0 si no aplica)."
    )
    notes: list[str]
