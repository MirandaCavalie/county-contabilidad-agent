"""Capa de agente: única parte del sistema que usa el LLM.

El LLM JAMÁS calcula impuestos. Solo conversa y orquesta llamadas a las
herramientas (tools), que internamente invocan el motor determinístico.
"""

from src.agent.agent import ContaAgente
from src.agent.tools import TOOLS, execute_tool

__all__ = ["ContaAgente", "TOOLS", "execute_tool"]
