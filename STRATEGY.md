# STRATEGY.md — ContaAgente para freelancers peruanos

> Documento de estrategia (Etapa 1). No se construye la plataforma hasta que el
> usuario apruebe esto y `MVP_PLAN.md`. Construido sobre el núcleo ya verificado:
> motor determinístico (`src/engine`), `ground_truth/casos.yaml` (51 casos) y el
> skill `contabilidad-peru-4ta`. **El LLM nunca calcula impuestos.**

## 0. Tesis del producto (en una frase)

> **"No pierdas plata ni tiempo con SUNAT."** Para el freelancer peruano de 4ta
> categoría: calcula su impuesto con total transparencia, le avisa si está
> sobre-pagando (retención del 8% sin pedir suspensión), proyecta su impuesto
> anual sin sorpresas, y le dice **qué hacer y para cuándo** — en su idioma, no
> en el del contador.

La confianza es el producto. Cada número viene con su desglose y su cita legal,
y todo sale del motor verificado.

---

## 1. Usuarios y dolores

### Perfil A — "Recién independiente" (el que no entiende nada)
Diseñador/dev/community manager joven, 1er–2do año facturando. Ingresos
S/ 1,500–4,000/mes, irregulares. Emite RHE porque un cliente se lo pidió.
- **JTBD**: "Que alguien me diga en simple si tengo que pagar algo, cuándo, y
  cuánto, sin tener que aprender tributación."
- **Dolores**: no sabe si debe declarar (mensual/anual); le retienen 8% y no sabe
  por qué ni si lo recupera; miedo difuso a "una multa"; no entiende los términos.
- **Mayor riesgo para él**: pagar de más y no reclamarlo; o un susto innecesario.

### Perfil B — "Consultor establecido" (el que cruza tramos)
Consultor/profesional senior, ingresos S/ 8,000–25,000/mes, mezcla de
clientes-empresa (le retienen) y personas/extranjero (no le retienen).
- **JTBD**: "Saber con anticipación cuánto voy a deber en marzo y no descapitalizarme;
  optimizar legalmente lo que pago."
- **Dolores**: sorpresa del monto anual; no proyecta; no sabe cuánto le conviene
  juntar para la regularización; gestiona deducciones de 3 UIT a ciegas.
- **Mayor riesgo**: flujo de caja — un impuesto anual grande no previsto.

### Perfil C — "El de cliente-empresa con saldo a favor"
Freelancer con 1–2 clientes-empresa que le retienen 8% todo el año, ingreso
anual proyectado **bajo el umbral de suspensión** (≈ S/ 48,125 en 2026).
- **JTBD**: "Dejar de que me retengan de más y recuperar lo que ya me retuvieron."
- **Dolores**: le retienen 8% aunque su impuesto real sea menor o cero → presta
  plata a SUNAT sin interés; no pidió la **suspensión de retenciones** (FV 1609);
  al final tiene **saldo a favor** que muchas veces ni reclama.
- **Mayor riesgo**: dinero inmovilizado todo el año y devolución no solicitada.

### Dolor #1 priorizado (el wedge)
**Sobre-pago por retención + suspensión no solicitada + saldo a favor no reclamado.**
Es concreto, cuantificable en soles, le pasa a A y C (la mayoría del mercado), y
ningún competidor "amable" lo resuelve bien. Si la plataforma le dice *"calificas
para suspender, dejarías de que te retengan S/ X/mes, y tienes S/ Y a favor que
puedes pedir"*, ya justifica el uso. Alrededor de ese wedge se ordena todo lo demás
(calculadora transparente, proyección sin sorpresas, calendario).

**Hipótesis a validar con usuarios**: "ahorrar/recuperar plata real" mueve a usar
la herramienta más que "cumplir". Métrica de validación: % de usuarios que, tras
ver el asesor de suspensión, dicen que solicitarían la suspensión.

---

## 2. Mapa de funcionalidades (valor × factibilidad × esfuerzo)

Escala: Alta / Media / Baja. "Fase": MVP, F2 (siguiente), F3 (tardía).

