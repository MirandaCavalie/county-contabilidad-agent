"""Modelo del contribuyente y clasificación de rentas de 4ta categoría."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class RentaType(str, Enum):
    """Tipo de renta de cuarta categoría (Art. 33 LIR).

    - ``ART_33A``: ejercicio individual de profesión, arte, ciencia u oficio.
      Da derecho a la deducción del 20%.
    - ``ART_33B``: director de empresas, síndico, mandatario, gestor de
      negocios, albacea, regidor municipal, consejero regional.
      NO da derecho a la deducción del 20%.
    """

    ART_33A = "33a"
    ART_33B = "33b"


class TaxpayerProfile(str, Enum):
    """Perfil del contribuyente para resolver umbrales mensuales/anuales.

    Los directores/síndicos y quienes perciben 4ta + 5ta usan el mismo
    (menor) umbral, por eso comparten categoría.
    """

    ONLY_4TA = "only_4ta"
    FOURTH_AND_FIFTH = "4ta_5ta"
    DIRECTOR = "director"


class Taxpayer(BaseModel):
    """Datos del trabajador independiente."""

    full_name: str | None = None
    document_id: str | None = Field(default=None, description="DNI o RUC")
    profile: TaxpayerProfile = TaxpayerProfile.ONLY_4TA
    has_active_suspension: bool = Field(
        default=False,
        description="Tiene constancia de suspensión de retenciones vigente (FV 1609).",
    )
