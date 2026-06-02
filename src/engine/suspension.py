"""Asesor de suspensión de retenciones de cuarta categoría (FV 1609).

Responde el dolor #1 del freelancer: ¿estoy pagando de más vía la retención del
8%? El asesor:
  - evalúa si CALIFICA para suspender (proyección anual <= umbral del perfil),
  - estima su impuesto anual con el motor verificado,
  - proyecta cuánto le retendrían de aquí a fin de año si no suspende,
  - cuantifica el saldo a favor que se le está formando y la caja que dejaría de
    inmovilizar si suspende ahora.

Es una ESTIMACIÓN orientativa, no la liquidación oficial. No promete devoluciones
automáticas: la suspensión se solicita en SOL (FV 1609) y la devolución del saldo
a favor la pide el contribuyente. El LLM no calcula nada de esto.
"""

from __future__ import annotations

from decimal import Decimal

from src.config.tax_params import TaxParams
from src.engine.annual_tax import compute_annual_tax
from src.engine.obligations import can_request_suspension
from src.engine.projection import project_future_retention
from src.models.income import AnnualIncome
from src.models.tax_result import SuspensionAdvice, SuspensionRecommendation
from src.models.taxpayer import TaxpayerProfile
from src.money import money


def _estimated_annual_tax(
    params: TaxParams,
    profile: TaxpayerProfile,
    projected_annual_income: Decimal,
    fifth_category_net: Decimal,
) -> Decimal:
    """Impuesto anual estimado con la proyección de ingresos.

    Supuesto: para el perfil DIRECTOR la proyección se trata como renta del
    inciso b) (sin deducción del 20%); en otro caso, como inciso a). El motor
    verificado hace el cálculo; aquí solo armamos la entrada.
    """
    if profile == TaxpayerProfile.DIRECTOR:
        income = AnnualIncome(
            year=params.year,
            gross_33b=projected_annual_income,
            fifth_category_net=fifth_category_net,
        )
    else:
        income = AnnualIncome(
            year=params.year,
            gross_33a=projected_annual_income,
            fifth_category_net=fifth_category_net,
        )
    return compute_annual_tax(income).computed_tax


def suspension_advice(
    *,
    params: TaxParams,
    profile: TaxpayerProfile = TaxpayerProfile.ONLY_4TA,
    projected_annual_income: Decimal,
    income_received_so_far: Decimal = Decimal("0"),
    retentions_so_far: Decimal = Decimal("0"),
    fifth_category_net: Decimal = Decimal("0"),
) -> SuspensionAdvice:
    """Calcula la asesoría de suspensión de retenciones.

    Parámetros (todos ``Decimal`` en soles):
      - ``projected_annual_income``: bruto de 4ta proyectado para todo el año.
      - ``income_received_so_far``: bruto de 4ta ya percibido a la fecha.
      - ``retentions_so_far``: retenciones de 4ta ya sufridas en el año.
      - ``fifth_category_net``: renta neta de 5ta, si la hay (afecta el impuesto).
    """
    projected = Decimal(projected_annual_income)
    received = Decimal(income_received_so_far)
    ret_so_far = Decimal(retentions_so_far)
    fifth = Decimal(fifth_category_net)

    qualifies = can_request_suspension(projected, profile, params)
    threshold = (
        params.annual_suspension_only_4ta
        if profile == TaxpayerProfile.ONLY_4TA
        else params.annual_suspension_director_or_4ta5ta
    )

    estimated_tax = _estimated_annual_tax(params, profile, projected, fifth)

    # Proyección compartida con F4 (engine/projection.py): no duplicar la lógica.
    remaining_income = projected - received
    if remaining_income < 0:
        remaining_income = Decimal("0")
    future_retention = project_future_retention(remaining_income, params.retention_rate)
    total_retention = money(ret_so_far + future_retention)

    projected_saldo = money(max(Decimal("0"), total_retention - estimated_tax))
    already_overpaid = money(max(Decimal("0"), ret_so_far - estimated_tax))

    # Caja que dejaría de inmovilizar al suspender: la parte de la retención
    # futura que excedería el impuesto que aún falta cubrir.
    remaining_tax = max(Decimal("0"), estimated_tax - ret_so_far)
    cash_savings = money(max(Decimal("0"), future_retention - remaining_tax))

    if not qualifies:
        recommendation = SuspensionRecommendation.NO_CALIFICA
    elif cash_savings > 0:
        # Califica y aún hay retención futura evitable: suspender da ahorro real.
        recommendation = SuspensionRecommendation.SUSPENDER
    else:
        # Califica pero no queda retención futura por evitar (ej. ya percibió todo
        # el año): no hay ahorro por suspender; el foco pasa al saldo a favor.
        recommendation = SuspensionRecommendation.EVALUAR

    notes = _build_notes(
        params=params,
        profile=profile,
        qualifies=qualifies,
        threshold=threshold,
        projected=projected,
        estimated_tax=estimated_tax,
        ret_so_far=ret_so_far,
        future_retention=future_retention,
        already_overpaid=already_overpaid,
        cash_savings=cash_savings,
        recommendation=recommendation,
    )

    return SuspensionAdvice(
        year=params.year,
        qualifies=qualifies,
        suspension_threshold=money(threshold),
        projected_annual_income=money(projected),
        estimated_annual_tax=money(estimated_tax),
        retentions_so_far=money(ret_so_far),
        projected_future_retention=future_retention,
        projected_total_retention=total_retention,
        projected_saldo_a_favor=projected_saldo,
        already_overpaid=already_overpaid,
        cash_savings_by_suspending=cash_savings,
        recommendation=recommendation,
        notes=notes,
    )


