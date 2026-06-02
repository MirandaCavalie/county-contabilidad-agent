---
name: contabilidad-peru-4ta
description: >-
  Fuente de verdad congelada para el Impuesto a la Renta de Cuarta Categoría del
  Perú (recibos por honorarios de freelancers). Usar al calcular o revisar el
  impuesto anual, pagos a cuenta mensuales, retenciones del 8%, suspensión de
  retenciones (FV 1609) u obligación de declarar (mensual/anual), y al validar
  cualquier cambio del motor de cálculo. Contiene la tabla de parámetros por año
  (UIT, umbrales SUNAT), el procedimiento canónico de 7 pasos (Art. 53 LIR) y los
  punteros al ground truth y a las fuentes oficiales.
---

# Contabilidad Perú — Renta de Cuarta Categoría (referencia congelada)

> **Regla de oro**: el motor de cálculo es determinístico y puro. El LLM **nunca**
> calcula impuestos: solo conversa y orquesta llamadas a las herramientas. El
> **ground truth** (`ground_truth/casos.yaml`) y los tests son la fuente de verdad.
>
> **Aviso**: estimaciones referenciales. No reemplazan asesoría profesional ni la
> declaración oficial ante SUNAT.

## Cuándo aplica este skill

- Cálculo del **IR anual** de 4ta categoría (liquidación con desglose).
- **Pagos a cuenta** mensuales (Art. 86) y **retenciones** del 8% (Art. 74).
- **Suspensión de retenciones** (FV 1609) y **obligación de declarar**.
- Cualquier **modificación al motor** (`src/engine`, `src/config/tax_params.py`):
  debe re-validarse contra `ground_truth/casos.yaml` **antes de hacer merge**.

## Procedimiento canónico de cálculo anual (7 pasos)

Confirmado contra la cartilla oficial SUNAT y el caso práctico Renta 2024.

```
PASO 1  Renta bruta de 4ta (33a + 33b) [+ renta bruta de 5ta]
PASO 2  (−) Deducción 20% sobre 33a, tope 24 UIT  → Renta Neta de 4ta
        (+) Renta neta de 5ta                       → Renta Neta de Trabajo (RNT)
PASO 3  (−) Deducción fija 7 UIT
PASO 4  (−) Deducción adicional hasta 3 UIT (gastos sustentados y bancarizados)
PASO 5  (−) ITF  (−) Donaciones (tope 10% RNT)      → Renta Neta Imponible
PASO 6  Escala progresiva ACUMULATIVA (8/14/17/20/30%) → Impuesto Calculado
PASO 7  (−) Créditos (pagos a cuenta + retenciones) → Saldo a favor del fisco
        (a pagar, +) o del contribuyente (devolución/compensación, −)
```

Reglas clave:
- La **deducción del 20%** (Art. 45) aplica **solo al inciso a)** del Art. 33
  (profesión/oficio). Los **directores y dietas (inciso b)** NO la tienen.
- La escala (Art. 53) es **acumulativa por tramos**, no una tasa plana.
- La **retención** del 8% no aplica si el recibo es **≤ S/ 1,500** o hay
  suspensión vigente.
- El **pago a cuenta** = 8% del mes − retenciones del mes; nunca negativo.

## Escala progresiva (Art. 53 LIR) — tramos en UIT (estables todos los años)

| Tramo | Renta Neta Imponible | Tasa |
|---|---|---|
| 1° | Hasta 5 UIT | 8% |
| 2° | > 5 hasta 20 UIT | 14% |
| 3° | > 20 hasta 35 UIT | 17% |
| 4° | > 35 hasta 45 UIT | 20% |
| 5° | > 45 UIT | 30% |

## Tabla de parámetros por año fiscal (con fuente oficial)

| Parámetro | 2025 | 2026 | Fuente |
|---|---|---|---|
| **UIT** | **5,350** | **5,500** | DS 260-2024-EF / DS 301-2025-EF (MEF) |
| 7 UIT (deducción fija) | 37,450 | 38,500 | Art. 46 LIR |
| 3 UIT (tope adicional) | 16,050 | 16,500 | Art. 46 LIR |
| 24 UIT (tope 20%) | 128,400 | 132,000 | Art. 45 LIR |
| 5 UIT (tramo 1) | 26,750 | 27,500 | Art. 53 LIR |
| 20 UIT (tramo 2) | 107,000 | 110,000 | Art. 53 LIR |
| 35 UIT (tramo 3) | 187,250 | 192,500 | Art. 53 LIR |
| 45 UIT (tramo 4) | 240,750 | 247,500 | Art. 53 LIR |
| Umbral mensual — supuesto a) | **3,901** | **4,010** | RS 000297-2024 / RS 000390-2025 SUNAT |
| Umbral mensual — supuesto b) | **3,121** | **3,208** | RS 000297-2024 / RS 000390-2025 SUNAT |
| Suspensión anual — supuesto a) | **46,813** | **48,125** | RS 000297-2024 / RS 000390-2025 SUNAT |
| Suspensión anual — supuesto b) | **37,450** | **38,500** | RS 000297-2024 / RS 000390-2025 SUNAT |
| No retención si recibo ≤ | 1,500 | 1,500 | Art. 74 LIR |
| Tasa retención / pago a cuenta | 8% | 8% | Art. 74 / 86 LIR |

