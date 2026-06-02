# Reconciliación: código vs. normativa oficial

> Verificación cifra por cifra de `src/config/tax_params.py` (y reglas del motor)
> contra la investigación de `normativa_cuarta_categoria.md`. Las fuentes
> primarias se citan en ese documento.
>
> **Regla de trabajo**: este archivo solo **lista** discrepancias y propone
> acciones. La aplicación de los cambios se documenta aparte (ver
> `RESEARCH_REPORT.md`).

## Leyenda
- ✅ Coincide con la fuente oficial.
- ❌ No coincide: error factual a corregir.
- ⚠️ Diferencia de política/modelado a revisar.

---

## A. Parámetros estables (todos los años)

| Parámetro (código) | Valor en código | Valor oficial | Fuente | ¿Coincide? | Acción |
|---|---|---|---|---|---|
| `retention_rate` | 0.08 | 8% | Art. 74 LIR | ✅ | — |
| `retention_min_amount` | 1500 | S/ 1,500 (no se retiene si ≤) | Art. 74 LIR; FAQ SUNAT | ✅ | — |
| `monthly_payment_rate` | 0.08 | 8% | Art. 86 LIR | ✅ | — |
| `deduction_20_rate` | 0.20 | 20% | Art. 45 LIR | ✅ | — |
| `deduction_20_cap_uit` | 24 | 24 UIT | Art. 45 LIR | ✅ | — |
| `deduction_7uit_units` | 7 | 7 UIT | Art. 46 LIR | ✅ | — |
| `deduction_3uit_cap_uit` | 3 | 3 UIT | Art. 46 LIR | ✅ | — |
| `bancarization_threshold` | 2000 | S/ 2,000 (bancarización) | Art. 46 LIR / Reglamento | ✅ | — |
| `annual_declaration_uit` | 7 | (proxy) | RS 271-2019/SUNAT | ⚠️ | Ver §D-1 |

### Escala progresiva (`PROGRESSIVE_SCALE`)

| Tramo | Código (lower–upper UIT, tasa) | Oficial (Art. 53) | ¿Coincide? |
|---|---|---|---|
| 1° | 0–5, 8% | Hasta 5 UIT, 8% | ✅ |
| 2° | 5–20, 14% | >5 a 20 UIT, 14% | ✅ |
| 3° | 20–35, 17% | >20 a 35 UIT, 17% | ✅ |
| 4° | 35–45, 20% | >35 a 45 UIT, 20% | ✅ |
| 5° | 45–∞, 30% | >45 UIT, 30% | ✅ |

> Confirmado contra la cartilla SUNAT (cuadro de tramos). La implementación
> `progressive_tax()` es acumulativa por tramos (correcta).

### Tasas de gasto deducible (`DEDUCTIBLE_EXPENSE_RATES`)

| Tipo | Código | Oficial | ¿Coincide? |
|---|---|---|---|
| Restaurantes/hoteles/bares | 0.15 | 15% | ✅ |
| Honorarios médicos/odontológicos | 0.30 | 30% | ✅ |
| Servicios profesionales | 0.30 | 30% | ✅ |
| Alquiler inmuebles | 0.30 | 30% | ✅ |
| EsSalud trabajadores hogar | 1.00 | 100% | ✅ |

> Confirmado contra caso práctico SUNAT 2024 §III.2 y orientacion.sunat.gob.pe.

---

## B. UIT por año

| Año | UIT en código | UIT oficial | Fuente | ¿Coincide? |
|---|---|---|---|---|
| 2025 | 5,350 | S/ 5,350 | DS 260-2024-EF (MEF) | ✅ |
| 2026 | 5,500 | S/ 5,500 | DS 301-2025-EF (MEF) | ✅ |

---

## C. Umbrales por año (mensual y suspensión) — DISCREPANCIAS

### Año 2026 — RS 000390-2025/SUNAT (✅ todo correcto)

| Parámetro | Código | Oficial | ¿Coincide? |
|---|---|---|---|
| `monthly_threshold_only_4ta` | 4,010 | S/ 4,010 (lit. a) | ✅ |
| `monthly_threshold_director_or_4ta5ta` | 3,208 | S/ 3,208 (lit. b) | ✅ |
| `annual_suspension_only_4ta` | 48,125 | S/ 48,125 (lit. c) | ✅ |
| `annual_suspension_director_or_4ta5ta` | 38,500 | S/ 38,500 (lit. d) | ✅ |

### Año 2025 — RS 000297-2024/SUNAT (❌ los cuatro valores estaban mal)

| Parámetro | Código (incorrecto) | Oficial | Fuente | ¿Coincide? | Acción |
|---|---|---|---|---|---|
| `monthly_threshold_only_4ta` | 3,754 | **S/ 3,901** | RS 000297-2024, Art. 3 a) | ❌ | Corregir a 3901 |
| `monthly_threshold_director_or_4ta5ta` | 3,003 | **S/ 3,121** | RS 000297-2024, Art. 3 b) | ❌ | Corregir a 3121 |
| `annual_suspension_only_4ta` | 45,063 | **S/ 46,813** | RS 000297-2024, Art. 3 c) | ❌ | Corregir a 46813 |
| `annual_suspension_director_or_4ta5ta` | 36,050 | **S/ 37,450** | RS 000297-2024, Art. 3 d) | ❌ | Corregir a 37450 |

