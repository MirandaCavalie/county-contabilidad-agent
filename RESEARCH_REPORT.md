# RESEARCH REPORT — ContaAgente (Renta de Cuarta Categoría)

Resumen ejecutivo del trabajo de deep research, ground truth y empaquetado de
conocimiento. Fecha: 2026.

## 1. Qué se investigó

Normativa peruana del Impuesto a la Renta de Cuarta Categoría, anclada en
fuentes **oficiales primarias** (LIR, MEF, SUNAT), no en blogs ni calculadoras:

- Conceptos base (Art. 33: incisos a y b; cuarta vs. quinta; cuarta-quinta).
- Cálculo anual: deducción 20% (Art. 45, tope 24 UIT), 7 UIT y 3 UIT (Art. 46),
  escala progresiva acumulativa (Art. 53), créditos y saldo (Art. 87).
- Obligaciones mensuales: retención 8% (Art. 74), pagos a cuenta (Art. 86),
  umbrales mensuales.
- Suspensión de retenciones (FV 1609) y obligación de DJ anual (FV 709).
- Parámetros por año fiscal 2025 y 2026 (más el caso oficial 2024).
- Reglas de redondeo de SUNAT (RS 025-2000).

Detalle completo con citas en `research/normativa_cuarta_categoria.md`.

## 2. Qué se confirmó contra fuente primaria

Leídos íntegros (PDF oficial) o verificados en el portal SUNAT/MEF:

- **UIT**: 2025 = S/ 5,350 (DS 260-2024-EF); 2026 = S/ 5,500 (DS 301-2025-EF). ✅
- **Escala Art. 53**: tramos 5/20/35/45 UIT con tasas 8/14/17/20/30%,
  acumulativa — cartilla oficial SUNAT. ✅
- **Deducciones**: 20% tope 24 UIT (solo inciso a); 7 UIT; 3 UIT con tasas
  30/30/30/15/100% — caso práctico oficial SUNAT 2024 §III.2. ✅
- **Retención**: 8%, sin retención si recibo ≤ S/ 1,500 (Art. 74 / FAQ SUNAT). ✅
- **Umbrales 2026** (RS 000390-2025/SUNAT, PDF leído): 4,010 / 3,208 / 48,125 /
  38,500. ✅ (el código ya los tenía bien)
- **Umbrales 2025** (RS 000297-2024/SUNAT, PDF leído): 3,901 / 3,121 / 46,813 /
  37,450. ✅ (valor oficial)
- **Redondeo SUNAT**: soles enteros, HALF_UP del primer decimal (RS 025-2000),
  confirmado en la práctica por el caso 2024 (37,361.40 → 37,361). ✅

## 3. Discrepancias halladas y acciones

| # | Discrepancia | Severidad | Acción tomada |
|---|---|---|---|
| 1 | Umbrales 2025 del código (3,754 / 3,003 / 45,063 / 36,050) **incorrectos** | **Alta** | **Corregidos** a 3,901 / 3,121 / 46,813 / 37,450 (RS 000297-2024/SUNAT) |
| 2 | Cita de resolución 2025 errónea (000352-2024) | Alta | **Corregida** a RS 000297-2024/SUNAT |
| 3 | Redondeo céntimos (motor) vs. soles enteros (SUNAT) | Media (política) | Documentado; test del caso 2024 muestra el delta. No se alteró `money.py` sin decisión del dueño |
| 4 | Obligación DJ anual = `bruto > 7 UIT` (proxy) vs. "saldo a favor del fisco" | Media (modelado) | Documentado como pregunta abierta |

Tabla completa en `research/reconciliacion.md`. Las correcciones 1 y 2 son
hechos verificados contra el PDF oficial y **se aplicaron** a
`src/config/tax_params.py` (sin romper tests).

## 4. Qué quedó como pregunta abierta

Ver `OPEN_QUESTIONS.md`. Las principales:

- **Q1 (redondeo)**: ¿el motor debe redondear la liquidación a soles enteros
  como SUNAT? ¿Por paso o solo el saldo final? Requiere decisión de producto.
- **Q2 (DJ anual)**: ¿reemplazar el proxy de 7 UIT por la regla legal de "saldo
  a favor del fisco"?
- **Q3 (borde exacto del umbral mensual)**: confirmar con un caso oficial el
  tratamiento del valor exactamente igual al umbral.
- **Q4 (2024)**: confirmar el número de DS de la UIT 2024 y la RS de umbrales si
  se incorpora ese año al registro.

Ninguna cifra fue inventada: lo no confirmado está marcado como abierto.

## 5. Ground truth y cobertura de tests

- **`ground_truth/casos.yaml`**: 51 casos verificados a mano, cada uno con
  `verificacion_manual` y `fuente`. Construidos con una **calculadora
  independiente** del motor; ambos coinciden en los 51 casos (doble validación).
  - 31 anuales (básicos, ejemplo SUNAT, boundary de cada tramo, tope 24 UIT,
    director 33b, gastos 3 UIT con bancarización/tope, donaciones, ITF, 4ta+5ta,
    saldos a favor fisco/contribuyente, multi-año, cero, decimales/redondeo).
  - 6 de retención, 9 de pago a cuenta, 5 de obligaciones.
  - Incluye los **8 casos obligatorios del spec**.
- **Tests**:
  - `tests/test_ground_truth.py`: parametrizado sobre el YAML, comparación
    `Decimal` exacta, despacho por tipo.
  - `tests/test_properties.py`: 8 invariantes con Hypothesis (impuesto ≥ 0,
    0 si base ≤ 0, monotonicidad, tope 24 UIT, saldo = impuesto − créditos).
  - `tests/test_sunat_caso_practico_2024.py`: ancla al caso oficial SUNAT 2024 y
    documenta el delta de redondeo.
- **Estado**: `python -m pytest` → **115 tests en verde** (estable en 3 corridas).

## 6. Empaquetado del conocimiento

- **`skills/contabilidad-peru-4ta/SKILL.md`**: referencia congelada — procedimiento
  canónico, tabla de parámetros con fuentes, changelog por año, proceso de
  actualización anual, y el invariante: *todo cambio del motor se re-valida contra
  `ground_truth/casos.yaml` antes de merge*.

## 7. Cómo reproducir / mantener

```bash
pip install -e ".[dev]"     # incluye pyyaml, hypothesis
python -m pytest            # toda la batería
python -m pytest tests/test_ground_truth.py   # solo el ground truth
```

Para agregar un año fiscal: seguir el "Proceso de actualización anual" del
SKILL.md (UIT del DS del MEF + umbrales de la RS de SUNAT + casos multi-año +
re-validar).