def _build_notes(
    *,
    params: TaxParams,
    profile: TaxpayerProfile,
    qualifies: bool,
    threshold: Decimal,
    projected: Decimal,
    estimated_tax: Decimal,
    ret_so_far: Decimal,
    future_retention: Decimal,
    already_overpaid: Decimal,
    cash_savings: Decimal,
    recommendation: SuspensionRecommendation,
) -> list[str]:
    notes: list[str] = []
    if qualifies:
        notes.append(
            f"Calificas para suspender: tu proyección anual S/ {money(projected)} no "
            f"supera el umbral S/ {money(threshold)} ({profile.value})."
        )
    else:
        notes.append(
            f"No calificas para suspender: tu proyección anual S/ {money(projected)} "
            f"supera el umbral S/ {money(threshold)}. Te corresponde retención/pago a cuenta."
        )
    notes.append(f"Impuesto anual estimado: S/ {money(estimated_tax)}.")
    if already_overpaid > 0:
        notes.append(
            f"Ya tienes ~S/ {already_overpaid} de saldo a favor (te retuvieron más que "
            "tu impuesto estimado); puedes pedir su devolución en la DJ anual (FV 1649)."
        )
    if recommendation == SuspensionRecommendation.SUSPENDER:
        if cash_savings > 0:
            notes.append(
                f"Si solicitas la suspensión (FV 1609) en SOL, dejarías de inmovilizar "
                f"~S/ {cash_savings} de aquí a fin de año."
            )
        notes.append(
            "La constancia de suspensión rige desde el día siguiente a la solicitud y "
            "hasta el 31 de diciembre. Entrégala a tus clientes para que no te retengan."
        )
    elif recommendation == SuspensionRecommendation.EVALUAR:
        if already_overpaid > 0:
            notes.append(
                "Ya no queda ingreso por percibir este año para suspender, pero tienes "
                "saldo a favor: enfócate en pedir su devolución en la DJ anual."
            )
        else:
            notes.append(
                "Calificas, pero la retención proyectada no supera tu impuesto estimado: "
                "suspender no te genera mayor ahorro. Evalúa según tu flujo de caja."
            )
    notes.append(
        "Estimación referencial; no reemplaza la declaración ante SUNAT ni a un contador."
    )
    return notes
