# ContaAgente — Frontend

Interfaz web (Vite + React + TypeScript) para freelancers. **Solo presenta**: toda
la matemática vive en el motor verificado (FastAPI), nunca en el cliente.

## Pantallas (MVP)

- **¿Me retienen de más?** — Asesor de suspensión de retenciones (FV 1609): si
  calificas, cuánto dejarías de inmovilizar y cuánto saldo a favor tienes.
- **Calculadora anual** — Impuesto de 4ta con desglose paso a paso y cita legal.

## Desarrollo

Requiere el backend corriendo en `http://127.0.0.1:8000`:

```bash
# en la raíz del repo
uvicorn src.api.routes:app --reload
```

Luego, en `frontend/`:

```bash
npm install
npm run dev     # http://localhost:5173 (proxy /api -> backend)
```

## Build

```bash
npm run build   # typecheck (tsc) + bundle (vite) -> dist/
```

## Privacidad

No hay cuentas ni base de datos. El frontend no pide ni guarda la Clave SOL. Los
montos se envían al backend solo para calcular y no se almacenan.
