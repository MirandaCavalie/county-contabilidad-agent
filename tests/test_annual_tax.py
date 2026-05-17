"""Tests del IR anual y de la escala progresiva (Art. 53 LIR)."""

from decimal import Decimal

from src.config.tax_params import get_tax_params
from src.engine.annual_tax import compute_annual_tax, progressive_tax
from src.models.income import AnnualIncome

P2026 = get_tax_params(2026)
P2025 = get_tax_params(2025)


def test_progressive_zero():
    tax, brackets = progressive_tax(Decimal("0"), P2026)
    assert tax == Decimal("0.00")
    assert brackets == []


def test_progressive_negative():
    tax, brackets = progressive_tax(Decimal("-5000"), P2026)
    assert tax == Decimal("0.00")
    assert brackets == []


def test_progressive_single_bracket_2025():
    # Renta Neta Imponible 10,550 (Test 2) -> primer tramo 8%
    tax, brackets = progressive_tax(Decimal("10550"), P2025)
    assert tax == Decimal("844.00")
    assert len(brackets) == 1
    assert brackets[0].rate == Decimal("0.08")


def test_progressive_multiple_brackets_2026():
    # Test 3: Renta Neta Imponible 121,500
    tax, brackets = progressive_tax(Decimal("121500"), P2026)
    assert tax == Decimal("15705.00")
    assert len(brackets) == 3
    assert brackets[0].tax == Decimal("2200.00")   # 27,500 x 8%
    assert brackets[1].tax == Decimal("11550.00")  # 82,500 x 14%
    assert brackets[2].tax == Decimal("1955.00")   # 11,500 x 17%


def test_progressive_example_40000_2026():
    # Ejemplo del prompt: 27,500 x 8% + 12,500 x 14% = 3,950
    tax, _ = progressive_tax(Decimal("40000"), P2026)
    assert tax == Decimal("3950.00")


def test_case1_low_income_not_obligated():
    # Test 1: 2026, 35,000 (33a). No obligado a declarar anual.
    result = compute_annual_tax(AnnualIncome(year=2026, gross_33a=Decimal("35000")))
    assert result.must_declare_annual is False  # 35,000 < 38,500
    assert result.taxable_income == Decimal("0.00")  # 28,000 - 38,500 < 0
    assert result.computed_tax == Decimal("0.00")


def test_case2_sunat_example_2025():
    # Test 2: 2025, 60,000 (33a)
    result = compute_annual_tax(AnnualIncome(year=2025, gross_33a=Decimal("60000")))
    assert result.deduction_20 == Decimal("12000.00")
    assert result.net_income_4ta == Decimal("48000.00")
    assert result.deduction_7uit == Decimal("37450.00")
    assert result.taxable_income == Decimal("10550.00")
    assert result.computed_tax == Decimal("844.00")


def test_case3_multiple_brackets_2026():
    # Test 3: 2026, 200,000 (33a)
    result = compute_annual_tax(AnnualIncome(year=2026, gross_33a=Decimal("200000")))
    assert result.deduction_20 == Decimal("40000.00")
    assert result.net_income_4ta == Decimal("160000.00")
    assert result.taxable_income == Decimal("121500.00")
    assert result.computed_tax == Decimal("15705.00")


def test_case4_20pct_capped_2026():
    # Test 4: 2026, 700,000 (33a) -> deducción topada en 24 UIT
    result = compute_annual_tax(AnnualIncome(year=2026, gross_33a=Decimal("700000")))
    assert result.deduction_20 == Decimal("132000.00")
    assert result.deduction_20_capped is True
    assert result.net_income_4ta == Decimal("568000.00")


def test_case5_director_33b_2026():
    # Test 5: 2026, 80,000 (33b) -> sin deducción del 20%
    result = compute_annual_tax(AnnualIncome(year=2026, gross_33b=Decimal("80000")))
    assert result.deduction_20 == Decimal("0.00")
    assert result.net_income_4ta == Decimal("80000.00")
    assert result.taxable_income == Decimal("41500.00")


def test_case8_with_3uit_expenses_2026():
    # Test 8: 2026, 120,000 (33a) + gastos sustentados
    from src.config.tax_params import DeductibleExpenseType
    from src.models.income import DeductibleExpense

    result = compute_annual_tax(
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
    assert result.deduction_20 == Decimal("24000.00")
    assert result.net_income_4ta == Decimal("96000.00")
    assert result.deduction_7uit == Decimal("38500.00")
    assert result.deduction_3uit == Decimal("10500.00")
    assert result.taxable_income == Decimal("47000.00")


def test_credits_saldo_a_favor():
    # Retenciones mayores al impuesto -> saldo a favor (balance negativo)
    result = compute_annual_tax(
        AnnualIncome(
            year=2025,
            gross_33a=Decimal("60000"),
            retentions_total=Decimal("1000"),
        )
    )
    # Impuesto 844 - 1,000 retenciones = -156 (saldo a favor)
    assert result.computed_tax == Decimal("844.00")
    assert result.balance == Decimal("-156.00")


def test_receipts_aggregation():
    # Ingresos vía lista de recibos, agregados por tipo de renta
    from src.models.income import HonorariumReceipt
    from src.models.taxpayer import RentaType

    result = compute_annual_tax(
        AnnualIncome(
            year=2026,
            receipts=[
                HonorariumReceipt(amount=Decimal("100000"), month=1, renta_type=RentaType.ART_33A),
                HonorariumReceipt(amount=Decimal("100000"), month=2, renta_type=RentaType.ART_33A),
            ],
        )
    )
    assert result.gross_33a == Decimal("200000.00")
    assert result.taxable_income == Decimal("121500.00")
