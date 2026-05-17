"""Ejemplos ejecutables del motor determinístico (no requiere LLM ni API key).

Ejecutar:  python examples/example_calculations.py
"""

import sys
from decimal import Decimal
from pathlib import Path

# Permite ejecutar el script directamente (python examples/example_calculations.py)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config.tax_params import DeductibleExpenseType, get_tax_params  # noqa: E402
from src.engine.annual_tax import compute_annual_tax
from src.engine.monthly_payment import compute_monthly_payment
from src.engine.obligations import summarize_obligations
from src.engine.retentions import compute_retention
from src.models.income import AnnualIncome, DeductibleExpense
from src.models.taxpayer import TaxpayerProfile


def _print_steps(title: str, steps) -> None:
    print(f"\n=== {title} ===")
    for s in steps:
        print(f"  [{s.code}] {s.description}: S/ {s.amount}")


def ejemplo_anual_sunat_2025() -> None:
    """Caso SUNAT: 60,000 brutos 33a en 2025 -> impuesto S/ 844."""
    r = compute_annual_tax(AnnualIncome(year=2025, gross_33a=Decimal("60000")))
    _print_steps("IR anual 2025 — 60,000 (33a)", r.steps)
    print(f"  Renta Neta Imponible: S/ {r.taxable_income}")
    print(f"  Impuesto calculado:   S/ {r.computed_tax}")
    print(f"  ¿Declara anual?:      {r.must_declare_annual}")


def ejemplo_anual_tramos_2026() -> None:
    """200,000 brutos 33a en 2026 -> impuesto S/ 15,705 (3 tramos)."""
    r = compute_annual_tax(AnnualIncome(year=2026, gross_33a=Decimal("200000")))
    print("\n=== IR anual 2026 — 200,000 (33a) ===")
    for b in r.brackets:
        techo = "∞" if b.upper is None else f"S/ {b.upper}"
        print(f"  Tramo S/ {b.lower}–{techo} @ {b.rate}: base S/ {b.base} -> S/ {b.tax}")
    print(f"  Impuesto total: S/ {r.computed_tax}")


def ejemplo_con_gastos_3uit_2026() -> None:
    """120,000 brutos 33a + gastos sustentados (Test 8)."""
    r = compute_annual_tax(
        AnnualIncome(
            year=2026,
            gross_33a=Decimal("120000"),
            deductible_expenses=[
                DeductibleExpense(
                    expense_type=DeductibleExpenseType.RESTAURANTES_HOTELES_BARES,
                    amount_paid=Decimal("20000"),
                    bancarizado=True,
                ),
                DeductibleExpense(
                    expense_type=DeductibleExpenseType.HONORARIOS_MEDICOS,
                    amount_paid=Decimal("10000"),
                    bancarizado=True,
                ),
                DeductibleExpense(
                    expense_type=DeductibleExpenseType.SERVICIOS_PROFESIONALES,
                    amount_paid=Decimal("15000"),
                    bancarizado=True,
                ),
            ],
        )
    )
    print("\n=== IR anual 2026 — 120,000 (33a) + 3 UIT gastos ===")
    print(f"  Deducción 20%:        S/ {r.deduction_20}")
    print(f"  Deducción 7 UIT:      S/ {r.deduction_7uit}")
    print(f"  Gastos sustentados:   S/ {r.deduction_3uit}")
    print(f"  Renta Neta Imponible: S/ {r.taxable_income}")


def ejemplo_mensual_y_retencion() -> None:
    p = get_tax_params(2026)
    ret = compute_retention(Decimal("5000"), p)
    print(f"\n=== Retención recibo S/ 5,000 (2026) ===\n  {ret.reason} -> S/ {ret.retention}")

    mp = compute_monthly_payment(Decimal("8000"), Decimal("400"), p, month=3)
    print("\n=== Pago a cuenta — ingresos 8,000, retención 400 (2026) ===")
    print(f"  Pago a cuenta: S/ {mp.payment_due}  (obligado: {mp.is_obligated})")


def ejemplo_obligaciones() -> None:
    p = get_tax_params(2026)
    o = summarize_obligations(
        monthly_income=Decimal("5000"),
        projected_annual_income=Decimal("60000"),
        annual_gross=Decimal("60000"),
        profile=TaxpayerProfile.ONLY_4TA,
        params=p,
    )
    print("\n=== Obligaciones 2026 (solo 4ta, 60,000 anual) ===")
    for n in o.notes:
        print(f"  - {n}")


if __name__ == "__main__":
    ejemplo_anual_sunat_2025()
    ejemplo_anual_tramos_2026()
    ejemplo_con_gastos_3uit_2026()
    ejemplo_mensual_y_retencion()
    ejemplo_obligaciones()
    print("\nNota: estimaciones referenciales; no reemplazan la DJ oficial ante SUNAT.")
