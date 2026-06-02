# ContaAgente

Agente contable para freelancers peruanos: calcula el **Impuesto a la Renta
de Cuarta Categoría** (recibos por honorarios).

Responde:

1. Pagos a cuenta mensuales.
2. Impuesto a la renta anual.
3. Si está obligado a declarar (mensual / anual).
4. Si puede solicitar suspensión de retenciones.
5. Un resumen claro de la situación tributaria.

## Principio de diseño

> El motor de cálculo es **determinístico y puro**. El LLM **nunca** calcula
> impuestos: solo conversa y orquesta llamadas a las herramientas. Los tests
> son la fuente de verdad.

```
src/
  config/tax_params.py   Parámetros por año fiscal (UIT, tasas, umbrales)
  models/                Modelos Pydantic (contribuyente, ingresos, resultados)
  engine/                Motor de cálculo — funciones puras, 100% testeables
  agent/                 Orquestador con Anthropic SDK (única parte con LLM)
  api/                   Endpoints FastAPI
tests/                   pytest — incluye los 8 casos obligatorios del spec
examples/                Script ejecutable de ejemplos
```

## Instalación

```bash
pip install -e ".[dev]"
```

Python 3.11+.

## Tests

```bash
python -m pytest
```

Cubren los 8 casos obligatorios (caso simple, ejemplo SUNAT, múltiples
tramos, tope 24 UIT, director Art. 33b, retención, pago a cuenta, gastos
3 UIT) más casos límite y un test end-to-end.

## Ejemplos (sin API key)

```bash
python examples/example_calculations.py
```

## API REST

```bash
uvicorn src.api.routes:app --reload
```

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET  | `/health` | Estado y años soportados |
| POST | `/api/v1/annual-tax` | Liquidación anual (cuerpo: `AnnualIncome`) |
| POST | `/api/v1/monthly-payment` | Pago a cuenta mensual |
| POST | `/api/v1/retention` | Retención de un recibo |
| POST | `/api/v1/obligations` | Resumen de obligaciones |
| POST | `/api/v1/suspension-advice` | Asesor de suspensión de retenciones (FV 1609) |
| POST | `/api/v1/projection` | Proyección anual "sin sorpresas" |
| POST | `/api/v1/agent/chat` | Agente conversacional (requiere `ANTHROPIC_API_KEY`) |

Documentación interactiva en `/docs`.

> Los montos se manejan internamente como `Decimal` para precisión exacta.

## Agente conversacional

```python
from src.agent import ContaAgente

agente = ContaAgente()  # usa ANTHROPIC_API_KEY; modelo claude-opus-4-7
print(agente.chat("Gané 60,000 soles en 2025 como diseñador. ¿Cuánto pago?"))
```

Configurable vía env `CONTAAGENTE_MODEL`. El system prompt está congelado y
se cachea (prompt caching) para abaratar la conversación.

## Años fiscales soportados

| Año | UIT | 7 UIT (DJ anual) | Umbral mensual 4ta | Suspensión 4ta |
|-----|-----|------------------|--------------------|----------------|
| 2026 | S/ 5,500 | S/ 38,500 | S/ 4,010 | S/ 48,125 |
| 2025 | S/ 5,350 | S/ 37,450 | S/ 3,901 | S/ 46,813 |

Agregar un año = agregar una entrada en `src/config/tax_params.py`. Nada se
hardcodea en la lógica. Ver el proceso paso a paso en
`skills/contabilidad-peru-4ta/SKILL.md`.

## Fuentes legales

UIT 2026: DS 301-2025-EF · UIT 2025: DS 260-2024-EF · Umbrales 2026:
RS 000390-2025/SUNAT · Umbrales 2025: RS 000297-2024/SUNAT · Escala progresiva:
Art. 53 LIR · Deducción 20%: Art. 45 LIR · 7 UIT y 3 UIT: Art. 46 LIR ·
Retenciones: Art. 74 LIR · Pagos a cuenta: Art. 86 LIR · Redondeo:
RS 025-2000/SUNAT.

## Documentación de confiabilidad

| Artefacto | Contenido |
|-----------|-----------|
| `research/normativa_cuarta_categoria.md` | Investigación con citas oficiales |
| `research/reconciliacion.md` | Tabla código vs. normativa (discrepancias) |
| `ground_truth/casos.yaml` | 51 casos verificados a mano (verdad absoluta) |
| `skills/contabilidad-peru-4ta/SKILL.md` | Referencia congelada y proceso anual |
| `RESEARCH_REPORT.md` | Resumen ejecutivo |
| `OPEN_QUESTIONS.md` | Preguntas abiertas sin fuente confirmada |

> Cualquier cambio al motor debe re-validarse contra `ground_truth/casos.yaml`
> (`python -m pytest tests/test_ground_truth.py`) antes de hacer merge.

## Aviso

Estimaciones referenciales. No reemplazan asesoría profesional ni la
declaración oficial ante SUNAT.
