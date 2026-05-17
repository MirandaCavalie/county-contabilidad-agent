"""Modelos de datos (Pydantic) de ContaAgente."""

from src.models.income import (
    AnnualIncome,
    DeductibleExpense,
    HonorariumReceipt,
)
from src.models.taxpayer import RentaType, Taxpayer, TaxpayerProfile
from src.models.tax_result import (
    AnnualTaxResult,
    BracketDetail,
    CalculationStep,
    MonthlyPaymentResult,
    ObligationsResult,
    RetentionResult,
)

__all__ = [
    "RentaType",
    "Taxpayer",
    "TaxpayerProfile",
    "HonorariumReceipt",
    "DeductibleExpense",
    "AnnualIncome",
    "CalculationStep",
    "BracketDetail",
    "AnnualTaxResult",
    "MonthlyPaymentResult",
    "RetentionResult",
    "ObligationsResult",
]
