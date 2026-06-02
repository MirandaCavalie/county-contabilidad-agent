"""Reproducción del caso práctico OFICIAL de SUNAT (Renta 2024).

Fuente primaria: SUNAT, "Rentas de Trabajo y Fuente Extranjera — Casos
prácticos 2024" (renta.sunat.gob.pe, `Caso practico Renta de Trabajo2024.pdf`),
Sr. Luis Pardo Ayala. UIT 2024 = S/ 5,150 (no está en el registro de producción;
se construye un ``TaxParams`` ad-hoc solo para este test de referencia).

Objetivo: anclar el motor a un cálculo incuestionable de SUNAT y **documentar la
discrepancia de redondeo** (céntimos del motor vs. soles enteros de SUNAT,
RS 025-2000/SUNAT). Ver research/reconciliacion.md §D-2 y OPEN_QUESTIONS.md Q1.
"""

from __future__ import annotations

from decimal import Decimal

from src.config.tax_params import TaxParams
from src.engine.deductions import apply_20_percent_deduction, seven_uit_deduction
from src.money import D, money

# UIT 2024 = 5,150 (DS 309-2023-EF). Umbrales no relevantes para este test.
P2024 = TaxParams(
    year=2024,
    uit=D("5150"),
    monthly_threshold_only_4ta=D("3755"),
    monthly_threshold_director_or_4ta5ta=D("3004"),
    annual_suspension_only_4ta=D("45063"),
    annual_suspension_director_or_4ta5ta=D("36050"),
)

# Cifras oficiales del caso (§I.2 y §III.3 del PDF).
RENTA_BRUTA_4TA = D("186807")
SUNAT_DEDUCCION_20 = D("37361")      # SUNAT redondea 37,361.40 -> 37,361 (soles)
SUNAT_RENTA_NETA_4TA = D("149446")   # 186,807 - 37,361
SUNAT_DEDUCCION_7UIT = D("36050")    # 7 x 5,150


def test_deduccion_20_motor_vs_sunat():
    """El motor (céntimos) calcula 37,361.40; SUNAT (soles enteros) 37,361."""
    ded, capped = apply_20_percent_deduction(RENTA_BRUTA_4TA, P2024)
    # El 20% no topa: 186,807 < 24 UIT (123,600)?  No: 186,807 > 123,600, pero el
    # 20% (37,361.40) sí es < 123,600, así que NO se topa.
    assert capped is False
    # Motor a céntimos:
    assert ded == Decimal("37361.40")
    # SUNAT a soles enteros (RS 025-2000): la fracción .40 < .5 se suprime.
    assert money(ded).to_integral_value() == SUNAT_DEDUCCION_20  # 37,361
    # Delta de redondeo documentado:
    assert ded - SUNAT_DEDUCCION_20 == Decimal("0.40")


def test_renta_neta_4ta_bajo_redondeo_sunat():
    """Con redondeo a soles enteros se reproduce exactamente el neto de SUNAT."""
    ded, _ = apply_20_percent_deduction(RENTA_BRUTA_4TA, P2024)
    # Si se redondea la deducción a soles (criterio SUNAT), el neto coincide:
    neto_sunat = RENTA_BRUTA_4TA - ded.to_integral_value()
    assert neto_sunat == SUNAT_RENTA_NETA_4TA  # 149,446
    # Con céntimos el motor daría 149,445.60 (delta 0.40):
    neto_centimos = RENTA_BRUTA_4TA - ded
    assert neto_centimos == Decimal("149445.60")


def test_deduccion_7uit_2024():
    """7 UIT 2024 = 36,050 (valor entero, sin ambigüedad de redondeo)."""
    assert seven_uit_deduction(P2024) == SUNAT_DEDUCCION_7UIT
