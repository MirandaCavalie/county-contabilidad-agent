# MVP_PLAN.md — ContaAgente

> Plan de ejecución de la Etapa 2. **Requiere aprobación del usuario antes de
> construir.** Construye sobre el motor verificado; cada cálculo nuevo entra al
> motor con casos en `ground_truth/casos.yaml` y tests en verde antes de la UI.

## 1. Objetivo del MVP

Entregar una web donde un freelancer, **sin cuenta y sin tocar SUNAT**, en una
sola sesión:
1. Ingresa sus ingresos del año (manual o CSV).
2. Ve su **impuesto anual** con desglose transparente y citas.
3. Ve sus **obligaciones del mes** (retención/pago a cuenta/umbral).
4. Descubre si **califica para suspender retenciones** y **cuánto ahorraría/recuperaría**.
5. Ve una **proyección "sin sorpresas"** del impuesto anual.
6. Sabe **qué fechas** le tocan (calendario por dígito de RUC).

Diferenciador: el **wedge de "no pierdas plata"** (asesor de suspensión + saldo a
favor) sobre una calculadora radicalmente transparente.

## 2. Alcance (5 features) y criterios de aceptación

### F1 — Calculadora anual transparente
- **Entrada**: ingresos brutos de 4ta (33a/33b), 5ta opcional, retenciones, pagos
  a cuenta, gastos 3 UIT opcionales, donaciones/ITF opcionales, año fiscal.
  Ingesta **manual** y **CSV** (mes, monto, tipo, retención).
- **Salida**: impuesto anual, saldo a favor del fisco/contribuyente, **desglose
  paso a paso** (los `steps` y `brackets` que el motor ya devuelve) y **cita legal**
  por paso.
- **Aceptación**:
  - Reproduce exactamente los casos del ground truth (mismos números que el motor).
  - Cada monto del desglose es trazable y muestra su artículo (Art. 45/46/53...).
  - CSV mal formado → error claro y humano, sin romper la página.
  - Disclaimer "referencial, no reemplaza a SUNAT/contador" visible.

### F2 — Obligaciones del mes
- **Entrada**: ingreso del mes, retenciones del mes, perfil, año.
- **Salida**: ¿debe pago a cuenta?, ¿le corresponde retención?, comparación contra
  el **umbral mensual** del año, monto a pagar (FV 616).
- **Aceptación**: coincide con `compute_monthly_payment` y `is_obligated_monthly`;
  muestra el umbral citado (RS del año); explica el "por qué" en lenguaje simple.

### F3 — Asesor de suspensión de retenciones (wedge)
- **Entrada**: proyección de ingreso anual (o derivada de lo ya ingresado), perfil,
  retenciones acumuladas a la fecha.
- **Salida**:
  - ¿Califica para suspender? (proyección ≤ umbral del perfil/año).
  - **Ahorro estimado**: cuánto dejaría de que le retengan de aquí a fin de año.
  - **Saldo a favor estimado**: si su impuesto anual proyectado < retenciones ya
    sufridas, cuánto podría recuperar.
  - **Qué hacer**: pasos para solicitar el FV 1609 en SOL y desde cuándo rige.
- **Aceptación**:
  - La evaluación de calificación coincide con `can_request_suspension`.
  - El "ahorro" y el "saldo a favor" salen de **una función nueva del motor**
    (`suspension_advice`) con **casos nuevos en el ground truth** y tests en verde.
  - Nunca promete devolución automática; explica que la solicita el usuario en SOL.

### F4 — Proyección "sin sorpresas"
- **Entrada**: ingresos del año hasta el mes actual + estimación de los meses
  restantes (constante o promedio).
- **Salida**: impuesto anual proyectado, saldo estimado en la regularización, y
  "cuánto conviene reservar por mes" para no descapitalizarse.
- **Aceptación**:
  - Cálculo nuevo en el motor (`project_annual`) con casos en el ground truth.
  - La proyección con 12/12 meses reales == calculadora anual (consistencia).

### F5 — Calendario y recordatorios
- **Entrada**: último dígito de RUC, perfil.
- **Salida**: fecha de vencimiento de la **DJ anual** (cronograma por dígito) y
  recordatorio de la **obligación mensual**; estado "vigente/vencido" según la fecha.
- **Aceptación**:
  - Las fechas provienen de una tabla citada (cronograma SUNAT del ejercicio).
  - Es honesto con el calendario real (p. ej., si el plazo del ejercicio ya venció,
    lo indica y apunta al siguiente).
  - "Recordatorios" en el MVP = visualización + export .ics (sin servidor de envíos).

## 3. Trabajo en el motor (antes de la UI que lo use)

| Cálculo nuevo | Función | Casos ground truth | Notas |
|---|---|---|---|
| Consejo de suspensión (ahorro + saldo a favor) | `suspension_advice()` | sí (varios) | Combina umbral + retenciones acumuladas + impuesto proyectado |
| Proyección anual | `project_annual()` | sí (varios) | 12 meses reales debe igualar la calculadora |
| (Calendario es data, no motor) | tabla `cronograma` citada | n/a | Datos públicos, no cálculo |

Regla: ninguna de estas funciones se usa en la UI hasta tener sus casos en
`ground_truth/casos.yaml` y `python -m pytest` en verde.

## 4. Orden de construcción (incremental, commits atómicos)

1. **Andamiaje frontend** (React+Vite+TS) + conexión al `/health` y a `/annual-tax`.
2. **F1 Calculadora anual** (manual) → desglose + citas → CSV.
3. **F2 Obligaciones del mes** (usa endpoints existentes).
4. **Motor: `suspension_advice` + casos + tests** → **F3 Asesor de suspensión**.
5. **Motor: `project_annual` + casos + tests** → **F4 Proyección**.
6. **F5 Calendario** (tabla citada + export .ics).
7. Pulido UX, disclaimers, manejo de errores, estados vacíos, accesibilidad básica.

Cada paso: API → UI que solo presenta → tests; suite completa en verde por commit.

## 5. Qué se valida con el usuario (post-MVP inmediato)

- ¿El asesor de suspensión los movería a solicitar el FV 1609? (validación del wedge)
- ¿El desglose transparente genera confianza o abruma? (ajustar densidad).
- ¿La proyección "sin sorpresas" es el segundo gancho? (priorizar F2 vs F3).

## 6. Definición de "Hecho" del MVP

- Las 5 features funcionando end-to-end sobre el motor verificado.
- 0 lógica de cálculo duplicada fuera de `src/engine`.
- Todos los tests verdes (115 actuales + los nuevos del motor).
- Disclaimers y manejo de errores humano en toda la UI.
- Sin cuentas, sin DB, sin PII en servidor (stateless).
- `STRATEGY.md`, `MVP_PLAN.md`, `OPEN_QUESTIONS.md` y un registro de decisiones de
  producto al día.

## 7. Checkpoints que requieren aprobación explícita (recordatorio)

- Desplegar/expone públicamente la app.
- Recolectar o almacenar PII/ingresos en servidor.
- Pagos/monetización.
- Cualquier cosa con credenciales SUNAT o la extensión de navegador.

Todo lo demás dentro de este MVP aprobado avanza sin bloquear.