| # | Feature | Valor | Factibilidad | Esfuerzo | Fase |
|---|---|---|---|---|---|
| 1 | **Calculadora anual transparente** (manual/CSV) con desglose por tramo + citas | Alta | Alta (motor ya existe) | Bajo | **MVP** |
| 2 | **Obligaciones del mes** (¿retención o pago a cuenta?, ¿crucé umbral?) | Alta | Alta (motor existe) | Bajo | **MVP** |
| 3 | **Asesor de suspensión de retenciones** (¿califico?, ahorro/mes, cuándo pedirla) | **Alta** | Alta (motor existe) | Bajo-Medio | **MVP** |
| 4 | **Proyección "sin sorpresas"** (estima impuesto anual con lo que va del año) | Alta | Media (lógica nueva en motor) | Medio | **MVP** |
| 5 | **Calendario y recordatorios** (DJ anual por dígito RUC; obligación mensual) | Media-Alta | Alta (datos públicos) | Bajo-Medio | **MVP** |
| 6 | **Ingesta de RHE por XML** (auto-poblar ingresos desde el XML que descarga el usuario) | Alta | Media (formato UBL; confirmar esquema) | Medio | **F2** |
| 7 | **Ingesta de RHE por PDF** (fallback si el XML no está) | Media | Media-Baja (parseo frágil) | Medio | F2/F3 |
| 8 | **Gestor de deducciones 3 UIT** (registra gastos, valida bancarización/tope) | Media | Alta (motor existe) | Medio | F2 |
| 9 | **Asistente de declaración guiada** (qué número va en cada casilla del 709 + reconciliación contra la propuesta de SUNAT) | **Alta** | Media (mapear casillas; sin API) | Alto | F2/F3 |
| 10 | **Asistente conversacional** (explica resultados; orquesta el motor, no calcula) | Media | Alta (ya existe `agent/`) | Bajo | F2 |
| 11 | **Extensión de navegador** (lee la página de SUNAT y orienta el llenado; solo-lectura) | Alta | Baja-Media (frágil, ToS, mantenimiento) | Alto | **F3** |
| 12 | Cuentas de usuario + persistencia server-side | Media | Alta técnica / Alto riesgo legal | Medio | **No-goal MVP** |

Notas de criterio de realidad:
- **#9 y #11** son el mayor valor percibido pero el mayor riesgo/fragilidad. Van
  tarde, sobre una base de confianza ya ganada con #1–#5. La extensión **jamás**
  usa credenciales ni actúa por el usuario: lee + orienta + reconcilia.
- **#6** depende de confirmar el esquema XML del RHE → ver §3 y `OPEN_QUESTIONS.md`.

---

## 3. Análisis de integración con SUNAT (lo realista)

Verificado contra fuentes oficiales (SUNAT, gob.pe):

1. **Emisión de RHE**: solo desde SOL (web) o la APP Personas, con RUC + Clave SOL.
   **No existe API pública** para que un tercero emita RHE por el usuario. Los
   "servicios de descarga masiva por API" de terceros operan con las credenciales
   del usuario (scraping/no oficial) → **descartados** por seguridad y ToS.
2. **El RHE generado es descargable en XML (firmado) y PDF**, y queda en
   "Mis Consultas". → **Vía de ingesta realista**: el usuario exporta su XML/PDF y
   la plataforma lo **parsea localmente**. Nunca tocamos SUNAT con sus credenciales.
3. **DJ Anual (FV 709)**: SUNAT entrega **"información personalizada" pre-llenada**
   (rentas, retenciones, pagos, ITF) que el usuario debe **verificar y completar**.
   No hay API de terceros para presentarla. → El valor está en **reconciliar**
   nuestro cálculo contra esa propuesta para que el usuario detecte errores antes
   de dar clic en SUNAT.
4. **Suspensión de retenciones**: se solicita en SOL (FV 1609) si la proyección
   anual no supera el umbral. Es un dolor real y desatendido → **wedge del MVP**.

**Enfoque recomendado** (en orden de fases):
- **MVP**: ingesta **manual/CSV**; cero contacto con SUNAT; todo el valor de cálculo.
- **F2**: **ingesta por XML** del RHE (parseo local) + **llenado guiado/reconciliación**
  del 709 (mostrar qué va en cada casilla y comparar con la propuesta de SUNAT).
- **F3**: **extensión de navegador de solo-lectura** que resalta campos en la página
  de SUNAT. Nunca credenciales, nunca envío automático.

**Implicancia clave**: la plataforma es un **copiloto de cálculo y orientación**,
no un emisor ni un declarante. Eso es lo factible, lo legal y lo que da confianza.

---

## 4. Arquitectura

Reutiliza lo existente; no duplica lógica de cálculo.

```
┌────────────────────────────────────────────────────────────────┐
│ Frontend (React + Vite + TypeScript)                            │
│  - Solo PRESENTA. No calcula impuestos.                         │
│  - Parseo de XML/CSV del RHE en el navegador (F2).              │
│  - Persistencia opcional en localStorage (sin servidor).        │
└───────────────▲────────────────────────────────────────────────┘
                │ HTTPS, JSON, sin PII persistida
┌───────────────┴────────────────────────────────────────────────┐
│ Backend (FastAPI) — STATELESS, sin base de datos en el MVP      │
│  - Endpoints de cálculo existentes (annual, monthly, retention, │
│    obligations) + nuevos (suspension-advisor, projection).      │
│  - No almacena, no loguea PII. Calcula y responde.              │
└───────────────▲────────────────────────────────────────────────┘
                │
┌───────────────┴────────────────────────────────────────────────┐
│ Motor verificado (src/engine) + tax_params + ground_truth       │
│  - ÚNICA fuente de la matemática. Cambios → re-validar tests.   │
└────────────────────────────────────────────────────────────────┘
```

