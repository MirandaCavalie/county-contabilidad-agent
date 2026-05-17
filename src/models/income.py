"""Modelos de ingresos: recibos por honorarios, gastos y agregado anual."""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field, model_validator

from src.config.tax_params import DeductibleExpenseType
from src.models.taxpayer import RentaType


class HonorariumReceipt(BaseModel):
    """Un recibo por honorarios electrónico."""

    amount: Decimal = Field(gt=0, description="Monto bruto del recibo en soles")
    month: int = Field(ge=1, le=12, description="Mes de percepción (1-12)")
    renta_type: RentaType = RentaType.ART_33A
    retention: Decimal | None = Field(
        default=None,
        ge=0,
        description="Retención efectivamente aplicada; si es None se calcula.",
    )


class DeductibleExpense(BaseModel):
    """Gasto sustentado que da derecho a la deducción adicional de 3 UIT."""

    expense_type: DeductibleExpenseType
    amount_paid: Decimal = Field(gt=0, description="Monto total pagado en soles")
    bancarizado: bool = Field(
        default=False,
        description="Pago canalizado por medio bancario (obligatorio si >= S/ 2,000).",
    )


class AnnualIncome(BaseModel):
    """Insumo del cálculo anual.

    Acepta dos formas de declarar los ingresos de 4ta:
    - Lista de ``receipts`` (se agregan por tipo de renta), o
    - Montos agregados ``gross_33a`` / ``gross_33b``.

    Si se proveen ambas, los agregados explícitos tienen prioridad.
    """

    year: int
    receipts: list[HonorariumReceipt] = Field(default_factory=list)
    gross_33a: Decimal | None = Field(default=None, ge=0)
    gross_33b: Decimal | None = Field(default=None, ge=0)

    fifth_category_net: Decimal = Field(
        default=Decimal("0"), ge=0, description="Renta neta de 5ta categoría, si hay."
    )
    deductible_expenses: list[DeductibleExpense] = Field(default_factory=list)
    donations: Decimal = Field(default=Decimal("0"), ge=0)
    itf_paid: Decimal = Field(default=Decimal("0"), ge=0)

    retentions_total: Decimal = Field(
        default=Decimal("0"), ge=0, description="Retenciones de 4ta del año."
    )
    payments_on_account_total: Decimal = Field(
        default=Decimal("0"), ge=0, description="Pagos a cuenta ya realizados."
    )

    @model_validator(mode="after")
    def _require_some_income_source(self) -> "AnnualIncome":
        if not self.receipts and self.gross_33a is None and self.gross_33b is None:
            raise ValueError(
                "Debe indicar 'receipts' o al menos uno de 'gross_33a'/'gross_33b'."
            )
        return self

    def resolved_gross_33a(self) -> Decimal:
        """Bruto del Art. 33a: el agregado explícito o la suma de recibos."""
        if self.gross_33a is not None:
            return self.gross_33a
        return sum(
            (r.amount for r in self.receipts if r.renta_type == RentaType.ART_33A),
            Decimal("0"),
        )

    def resolved_gross_33b(self) -> Decimal:
        """Bruto del Art. 33b: el agregado explícito o la suma de recibos."""
        if self.gross_33b is not None:
            return self.gross_33b
        return sum(
            (r.amount for r in self.receipts if r.renta_type == RentaType.ART_33B),
            Decimal("0"),
        )
