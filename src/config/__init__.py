"""Parámetros tributarios parametrizados por año fiscal."""

from src.config.tax_params import (
    DeductibleExpenseType,
    TaxBracket,
    TaxParams,
    get_tax_params,
    supported_years,
)

__all__ = [
    "DeductibleExpenseType",
    "TaxBracket",
    "TaxParams",
    "get_tax_params",
    "supported_years",
]