Decisiones:
- **Stack**: se mantiene **FastAPI** (ya está, los endpoints existen) y se agrega
  **React + Vite + TypeScript** como frontend. No se justifica cambiar de backend.
- **La lógica vive siempre en el motor** (`src/engine`). El frontend solo arma
  requests y pinta el desglose que el motor ya devuelve (`steps`, `brackets`).
- **Privacidad por diseño** (Ley 29733):
  - **Sin cuentas ni base de datos en el MVP.** El backend es **stateless**: recibe
    los números, calcula, responde, **no guarda nada**.
  - El parseo de XML/PDF del RHE ocurre **en el cliente** (F2); al servidor solo
    viajan importes para calcular, de forma transitoria.
  - Persistencia opcional **en el navegador del usuario** (localStorage), bajo su
    control, con opción de borrar.
  - Disclaimers de "herramienta referencial" visibles; consentimiento claro antes
    de cualquier guardado.
- **Nuevos cálculos en el motor** (proyección, evaluación de suspensión con ahorro
  estimado) se agregan en `src/engine` **con casos en el ground truth y tests en
  verde antes de exponerlos** en la API/UI.

Modelo de datos (MVP, todo efímero/cliente):
- `IncomeEntry` (mes, monto, tipo 33a/33b, retención, cliente-tipo) — en el cliente.
- Requests de cálculo = los modelos Pydantic ya existentes (`AnnualIncome`, etc.).

---

## 5. Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| **Responsabilidad legal** (parecer asesoría/declaración) | Disclaimers visibles; lenguaje "estimación referencial"; nunca presentamos ni firmamos nada ante SUNAT |
| **Privacidad (Ley 29733)** | Sin cuentas ni DB en MVP; stateless; parseo local; minimización; consentimiento; opción de borrar |
| **Credenciales SUNAT** | **Nunca** se piden ni manejan. Extensión solo-lectura en F3 |
| **SUNAT cambia formatos** (XML RHE, casillas 709, umbrales) | Parámetros centralizados (`tax_params.py`); proceso de actualización anual del skill; parseo defensivo con validación; #6/#9 aisladas |
| **Confiabilidad de cálculos** | Invariante del skill: todo cambio re-validado contra `ground_truth/casos.yaml`; tests de propiedad |
| **Fragilidad de parseo PDF** | XML como vía primaria; PDF como fallback con aviso de "verifica los montos" |
| **Sobre-alcance de una persona** | MVP acotado; #9/#11 explícitamente tardíos |

---

## 6. No-goals del MVP (explícito)

- ❌ Emitir RHE o presentar la DJ ante SUNAT (imposible/ilegal sin ser el usuario).
- ❌ Manejar la Clave SOL o cualquier credencial de SUNAT.
- ❌ Cuentas de usuario y almacenamiento server-side de PII.
- ❌ Extensión de navegador (F3).
- ❌ Declaración guiada del 709 y reconciliación (F2/F3).
- ❌ Pagos/monetización.
- ❌ Renta de fuente extranjera / tasa media (fuera del alcance del motor).
- ❌ Otras categorías (1ra, 2da, 3ra) — solo 4ta (+5ta como insumo del cálculo).

---

## 7. Sostenibilidad (breve, sin distraer)

Freemium plausible a futuro: cálculo y asesor de suspensión **gratis** (capta y
genera confianza); de pago la **proyección continua + recordatorios + ingesta XML
+ llenado guiado**. Nada de esto se construye ni se decide en el MVP; se anota para
no diseñar contra el modelo.

---

## 8. Cómo se conecta con lo ya construido

- Calculadora (#1), obligaciones (#2), suspensión (#3) → ya hay endpoints y motor;
  el asesor de suspensión necesita una pequeña capa de "ahorro estimado" en el motor.
- Proyección (#4) → cálculo nuevo en `src/engine` + casos nuevos en el ground truth.
- Calendario (#5) → datos públicos (cronograma por dígito RUC); sin motor.
- El skill `contabilidad-peru-4ta` es la referencia de parámetros y procedimiento
  que la UI cita.

→ El detalle de alcance, criterios de aceptación y orden de construcción está en
`MVP_PLAN.md`.
