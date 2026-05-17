"""Tests del dispatcher de tools y del bucle agéntico (sin red, sin LLM real)."""

from types import SimpleNamespace

from src.agent.agent import ContaAgente
from src.agent.tools import TOOLS, execute_tool


def test_tools_schema_is_stable_and_named():
    names = [t["name"] for t in TOOLS]
    assert names == [
        "compute_annual_tax",
        "compute_monthly_payment",
        "compute_retention",
        "summarize_obligations",
    ]


def test_execute_annual_tax_sunat_case():
    out = execute_tool("compute_annual_tax", {"year": 2025, "gross_33a": 60000})
    assert out["computed_tax"] == "844.00"
    assert out["taxable_income"] == "10550.00"


def test_execute_retention():
    out = execute_tool("compute_retention", {"year": 2026, "receipt_amount": 5000})
    assert out["retention"] == "400.00"
    assert out["applied"] is True


def test_execute_monthly_payment():
    out = execute_tool(
        "compute_monthly_payment",
        {"year": 2026, "month": 3, "gross_income": 8000, "retentions": 400},
    )
    assert out["payment_due"] == "240.00"


def test_execute_tool_unknown():
    out = execute_tool("does_not_exist", {})
    assert "error" in out


def test_execute_tool_invalid_year():
    out = execute_tool("compute_retention", {"year": 1999, "receipt_amount": 5000})
    assert "error" in out


# --- Bucle agéntico con cliente simulado --------------------------------------


class _StubMessages:
    def __init__(self, scripted):
        self._scripted = list(scripted)
        self.calls = 0

    def create(self, **kwargs):
        resp = self._scripted[self.calls]
        self.calls += 1
        return resp


class _StubClient:
    def __init__(self, scripted):
        self.messages = _StubMessages(scripted)


def _text(t):
    return SimpleNamespace(type="text", text=t)


def _tool_use(tid, name, inp):
    return SimpleNamespace(type="tool_use", id=tid, name=name, input=inp)


def test_agent_loop_executes_tool_then_answers():
    """Primera respuesta pide una tool; segunda responde con texto final."""
    scripted = [
        SimpleNamespace(
            stop_reason="tool_use",
            content=[_tool_use("t1", "compute_retention", {"year": 2026, "receipt_amount": 5000})],
        ),
        SimpleNamespace(
            stop_reason="end_turn",
            content=[_text("La retención es de S/ 400.00 (8% de S/ 5,000).")],
        ),
    ]
    agent = ContaAgente(client=_StubClient(scripted), model="stub-model")
    reply = agent.chat("¿Cuánto me retienen de un recibo de 5000 en 2026?")

    assert "400" in reply
    assert agent.client.messages.calls == 2
    # historial: user, assistant(tool_use), user(tool_result), assistant(text)
    assert len(agent.messages) == 4
    tool_result_msg = agent.messages[2]["content"][0]
    assert tool_result_msg["type"] == "tool_result"
    assert tool_result_msg["is_error"] is False


def test_agent_loop_stops_at_iteration_limit():
    """Si el modelo nunca deja de pedir tools, el bucle corta con mensaje."""
    forever = [
        SimpleNamespace(
            stop_reason="tool_use",
            content=[_tool_use(f"t{i}", "compute_retention", {"year": 2026, "receipt_amount": 5000})],
        )
        for i in range(50)
    ]
    agent = ContaAgente(client=_StubClient(forever), model="stub-model")
    reply = agent.chat("bucle")
    assert "límite de pasos" in reply
