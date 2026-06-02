"""Endpoints FastAPI.

Los endpoints de cálculo son determinísticos (no usan LLM): validan la
entrada con Pydantic y delegan en el motor. El endpoint del agente es el
único que usa el LLM.
"""

from __future__ import annotations

from decimal import Decimal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from src.config.tax_params import get_tax_params, supported_years
from src.engine.annual_tax import compute_annual_tax
from src.engine.monthly_payment import compute_monthly_payment
from src.engine.obligations import summarize_obligations
from src.engine.projection import compute_projection
from src.engine.retentions import compute_retention
from src.engine.suspension import suspension_advice
from src.models.income import AnnualIncome
from src.models.tax_result import (
    AnnualTaxResult,
    MonthlyPaymentResult,
    ObligationsResult,
    ProjectionResult,
    RetentionResult,
    SuspensionAdvice,
)
from src.models.taxpayer import TaxpayerProfile


class MonthlyPaymentRequest(BaseModel):
    year: int
    month: int = Field(ge=1, le=12)
    gross_income: Decimal = Field(ge=0)
    retentions: Decimal = Field(default=Decimal("0"), ge=0)
    profile: TaxpayerProfile = TaxpayerProfile.ONLY_4TA


class RetentionRequest(BaseModel):
    year: int
    receipt_amount: Decimal = Field(gt=0)
    has_active_suspension: bool = False


class ObligationsRequest(BaseModel):
    year: int
    monthly_income: Decimal = Field(ge=0)
    projected_annual_income: Decimal = Field(ge=0)
    annual_gross: Decimal = Field(ge=0)
    profile: TaxpayerProfile = TaxpayerProfile.ONLY_4TA


class SuspensionRequest(BaseModel):
    year: int
    profile: TaxpayerProfile = TaxpayerProfile.ONLY_4TA
    projected_annual_income: Decimal = Field(ge=0)
    income_received_so_far: Decimal = Field(default=Decimal("0"), ge=0)
    retentions_so_far: Decimal = Field(default=Decimal("0"), ge=0)
    fifth_category_net: Decimal = Field(default=Decimal("0"), ge=0)


class ProjectionRequest(BaseModel):
    year: int
    profile: TaxpayerProfile = TaxpayerProfile.ONLY_4TA
    income_received_so_far: Decimal = Field(ge=0)
    remaining_income: Decimal = Field(ge=0)
    retentions_so_far: Decimal = Field(default=Decimal("0"), ge=0)
    payments_on_account_so_far: Decimal = Field(default=Decimal("0"), ge=0)
    fifth_category_net: Decimal = Field(default=Decimal("0"), ge=0)
    months_remaining: int = Field(default=0, ge=0, le=12)


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str


def _params_or_404(year: int):
    try:
        return get_tax_params(year)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


def create_app() -> FastAPI:
    app = FastAPI(
        title="ContaAgente",
        version="0.1.0",
        description="Cálculo del Impuesto a la Renta de Cuarta Categoría (Perú).",
    )

    # CORS para el frontend de desarrollo (Vite). En producción se restringe al
    # dominio real. No habilita credenciales: la API es stateless y sin cookies.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ],
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok", "supported_years": supported_years()}

    @app.post("/api/v1/annual-tax", response_model=AnnualTaxResult)
    def annual_tax(payload: AnnualIncome) -> AnnualTaxResult:
        _params_or_404(payload.year)
        return compute_annual_tax(payload)

    @app.post("/api/v1/monthly-payment", response_model=MonthlyPaymentResult)
    def monthly_payment(payload: MonthlyPaymentRequest) -> MonthlyPaymentResult:
        params = _params_or_404(payload.year)
        return compute_monthly_payment(
            payload.gross_income,
            payload.retentions,
            params,
            month=payload.month,
            profile=payload.profile,
        )

    @app.post("/api/v1/retention", response_model=RetentionResult)
    def retention(payload: RetentionRequest) -> RetentionResult:
        params = _params_or_404(payload.year)
        return compute_retention(
            payload.receipt_amount,
            params,
            has_active_suspension=payload.has_active_suspension,
        )

    @app.post("/api/v1/obligations", response_model=ObligationsResult)
    def obligations(payload: ObligationsRequest) -> ObligationsResult:
        params = _params_or_404(payload.year)
        return summarize_obligations(
            monthly_income=payload.monthly_income,
            projected_annual_income=payload.projected_annual_income,
            annual_gross=payload.annual_gross,
            profile=payload.profile,
            params=params,
        )

    @app.post("/api/v1/suspension-advice", response_model=SuspensionAdvice)
    def suspension(payload: SuspensionRequest) -> SuspensionAdvice:
        params = _params_or_404(payload.year)
        return suspension_advice(
            params=params,
            profile=payload.profile,
            projected_annual_income=payload.projected_annual_income,
            income_received_so_far=payload.income_received_so_far,
            retentions_so_far=payload.retentions_so_far,
            fifth_category_net=payload.fifth_category_net,
        )

    @app.post("/api/v1/projection", response_model=ProjectionResult)
    def projection(payload: ProjectionRequest) -> ProjectionResult:
        params = _params_or_404(payload.year)
        return compute_projection(
            params=params,
            profile=payload.profile,
            income_received_so_far=payload.income_received_so_far,
            remaining_income=payload.remaining_income,
            retentions_so_far=payload.retentions_so_far,
            payments_on_account_so_far=payload.payments_on_account_so_far,
            fifth_category_net=payload.fifth_category_net,
            months_remaining=payload.months_remaining,
        )

    @app.post("/api/v1/agent/chat", response_model=ChatResponse)
    def agent_chat(payload: ChatRequest) -> ChatResponse:
        # Import perezoso: el SDK del LLM no debe ser requisito para los
        # endpoints de cálculo (que son la mayoría del valor del MVP).
        import anthropic

        from src.agent.agent import ContaAgente

        try:
            agent = ContaAgente()
            reply = agent.chat(payload.message)
        except anthropic.AuthenticationError as exc:
            raise HTTPException(
                status_code=503,
                detail="Falta o es inválida ANTHROPIC_API_KEY en el servidor.",
            ) from exc
        return ChatResponse(reply=reply)

    return app


app = create_app()