**Cita de resolución 2025 incorrecta**: el comentario del código menciona
"RS 000352-2024/SUNAT" y "RS 000352-2024/SUNAT (S/ 3,003)". La resolución
correcta es **RS 000297-2024/SUNAT** (publicada el 27/12/2024). ❌ Corregir el
comentario.

**Verificación de coherencia** (los valores oficiales encajan con fórmulas
limpias respecto a la UIT, lo que confirma que los del código eran erróneos):

| Concepto | Fórmula | 2025 (UIT 5,350) | 2026 (UIT 5,500) |
|---|---|---|---|
| Suspensión anual a) | 8.75 UIT | 46,812.5 → 46,813 | 48,125.0 → 48,125 |
| Suspensión anual b) | 7 UIT | 37,450.0 → 37,450 | 38,500.0 → 38,500 |
| Mensual a) | ≈ anual a)/12 | 3,901.0 | 4,010.4 → 4,010 |
| Mensual b) | ≈ anual b)/12 | 3,120.8 → 3,121 | 3,208.3 → 3,208 |

Los valores del código (3,754 / 3,003 / 45,063 / 36,050) no corresponden a
ninguna fórmula oficial sobre la UIT 2025 y no aparecen en la RS 000297-2024.

> **Impacto**: afecta `is_obligated_monthly`, `can_request_suspension` y
> `summarize_obligations` para el año 2025. No afecta el cálculo del impuesto
> anual ni las retenciones (esos no dependen de estos umbrales).

---

## D. Diferencias de modelado / política (⚠️ a revisar, no errores factuales)

### D-1. Obligación de DJ anual modelada como `bruto > 7 UIT`

- **Código**: `is_obligated_annual(annual_gross) = annual_gross > 7 UIT`.
- **Norma (RS 271-2019/SUNAT)**: obligado quien **determine saldo a favor del
  fisco** (impuesto por pagar), entre otros supuestos.
- **Discrepancia**: el umbral de 7 UIT es una aproximación. Casos donde difiere:
  - Ingreso bruto > 7 UIT pero retenciones cubren todo el impuesto → según el
    código "obligado", según la norma podría no haber saldo a pagar.
  - Ingreso bruto ≤ 7 UIT pero con renta de quinta que genera impuesto → el
    código diría "no obligado".
- **Propuesta**: documentar la limitación y, opcionalmente, exponer también una
  obligación basada en `balance > 0` (saldo a favor del fisco) en el resultado
  anual. Decisión registrada en `OPEN_QUESTIONS.md`.

### D-2. Redondeo: céntimos (motor) vs. soles enteros (SUNAT)

- **Código**: `money()` cuantiza a 2 decimales con HALF_UP.
- **Norma (RS 025-2000/SUNAT)**: la deuda tributaria se expresa en **soles
  enteros** (redondeo HALF_UP del primer decimal). Confirmado en el caso SUNAT
  2024 (20% = 37,361.40 → 37,361).
- **Discrepancia**: para inputs redondos coinciden; con fracciones de céntimos
  el motor puede diferir de SUNAT por ≤ S/ 1 por paso.
- **Propuesta**: mantener `Decimal` y céntimos como representación interna; para
  la liquidación anual, evaluar una capa de redondeo a soles enteros que
  reproduzca exactamente los montos del Formulario 709. Registrado en
  `OPEN_QUESTIONS.md`. (No se cambia el modo de redondeo en esta fase para no
  alterar el comportamiento sin decisión explícita; el ground truth se diseña
  con inputs que evitan ambigüedad de redondeo salvo cuando se compara con el
  caso oficial SUNAT.)

### D-3. Alcance no implementado (informativo)

El motor **no** modela renta de fuente extranjera ni la "tasa media" del Art. 51
LIR (usada en el caso práctico SUNAT 2024 para el crédito por impuesto pagado en
el exterior). Esto está fuera del alcance del agente (4ta categoría doméstica).
Se documenta para que el ground truth no intente reproducir esa parte del caso
oficial.

---

## E. Plan de corrección propuesto

| # | Cambio | Archivo | Prioridad | Rompe tests existentes? |
|---|---|---|---|---|
| 1 | Corregir 4 umbrales 2025 (3901/3121/46813/37450) | `tax_params.py` | **Alta** (error factual) | No |
| 2 | Corregir cita RS 2025 → 000297-2024/SUNAT | `tax_params.py` | Alta | No |
| 3 | Documentar redondeo SUNAT; evaluar capa soles enteros | `money.py` / docs | Media (política) | Posible |
| 4 | Refinar/documentar obligación DJ anual (saldo a favor) | `obligations.py` / docs | Media (política) | No |

Los cambios 1 y 2 son correcciones de hechos verificados contra la fuente
primaria (RS 000297-2024/SUNAT) y deben aplicarse. Los cambios 3 y 4 son
decisiones de diseño que se dejan registradas como preguntas abiertas.
