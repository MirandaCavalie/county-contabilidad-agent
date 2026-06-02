"""Proyección de ingresos y de la liquidación anual ("sin sorpresas").

Primitivas PURAS compartidas: tanto el asesor de suspensión como F4 (proyección
anual) proyectan el ingreso y la retención futura con estas funciones, para no
duplicar la lógica. ``compute_projection`` reutiliza el motor anual verificado,
de modo que proyectar con los ingresos reales del año completo da EXACTAMENTE el
mismo resultado que la calculadora anual.

El LLM no calcula nada de esto.
"""

from __future__ import annotations

from decimal import Decimal

from src.config.tax_params import TaxParams
from src.engine.annual_tax import compute_annual_tax
from src.models.income import AnnualIncome
from src.models.tax_result import ProjectionResult
from src.models.taxpayer import TaxpayerProfile
from src.money import money


def project_annual_income(
    income_received_so_far: Decimal, remaining_income: Decimal
) -> Decimal:
    """Ingreso anual proyectado = percibido a la fecha + estimación de lo que falta.

    Ambas partes se truncan a >= 0 (no tiene sentido un ingreso negativo).
    """
    received = max(Decimal("0"), Decimal(income_received_so_far))
    remaining = max(Decimal("0"), Decimal(remaining_income))
    return received + remaining


def project_future_retention(
    remaining_income: Decimal, retention_rate: Decimal
) -> Decimal:
    """Retención futura estimada: tasa sobre lo que falta percibir.

    Es una COTA SUPERIOR: asume que todo el ingreso restante está sujeto a
    retención. No distingue el tipo de pagador ni la regla de S/ 1,500 por
    recibo (ver OPEN_QUESTIONS Q10).
    """
    remaining = max(Decimal("0"), Decimal(remaining_income))
    return money(remaining * retention_rate)


def remaining_from_monthly_average(
    monthly_average: Decimal, months_remaining: int
) -> Decimal:
    """Estimación del ingreso restante = promedio mensual x meses que faltan."""
    avg = max(Decimal("0"), Decimal(monthly_average))
    months = max(0, int(months_remaining))
    return avg * months


def compute_projection(
    *,
    params: TaxParams,
    profile: TaxpayerProfile = TaxpayerProfile.ONLY_4TA,
    income_received_so_far: Decimal,
    remaining_income: Decimal,
    retentions_so_far: Decimal = Decimal("0"),
    payments_on_account_so_far: Decimal = Decimal("0"),
    fifth_category_net: Decimal = Decimal("0"),
    months_remaining: int = 0,
) -> ProjectionResult:
    """Proyecta la liquidación anual a fin de año.

    Arma el ingreso anual proyectado y lo pasa por el motor anual verificado, con
    las retenciones y pagos a cuenta ya hechos como créditos. El saldo resultante
    es el saldo proyectado a fin de año (a favor del fisco si es positivo).

    ``months_remaining`` (opcional) se usa solo para sugerir cuánto reservar por
    mes y no descapitalizarse; no afecta el cálculo del impuesto.
    """
    received = max(Decimal("0"), Decimal(income_received_so_far))
    remaining = max(Decimal("0"), Decimal(remaining_income))
    projected_income = project_annual_income(received, remaining)
    fifth = max(Decimal("0"), Decimal(fifth_category_net))
    ret_so_far = max(Decimal("0"), Decimal(retentions_so_far))
    pac_so_far = max(Decimal("0"), Decimal(payments_on_account_so_far))

    if profile == TaxpayerProfile.DIRECTOR:
        income = AnnualIncome(
            year=params.year,
            gross_33b=projected_income,
            fifth_category_net=fifth,
            retentions_total=ret_so_far,
            payments_on_account_total=pac_so_far,
        )
    else:
        income = AnnualIncome(
            year=params.year,
            gross_33a=projected_income,
            fifth_category_net=fifth,
            retentions_total=ret_so_far,
            payments_on_account_total=pac_so_far,
        )

    annual = compute_annual_tax(income)
    projected_balance = annual.balance  # ya es money() en el motor

    months = max(0, int(months_remaining))
    if projected_balance > 0 and months > 0:
        recommended_reserve = money(projected_balance / months)
    else:
        recommended_reserve = money(0)

    notes = _build_notes(
        projected_income=projected_income,
        projected_balance=projected_balance,
        recommended_reserve=recommended_reserve,
        months=months,
    )

    return ProjectionResult(
        year=params.year,
        income_received_so_far=money(received),
        remaining_income=money(remaining),
        projected_annual_income=money(projected_income),
        annual=annual,
        retentions_so_far=money(ret_so_far),
        payments_so_far=money(pac_so_far),
        projected_balance=projected_balance,
        recommended_monthly_reserve=recommended_reserve,
        notes=notes,
    )


def _build_notes(
    *,
    projected_income: Decimal,
    projected_balance: Decimal,
    recommended_reserve: Decimal,
    months: int,
) -> list[str]:
    notes: list[str] = []
    notes.append(
        f"Proyección basada en un ingreso anual estimado de S/ {money(projected_income)}. "
        "Cambiará si tus ingresos del resto del año cambian (p. ej. entra un proyecto grande)."
    )
    if projected_balance > 0:
        notes.append(
            f"A este ritmo, en la regularización anual tendrías que PAGAR ~S/ {projected_balance}."
        )
        if recommended_reserve > 0 and months > 0:
            notes.append(
                f"Para no descapitalizarte, reserva ~S/ {recommended_reserve} al mes "
                f"durante los {months} meses que faltan."
            )
    elif projected_balance < 0:
        notes.append(
            f"A este ritmo terminarías con saldo a FAVOR de ~S/ {money(abs(projected_balance))} "
            "(podrías pedir devolución o evaluar suspender retenciones)."
        )
    else:
        notes.append("A este ritmo tu saldo a fin de año sería ~0.")
    notes.append(
        "Estimación referencial; no reemplaza la declaración ante SUNAT ni a un contador."
    )
    return notes
