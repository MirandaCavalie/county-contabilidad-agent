"""Modelos de salida: resultados con desglose paso a paso para auditoría."""

from __future__ import annotations

from decimal import Decimal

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
