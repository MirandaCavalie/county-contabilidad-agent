# Preguntas abiertas

> Todo lo que no pudo confirmarse 100% contra fuente oficial primaria, o que es
> una decisión de diseño pendiente. Es preferible una pregunta abierta honesta a
> una cifra inventada.

## Resueltas contra fuente primaria (cerradas)

- ✅ UIT 2025 = S/ 5,350 (DS 260-2024-EF) y UIT 2026 = S/ 5,500 (DS 301-2025-EF).
- ✅ Umbrales 2025 = 3,901 / 3,121 / 46,813 / 37,450 (**RS 000297-2024/SUNAT**,
  PDF oficial leído íntegro).
- ✅ Umbrales 2026 = 4,010 / 3,208 / 48,125 / 38,500 (**RS 000390-2025/SUNAT**,
  PDF oficial leído íntegro).
- ✅ Escala Art. 53 (5/20/35/45 UIT, 8/14/17/20/30%) y todo el procedimiento de
  7 pasos (cartilla SUNAT).
- ✅ Tasas del 3 UIT (30/30/30/15/100%) — caso práctico SUNAT 2024 §III.2.
- ✅ Redondeo SUNAT a soles enteros (RS 025-2000/SUNAT, Art. 2).

## Pendientes / decisiones de diseño

### Q1. Redondeo: ¿soles enteros o céntimos en la liquidación anual?
- **Hecho**: SUNAT determina la deuda en **soles enteros** (RS 025-2000/SUNAT).
  El motor usa céntimos (2 decimales).
- **Pregunta**: ¿debe el motor redondear la liquidación anual a soles enteros
  para reproducir exactamente el Formulario 709, o mantener céntimos como
  estimación referencial?
- **Estado**: el ground truth se construye con inputs que evitan ambigüedad
  (resultados limpios) salvo el caso oficial SUNAT, donde se anota el delta de
  redondeo. **No** se cambió `money.py` en esta fase. Requiere decisión del
  dueño del producto.
- **Sub-pregunta**: ¿SUNAT redondea **cada paso** intermedio a enteros, o solo
  el impuesto/saldo final? El caso 2024 muestra el 20% redondeado a entero
  (paso intermedio), lo que sugiere redondeo por paso. No hay norma que liste
  exactamente qué pasos se redondean → **abierto**.

### Q2. Obligación de DJ anual: ¿`bruto > 7 UIT` o `saldo a favor del fisco`?
- **Hecho**: la regla legal (RS 271-2019/SUNAT) es "determina saldo a favor del
  fisco". El motor usa el proxy `bruto anual > 7 UIT`.
- **Pregunta**: ¿se reemplaza el proxy por la regla `balance > 0`, o se
  mantienen ambos (el de 7 UIT como heurística informativa)?
- **Estado**: documentado; no modificado. El campo `must_declare_annual` del
  resultado anual hoy refleja el proxy de 7 UIT.

### Q3. Umbral mensual: ¿"supera" estricto (>) o "≥"?
- **Hecho**: el motor trata "obligado si ingreso del mes **> umbral**" (estricto)
  y "suspensión procede si proyección **≤ umbral**".
- **Pregunta**: la redacción de SUNAT ("ingresos que no superen el monto de …")
  apoya el criterio estricto, pero conviene confirmar el tratamiento del valor
  **exacto** en el umbral con un caso oficial. No se halló un ejemplo SUNAT que
  caiga justo en el umbral. → **abierto** (riesgo bajo; afecta solo el borde
  exacto).

### Q4. Umbrales 2024 (no implementados)
- Los valores 2024 citados en la tabla maestra (3,755 / 3,004 / 45,063 / 36,050)
  son **referenciales**. El año 2024 no está en el registro del motor. Si se
  agrega 2024 (p. ej. para reproducir el caso práctico oficial), confirmar la RS
  del ejercicio 2024 antes de usarlos.
- UIT 2024 = S/ 5,150 (citado como DS 309-2023-EF): verificar el número de DS
  antes de afirmarlo en producción.

### Q5. "Otros servicios profesionales" deducibles (3 UIT)
- La lista de profesiones de 4ta categoría cuyos honorarios son deducibles al
  30% es cerrada y la fija el Reglamento (DS 248-2018-EF y modificatorias). El
  motor no valida la profesión específica, solo el tipo de gasto. → matiz
  conocido; no bloquea cálculos.

## Plataforma / integración SUNAT (de STRATEGY.md y MVP_PLAN.md)

### Q6. Esquema XML del Recibo por Honorarios Electrónico (RHE)
- Para la ingesta por XML (F2) hay que confirmar el **esquema exacto** del XML del
  RHE (UBL de SUNAT): nombres de campos para monto bruto, retención, fecha de
  emisión/cobro, tipo de renta. No se construye el parser hasta tener un XML real
  de muestra y el esquema oficial. PDF como fallback frágil.

### Q7. Mapeo de casillas del Formulario Virtual 709
- La declaración guiada (F2/F3) requiere mapear cada monto del motor a la
  **casilla** correspondiente del FV 709 y a la "información personalizada"
  pre-llenada de SUNAT. El catálogo de casillas debe confirmarse contra la
  cartilla/ayuda oficial del 709 del ejercicio. → abierto hasta F2.

### Q8. Cronograma de vencimientos por ejercicio
- Las fechas de la DJ anual por último dígito de RUC las fija SUNAT cada año por
  resolución. La tabla del calendario (F5) debe poblarse del cronograma oficial
  del ejercicio vigente y citarse. Nota de realidad: el cronograma de la DJ anual
  2025 vence entre abril y el 27/05/2026 (RUC en 0), es decir ya prácticamente
  vencido a junio 2026; el calendario debe indicar estado y apuntar al siguiente.

### Q9. Modelo de "ahorro" y "saldo a favor" del asesor de suspensión
- El cálculo de "cuánto dejarías de que te retengan" y "saldo a favor estimado"
  debe definirse con precisión (supuestos de proyección de ingresos restantes,
  retenciones ya sufridas) y verificarse con casos en el ground truth antes de
  exponerse. No se promete devolución automática.

### Q10. La proyección de retención futura no distingue el tipo de pagador
- **Hecho**: `suspension_advice` estima la retención futura como 8% sobre TODO el
  ingreso que falta percibir. En la realidad (Art. 74 LIR) solo retienen los
  **agentes de retención** (empresas / personas con negocio del Régimen General o
  MYPE), y solo cuando el recibo **supera S/ 1,500**; una **persona natural sin
  negocio NO retiene**. Tampoco se descuentan recibos individuales ≤ S/ 1,500.
- **Consecuencia**: la retención futura proyectada es una **cota superior**. Para
  un freelancer que factura a personas naturales, la retención real puede ser
  menor (incluso 0), por lo que el "ahorro por suspender" estaría sobreestimado.
- **Por qué es conservador para el wedge**: sobreestimar la retención hace que el
  asesor sea más propenso a decir "suspende"; eso favorece el flujo de caja del
  usuario, pero **no** afecta su impuesto anual ni lo expone a sub-pagar (el
  impuesto se calcula aparte con el motor verificado). Aun así, debe **comunicarse
  como estimado** y, idealmente, permitir indicar qué parte del ingreso futuro
  proviene de clientes que retienen.
- **Propuesta**: en una iteración, parametrizar `share_retained` (proporción del
  ingreso futuro sujeta a retención) y/o ingerir recibos para aplicar la regla de
  S/ 1,500 por recibo. Por ahora se documenta y la UI lo enmarca como estimado.
