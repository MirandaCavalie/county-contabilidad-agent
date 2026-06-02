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