- **Supuesto a)**: solo 4ta (o 4ta+5ta general). **Supuesto b)**: director (33b) o
  4ta+5ta especial (umbral menor).
- Coherencia: suspensión anual a) = 8.75 UIT; b) = 7 UIT; mensual ≈ anual/12.

## Tasas de la deducción adicional de 3 UIT (Art. 46)

| Gasto | % deducible |
|---|---|
| Arrendamiento/subarrendamiento de inmuebles | 30% |
| Honorarios médicos y odontológicos | 30% |
| Otros servicios profesionales (4ta) | 30% |
| Restaurantes, hoteles y bares | 15% |
| Aportaciones EsSalud trabajadores del hogar | 100% |

Requisito: gastos sustentados con comprobante electrónico que identifique al
usuario; **bancarización obligatoria** para pagos ≥ S/ 2,000. Tope global 3 UIT.

## Redondeo

- **SUNAT** (RS 025-2000/SUNAT, Art. 2): la deuda tributaria se expresa en
  **soles enteros** (redondeo HALF_UP del primer decimal).
- **Motor** (`src/money.py`): céntimos (2 decimales) HALF_UP. Coincide con SUNAT
  para inputs redondos; puede diferir ≤ S/ 1 por paso en casos con fracción. Ver
  `research/reconciliacion.md` §D-2 y `OPEN_QUESTIONS.md` Q1.

## Changelog normativo por año

- **2026** — UIT S/ 5,500 (DS 301-2025-EF, vigente 01/01/2026). Umbrales SUNAT
  RS 000390-2025/SUNAT: 4,010 / 3,208 / 48,125 / 38,500.
- **2025** — UIT S/ 5,350 (DS 260-2024-EF, vigente 01/01/2025). Umbrales SUNAT
  RS 000297-2024/SUNAT: 3,901 / 3,121 / 46,813 / 37,450.
  - *Corrección*: los umbrales 2025 que tenía el código (3,754 / 3,003 / 45,063 /
    36,050) eran erróneos; se corrigieron contra el PDF oficial de la RS.
- **2024** (referencia, no en el registro) — UIT S/ 5,150. Usado en
  `tests/test_sunat_caso_practico_2024.py` para anclar al caso oficial SUNAT.

## Proceso de actualización anual (cuando el MEF publica nueva UIT)

1. **UIT**: localizar el DS del MEF que fija la UIT del nuevo ejercicio y agregar
   una entrada en `src/config/tax_params.py` (`_REGISTRY[año]`), citando el DS.
2. **Umbrales SUNAT**: localizar la RS de Superintendencia (suele publicarse en
   diciembre) con los importes de los literales a) y b) del Art. 3, y poblar
   `monthly_threshold_*` y `annual_suspension_*`, citando la RS. Verificar
   coherencia: anual a) = 8.75 UIT, anual b) = 7 UIT, mensual ≈ anual/12.
3. **Ground truth**: agregar casos multi-año (mismo input, año nuevo) en
   `ground_truth/casos.yaml` con su `verificacion_manual`.
4. **Docs**: actualizar la tabla de parámetros de este skill, de
   `research/normativa_cuarta_categoria.md` y del README.
5. **Validar**: `python -m pytest` debe quedar en verde **antes del merge**.

## Punteros

- Ground truth: `ground_truth/casos.yaml` (51 casos verificados a mano).
- Investigación con fuentes: `research/normativa_cuarta_categoria.md`.
- Reconciliación código vs. normativa: `research/reconciliacion.md`.
- Preguntas abiertas: `OPEN_QUESTIONS.md`.
- Motor: `src/engine/`; parámetros: `src/config/tax_params.py`.

## Fuentes oficiales primarias

- TUO de la LIR — DS 179-2004-EF (Arts. 33, 45, 46, 49, 53, 74, 86, 87).
- UIT: DS 260-2024-EF (2025), DS 301-2025-EF (2026) — MEF.
- Umbrales/suspensión: RS 000297-2024/SUNAT (2025), RS 000390-2025/SUNAT (2026).
- Redondeo: RS 025-2000/SUNAT.
- Obligación DJ anual: RS 271-2019/SUNAT y modificatorias.
- Cartilla y casos prácticos: renta.sunat.gob.pe.

> **Invariante de mantenimiento**: cualquier cambio en el motor o en
> `tax_params.py` debe re-validarse contra `ground_truth/casos.yaml`
> (`python -m pytest tests/test_ground_truth.py`) **antes de hacer merge**. El
> ground truth solo se corrige si se demuestra, con fuente oficial, que el
> cálculo manual estaba equivocado.
