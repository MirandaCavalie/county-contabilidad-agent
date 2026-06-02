"""Tests de la API REST (endpoints determinísticos, sin LLM)."""

from decimal import Decimal

from fastapi.testclient import TestClient

from src.api.routes import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert 2026 in r.json()["supported_years"]


def test_annual_tax_endpoint_sunat_case():
    r = client.post("/api/v1/annual-tax", json={"year": 2025, "gross_33a": "60000"})
    assert r.status_code == 200
    body = r.json()
    assert Decimal(str(body["computed_tax"])) == Decimal("844.00")
    assert Decimal(str(body["taxable_income"])) == Decimal("10550.00")


def test_monthly_payment_endpoint():
    r = client.post(
        "/api/v1/monthly-payment",
        json={"year": 2026, "month": 3, "gross_income": "8000", "retentions": "400"},
    )
    assert r.status_code == 200
    assert Decimal(str(r.json()["payment_due"])) == Decimal("240.00")


def test_retention_endpoint_below_threshold():
    r = client.post(
        "/api/v1/retention", json={"year": 2026, "receipt_amount": "1500"}
    )
    assert r.status_code == 200
    body = r.json()
    assert body["applied"] is False
    assert Decimal(str(body["retention"])) == Decimal("0.00")


def test_obligations_endpoint():
    r = client.post(
        "/api/v1/obligations",
        json={
            "year": 2026,
            "monthly_income": "5000",
            "projected_annual_income": "60000",
            "annual_gross": "60000",
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["must_declare_annual"] is True
    assert body["can_request_suspension"] is False


def test_suspension_advice_endpoint_recommends_suspending():
    r = client.post(
        "/api/v1/suspension-advice",
        json={
            "year": 2026,
            "profile": "only_4ta",
            "projected_annual_income": "36000",
            "income_received_so_far": "18000",
            "retentions_so_far": "1440",
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["qualifies"] is True
    assert body["recommendation"] == "suspender"
    assert Decimal(str(body["estimated_annual_tax"])) == Decimal("0.00")
    assert Decimal(str(body["cash_savings_by_suspending"])) == Decimal("1440.00")


def test_projection_endpoint():
    r = client.post(
        "/api/v1/projection",
        json={
            "year": 2026,
            "profile": "only_4ta",
            "income_received_so_far": "60000",
            "remaining_income": "60000",
            "retentions_so_far": "4800",
            "months_remaining": 6,
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert Decimal(str(body["projected_annual_income"])) == Decimal("120000.00")
    assert Decimal(str(body["projected_balance"])) == Decimal("1600.00")
    assert Decimal(str(body["recommended_monthly_reserve"])) == Decimal("266.67")
    assert Decimal(str(body["annual"]["computed_tax"])) == Decimal("6400.00")


def test_unsupported_year_returns_404():
    r = client.post("/api/v1/annual-tax", json={"year": 1999, "gross_33a": "60000"})
    assert r.status_code == 404
