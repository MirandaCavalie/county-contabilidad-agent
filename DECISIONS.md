# Registro de decisiones de producto

> Bitácora de decisiones de producto/arquitectura, con su razón. Append-only.

## 2026-06 — Etapa 1: estrategia y MVP (pendiente de aprobación)

- **D1. Wedge = "no pierdas plata con SUNAT".** Priorizar el dolor de sobre-pago
  por retención del 8% + suspensión no solicitada + saldo a favor no reclamado,
  por ser cuantificable en soles y desatendido. *Alternativa descartada*: liderar
  con "cumplimiento/calendario" (menos motivador para el usuario).
- **D2. El LLM nunca calcula.** Toda la matemática vive en `src/engine`, validada
  contra `ground_truth/casos.yaml`. La plataforma consume; no duplica lógica.
- **D3. Stateless, sin cuentas ni DB en el MVP.** Privacidad por diseño (Ley
  29733): el backend calcula y no guarda PII; persistencia opcional en el
  navegador. *Alternativa descartada*: cuentas + DB desde el inicio (riesgo legal
  y de privacidad sin valor proporcional en el MVP).
- **D4. Integración SUNAT = copiloto, no agente.** Nunca credenciales ni envío
  automático. Ingesta por XML/PDF que el usuario exporta; reconciliación contra la
  propuesta del 709; extensión solo-lectura como fase tardía. *Razón*: no hay API
  pública para terceros y usar la Clave SOL es un campo minado de seguridad/ToS.
- **D5. Stack**: mantener FastAPI; agregar React+Vite+TS solo de presentación.
  *Razón*: reutiliza el backend y el motor ya existentes.
- **D6. Orden del MVP**: calculadora → obligaciones → asesor de suspensión →
  proyección → calendario. *Razón*: entregar el wedge pronto sobre una base de
  transparencia, dejando #9 (declaración guiada) y #11 (extensión) para después.
- **D7. No-goals del MVP** explícitos (emitir/declarar, credenciales, cuentas/DB,
  extensión, pagos, renta de fuente extranjera, otras categorías). *Razón*:
  realismo de alcance para un proyecto de una persona.

## 2026-06 — Etapa 2: ejecución del MVP (aprobada)

- **D8. Empezar por el motor del asesor de suspensión** (el wedge), por decisión
  del usuario. Entregado: `suspension_advice()` en `src/engine/suspension.py` con
  7 casos en el ground truth, tests de propiedad, y endpoint
  `POST /api/v1/suspension-advice`. Construido con calculadora independiente; motor
  y ground truth coinciden.
- **D9. Frontend Vite+React+TS de solo presentación**, con proxy `/api` al backend
  en desarrollo (evita CORS en dev; CORS restringido para servir por separado).
  Entregadas las 2 pantallas de mayor valor: asesor de suspensión y calculadora
  anual transparente. *Razón*: mostrar el wedge end-to-end sobre la transparencia.
- **Pendiente del MVP**: F2 obligaciones del mes (UI), F4 proyección
  (`project_annual` en el motor + UI), F5 calendario, e ingesta CSV/XML.

- **D10. PR del wedge sin merge automático.** `feat/suspension-advisor` se subió y
  se documentó el cuerpo del PR (`.github/PR_SUSPENSION_ADVISOR.md`) con checklist
  de revisión honesto (ítems `[~]` para limitaciones). Queda abierto para revisión
  humana (es el cálculo de mayor riesgo). No se mergea por cuenta propia.
- **D11. F4 sobre rama apilada** (`feat/projection` sobre `feat/suspension-advisor`).
  Se extrajo la primitiva de proyección a `engine/projection.py`, consumida por el
  asesor (sin duplicar) y por F4. `compute_projection` reutiliza el motor anual →
  invariante de consistencia (año completo == calculadora anual) blindado con test.
  Pendiente: al mergear el wedge a `main`, rebasar `feat/projection` sobre `main`.
- **D12. Limitación Q10 documentada**: la retención futura proyectada es una cota
  superior (no distingue tipo de pagador ni S/1,500/recibo). Conservador para el
  wedge; se comunica como estimado. Mejora futura: parámetro `share_retained`.
