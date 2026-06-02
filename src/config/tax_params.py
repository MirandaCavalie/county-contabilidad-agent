"""Parámetros tributarios de Renta de Cuarta Categoría por año fiscal.

TODO valor tributario vive aquí. El motor de cálculo NUNCA hardcodea cifras:
recibe un ``TaxParams`` y opera sobre él. Cambiar de año = cambiar de tabla.

Fuentes legales:
- UIT 2026: DS 301-2025-EF -> S/ 5,500
- UIT 2025: DS 260-2024-EF -> S/ 5,350
- Umbrales 2026: RS 000390-2025/SUNAT (Art. 3)
- Umbrales 2025: RS 000297-2024/SUNAT (Art. 3) -- PDF oficial verificado
- Escala progresiva: Art. 53 del TUO de la LIR (DS 179-2004-EF)
- Deducción 20%: Art. 45 LIR | Deducción 7 UIT: Art. 46 LIR
- Deducción adicional 3 UIT: Art. 46 penúltimo párrafo LIR
- Retenciones: Art. 74 LIR | Pagos a cuenta: Art. 86 LIR
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from src.money import D


class DeductibleExpenseType(str, Enum):
    """Tipos de gasto que dan derecho a la deducción adicional de hasta 3 UIT."""

    RESTAURANTES_HOTELES_BARES = "restaurantes_hoteles_bares"
    HONORARIOS_MEDICOS = "honorarios_medicos_odontologicos"
    SERVICIOS_PROFESIONALES = "servicios_profesionales"
    ALQUILER_INMUEBLES = "alquiler_inmuebles"
    ESSALUD_TRABAJADORES_HOGAR = "essalud_trabajadores_hogar"


@dataclass(frozen=True)
class TaxBracket:
    """Tramo de la escala progresiva acumulativa, expresado en múltiplos de UIT.

    ``upper_uit`` ``None`` representa "sin límite superior" (último tramo).
    """

    lower_uit: Decimal
    upper_uit: Decimal | None
    rate: Decimal


# Escala progresiva acumulativa (Art. 53 LIR). Idéntica en estructura todos
# los años; solo cambia el valor de la UIT que la monetiza.
PROGRESSIVE_SCALE: tuple[TaxBracket, ...] = (
    TaxBracket(D(0), D(5), D("0.08")),
    TaxBracket(D(5), D(20), D("0.14")),
    TaxBracket(D(20), D(35), D("0.17")),
    TaxBracket(D(35), D(45), D("0.20")),
    TaxBracket(D(45), None, D("0.30")),
)

# Porcentaje deducible por tipo de gasto sustentado (Art. 46 LIR).
DEDUCTIBLE_EXPENSE_RATES: dict[DeductibleExpenseType, Decimal] = {
    DeductibleExpenseType.RESTAURANTES_HOTELES_BARES: D("0.15"),
    DeductibleExpenseType.HONORARIOS_MEDICOS: D("0.30"),
    DeductibleExpenseType.SERVICIOS_PROFESIONALES: D("0.30"),
    DeductibleExpenseType.ALQUILER_INMUEBLES: D("0.30"),
    DeductibleExpenseType.ESSALUD_TRABAJADORES_HOGAR: D("1.00"),
}


@dataclass(frozen=True)
class TaxParams:
    """Tabla de parámetros para un año fiscal concreto."""

    year: int
    uit: Decimal

    # Umbrales mensuales: obliga a presentar pago a cuenta si el ingreso del
    # mes los supera.
    monthly_threshold_only_4ta: Decimal
    monthly_threshold_director_or_4ta5ta: Decimal

    # Umbrales anuales de ingreso proyectado para solicitar suspensión de
    # retenciones (FV 1609).
    annual_suspension_only_4ta: Decimal
    annual_suspension_director_or_4ta5ta: Decimal

    # Constantes de cálculo (estables entre años; parametrizadas igual).
    retention_rate: Decimal = D("0.08")
    retention_min_amount: Decimal = D("1500")  # no se retiene si recibo <= esto
    monthly_payment_rate: Decimal = D("0.08")
    deduction_20_rate: Decimal = D("0.20")
    deduction_20_cap_uit: Decimal = D("24")
    deduction_7uit_units: Decimal = D("7")
    deduction_3uit_cap_uit: Decimal = D("3")
    bancarization_threshold: Decimal = D("2000")
    annual_declaration_uit: Decimal = D("7")  # obligado a DJ anual si bruto > 7 UIT

    progressive_scale: tuple[TaxBracket, ...] = PROGRESSIVE_SCALE

    # ---- Derivados (en soles) -------------------------------------------------
    @property
    def deduction_7uit(self) -> Decimal:
        """Deducción fija sin sustento (Art. 46 LIR)."""
        return self.deduction_7uit_units * self.uit

    @property
    def deduction_20_cap(self) -> Decimal:
        """Tope absoluto de la deducción del 20% (24 UIT, Art. 45 LIR)."""
        return self.deduction_20_cap_uit * self.uit

    @property
    def deduction_3uit_cap(self) -> Decimal:
        """Tope de la deducción adicional por gastos sustentados (3 UIT)."""
        return self.deduction_3uit_cap_uit * self.uit

    @property
    def annual_declaration_threshold(self) -> Decimal:
        """Umbral de ingreso bruto anual que obliga a declarar (7 UIT)."""
        return self.annual_declaration_uit * self.uit

    def deductible_expense_rate(self, expense_type: DeductibleExpenseType) -> Decimal:
        return DEDUCTIBLE_EXPENSE_RATES[expense_type]


_REGISTRY: dict[int, TaxParams] = {
    2026: TaxParams(
        year=2026,
        uit=D("5500"),
        # RS 000390-2025/SUNAT, Art. 3: a) 4,010  b) 3,208  c) 48,125  d) 38,500
        monthly_threshold_only_4ta=D("4010"),
        monthly_threshold_director_or_4ta5ta=D("3208"),
        annual_suspension_only_4ta=D("48125"),
        annual_suspension_director_or_4ta5ta=D("38500"),
    ),
    2025: TaxParams(
        year=2025,
        uit=D("5350"),
        # RS 000297-2024/SUNAT, Art. 3 (PDF oficial verificado):
        #   a) S/ 3,901 mensual  (solo 4ta / 4ta+5ta general)
        #   b) S/ 3,121 mensual  (director 33b / 4ta+5ta especial)
        #   c) S/ 46,813 anual   (suspensión, supuesto a = 8.75 UIT)
        #   d) S/ 37,450 anual   (suspensión, supuesto b = 7 UIT)
        monthly_threshold_only_4ta=D("3901"),
        monthly_threshold_director_or_4ta5ta=D("3121"),
        annual_suspension_only_4ta=D("46813"),
        annual_suspension_director_or_4ta5ta=D("37450"),
    ),
}


def supported_years() -> list[int]:
    """Años fiscales con tabla de parámetros disponible."""
    return sorted(_REGISTRY)


def get_tax_params(year: int) -> TaxParams:
    """Devuelve la tabla de parámetros del año fiscal solicitado.

    Lanza ``ValueError`` si el año no está soportado: preferimos fallar
    explícitamente antes que calcular impuestos con cifras de otro año.
    """
    try:
        return _REGISTRY[year]
    except KeyError as exc:
        disponibles = ", ".join(map(str, supported_years()))
        raise ValueError(
            f"Año fiscal {year} no soportado. Años disponibles: {disponibles}."
        ) from exc
