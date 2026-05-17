"""Utilidades para manejo monetario con Decimal.

Todos los montos tributarios se manejan como ``Decimal`` para evitar errores
de punto flotante. ``money`` cuantiza a 2 decimales con redondeo HALF_UP, que
es el criterio estándar para importes en soles.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Union

Number = Union[int, str, Decimal]

CENT = Decimal("0.01")


def D(value: Number) -> Decimal:
    """Construye un ``Decimal`` de forma segura desde int/str/Decimal.

    Se evita pasar ``float`` directamente para no arrastrar imprecisión
    binaria; si llega un float se convierte vía ``str``.
    """
    if isinstance(value, Decimal):
        return value
    if isinstance(value, float):
        return Decimal(str(value))
    return Decimal(value)


def money(value: Number) -> Decimal:
    """Cuantiza un monto a 2 decimales (céntimos) con redondeo HALF_UP."""
    return D(value).quantize(CENT, rounding=ROUND_HALF_UP)
