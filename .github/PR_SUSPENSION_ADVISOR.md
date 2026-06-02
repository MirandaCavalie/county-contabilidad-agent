# feat: asesor de suspensión de retenciones (wedge)

## Resumen

Agrega el **asesor de suspensión de retenciones de cuarta categoría** (FV 1609),
el dolor #1 priorizado en `STRATEGY.md`: muchos freelancers califican para
suspender la retención del 8% y no lo hacen, prestándole plata a SUNAT todo el
año y dejando saldo a favor sin reclamar.

El asesor (función pura del motor verificado, **el LLM no calcula**):
- evalúa si **califica** para suspender (proyección anual ≤ umbral del perfil/año),
- estima su **impuesto anual** con el motor verificado,
- proyecta la **retención futura** (8% de lo que falta percibir),
- cuantifica el **saldo a favor** que se le forma y la **caja que dejaría de
  inmovilizar** si suspende ahora,
- recomienda: `suspender` / `evaluar` / `no_califica`.

**Insight que valida el wedge**: en el caso puro, el umbral de suspensión está
fijado para que quien califica tenga impuesto anual ≈ 0 → toda retención es saldo
a favor.

> ⚠️ Cálculo de **mayor riesgo del producto**: le dice a alguien que puede dejar
> de que le retengan. Por eso pasa por revisión humana antes de mergear. **No
> mergear sin verificar el checklist.** Contexto temporal: estamos en junio 2026,
> la DJ 2025 ya venció; el valor vivo es **2026 en adelante**.

## Archivos que toca

- `src/engine/suspension.py` — **nuevo**: `suspension_advice()` (función pura).
- `src/models/tax_result.py` — `SuspensionAdvice` + `SuspensionRecommendation`.
- `src/engine/__init__.py` — exporta `suspension_advice`.
- `src/api/routes.py` — `POST /api/v1/suspension-advice` (+ CORS para el front dev).
- `ground_truth/casos.yaml` — 9 casos nuevos (`tipo: suspension`).
- `tests/test_ground_truth.py` — dispatch del tipo `suspension`.
- `tests/test_properties.py` — invariantes del asesor (Hypothesis).
- `tests/test_api.py` — test del endpoint.
- `frontend/**` — UI "¿Me retienen de más?" + calculadora (solo presentación).
- `OPEN_QUESTIONS.md` — Q9, Q10 (limitaciones documentadas).

## Cómo probar

```bash
python -m pytest                # 126 en verde
uvicorn src.api.routes:app --reload
cd frontend && npm install && npm run build   # typecheck + bundle
```

---

## Checklist de revisión (verificar antes de aprobar)

Estado declarado por el autor — **el revisor debe confirmarlo**. `[x]` cumplido,
`[~]` cumplido con limitación documentada, `[ ]` pendiente.

### Corrección del cálculo
- [x] Umbral de suspensión anclado a RS oficial: **2026 S/ 48,125** (RS
  000390-2025/SUNAT) y **2025 S/ 46,813** (RS 000297-2024/SUNAT), ambos leídos del
  PDF oficial y citados en `tax_params.py` / skill. Director: 38,500 / 37,450.
- [~] La proyección de retención futura modela el 8% sobre el ingreso restante,
  **pero NO distingue quién retiene** (agente de retención vs. persona natural sin
  negocio) ni aplica la regla de S/ 1,500 por recibo. Es una **cota superior**
  documentada en `OPEN_QUESTIONS.md` **Q10**. Es conservador para el wedge
  (sobreestimar retención inclina a "suspende", favorece la caja del usuario) y
  **no** afecta el impuesto anual ni expone a sub-pagar. → Revisar si la cota es
  aceptable para el MVP o si se requiere `share_retained` antes de mergear.
- [x] Umbral mensual y de obligación se leen de los parámetros verificados
  (`can_request_suspension`), no se recalculan aparte.
- [x] Montos en `Decimal`; redondeo HALF_UP a céntimos vía `money()`, consistente
  con el motor (la discrepancia céntimos vs. soles enteros está en
  `reconciliacion.md` §D-2 / `OPEN_QUESTIONS.md` Q1).
- [x] `POST /api/v1/suspension-advice` solo invoca a `suspension_advice`; cero
  lógica de cálculo fuera de `engine/`.

### Cobertura de ground truth (9 casos)
- [x] **Borde de calificación**: 48,125 (justo en el umbral → `suspender`) y
  48,126 (un sol arriba → `no_califica`); también 46,813 (borde 2025) y 38,500
  (borde director).
- [x] **Los tres estados** con su `verificacion_manual`: `suspender` (S1, S3, S4,
  S6, S8), `evaluar` (S5, S7), `no_califica` (S2, S9).
- [x] **Saldo a favor / sobre-retención** (S1, S5, S7: `already_overpaid` > 0).
- [~] **Caso sin retención (cliente persona natural)**: no se modela el tipo de
  pagador (Q10). Lo más cercano es "sin retención futura por ya haber percibido
  todo" (S7). → Pendiente real hasta parametrizar `share_retained`.
- [~] **Multi-año**: hay casos 2025 (S5) y 2026, pero no el *mismo input* en ambos
  años (el umbral difiere por año; el efecto multi-año ya está cubierto en los
  casos `anual_*`). Aceptable, anotado.
- [x] **Motor = calculadora independiente** en los 9 casos (construido con un
  reimplementación separada; ambos coinciden).

### Confianza y matiz
- [~] **Banda "evaluar"**: existe el estado `evaluar`, pero hoy se activa cuando
  no hay ahorro futuro (ingreso ya percibido), **no** como banda de tolerancia
  alrededor del umbral. → Decisión de revisión: ¿agregar una banda blanda (p. ej.
  "estás muy cerca del umbral, un proyecto grande te haría no calificar")? Anotado
  como mejora.
- [x] La UI enmarca la recomendación como **estimación dependiente del ingreso
  proyectado** (texto en la pantalla y en `notes`), no como garantía.
- [x] Disclaimer visible "herramienta referencial, no reemplaza a SUNAT ni a un
  contador" (footer del frontend).
- [x] `notes` incluye el mensaje de qué pasa si durante el año cruzan el umbral
  estando suspendidos ("si superas la proyección, debes reanudar pagos/declarar").

### Sanidad general
- [x] **126 tests en verde** (backend).
- [x] Tests de propiedad: ningún monto negativo; si no califica → `no_califica`;
  el ahorro nunca supera la retención futura evitable; `total = sufrida + futura`.
  - [ ] *Sugerencia de revisión*: agregar explícitamente la propiedad "más ingreso
    proyectado nunca aumenta el `cash_savings_by_suspending` una vez que se supera
    el umbral" (hoy se cubre indirectamente). 
- [x] Build del frontend (`tsc --noEmit && vite build`) en verde.

---

## Limitaciones conocidas (no bloqueantes, documentadas)
- **Q10**: retención futura = cota superior (no distingue pagador ni S/ 1,500/recibo).
- **Q1**: redondeo céntimos vs. soles enteros de SUNAT.
- **Q9**: el modelo de "ahorro" asume proyección de ingresos restantes simple.

## Qué NO incluye (no-goals respetados)
Sin credenciales SUNAT, sin emisión/declaración, sin cuentas ni DB, sin pagos.
