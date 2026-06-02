import { useState } from "react";
import { computeAnnualTax } from "../api";
import type { AnnualTaxResult } from "../types";
import { soles } from "../format";

interface Props {
  years: number[];
}

// Mapea el código de cada paso a su base legal, para mostrar la cita.
const CITA: Record<string, string> = {
  PASO_1: "Art. 33 LIR",
  PASO_2A: "Art. 45 LIR (deducción 20%, tope 24 UIT)",
  PASO_2B: "Art. 45 LIR",
  PASO_2C: "Art. 33/34 LIR",
  PASO_3: "Art. 46 LIR (7 UIT)",
  PASO_4: "Art. 46 LIR (hasta 3 UIT)",
  PASO_5A: "Art. 49 LIR (donaciones, tope 10%)",
  PASO_5B: "Art. 49 LIR (ITF)",
  PASO_5C: "Renta Neta Imponible",
  PASO_6: "Art. 53 LIR (escala progresiva)",
  PASO_7A: "Art. 74 LIR (retenciones)",
  PASO_7B: "Art. 86 LIR (pagos a cuenta)",
  PASO_7C: "Art. 87 LIR (saldo)",
};

export function AnnualCalculator({ years }: Props) {
  const [year, setYear] = useState(years[0] ?? 2026);
  const [gross33a, setGross33a] = useState("");
  const [gross33b, setGross33b] = useState("");
  const [fifth, setFifth] = useState("");
  const [retentions, setRetentions] = useState("");
  const [pac, setPac] = useState("");
  const [result, setResult] = useState<AnnualTaxResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setResult(null);
    if (!gross33a && !gross33b) {
      setError("Ingresa al menos tus honorarios (33a) o tus dietas de director (33b).");
      return;
    }
    setLoading(true);
    try {
      const r = await computeAnnualTax({
        year,
        gross_33a: gross33a || "0",
        gross_33b: gross33b || "0",
        fifth_category_net: fifth || "0",
        retentions_total: retentions || "0",
        payments_on_account_total: pac || "0",
      });
      setResult(r);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error desconocido.");
    } finally {
      setLoading(false);
    }
  }

  const balance = result ? Number(result.balance) : 0;

  return (
    <section className="card">
      <h2>Calculadora anual</h2>
      <p className="lead">
        Calcula tu Impuesto a la Renta de Cuarta Categoría con el desglose paso a
        paso y la base legal de cada cifra.
      </p>

      <form onSubmit={onSubmit} className="grid">
        <label>
          Año fiscal
          <select value={year} onChange={(e) => setYear(Number(e.target.value))}>
            {years.map((y) => (
              <option key={y} value={y}>
                {y}
              </option>
            ))}
          </select>
        </label>
        <label>
          Honorarios del año (33a) — S/
          <input
            inputMode="decimal"
            value={gross33a}
            onChange={(e) => setGross33a(e.target.value)}
            placeholder="Ej. 60000"
          />
        </label>
        <label>
          Dietas de director (33b) — S/
          <input
            inputMode="decimal"
            value={gross33b}
            onChange={(e) => setGross33b(e.target.value)}
            placeholder="0"
          />
        </label>
        <label>
          Renta neta de 5ta (sueldo) — S/
          <input
            inputMode="decimal"
            value={fifth}
            onChange={(e) => setFifth(e.target.value)}
            placeholder="0"
          />
        </label>
        <label>
          Retenciones del año — S/
          <input
            inputMode="decimal"
            value={retentions}
            onChange={(e) => setRetentions(e.target.value)}
            placeholder="0"
          />
        </label>
        <label>
          Pagos a cuenta del año — S/
          <input
            inputMode="decimal"
            value={pac}
            onChange={(e) => setPac(e.target.value)}
            placeholder="0"
          />
        </label>
        <button type="submit" disabled={loading} className="primary">
          {loading ? "Calculando…" : "Calcular"}
        </button>
      </form>

      {error && <p className="error">{error}</p>}

      {result && (
        <div className="result">
          <div className={balance > 0 ? "headline pay" : "headline favor"}>
            {balance > 0 ? (
              <>
                <span className="headline-label">Te tocaría pagar</span>
                <span className="headline-amount">{soles(balance)}</span>
              </>
            ) : balance < 0 ? (
              <>
                <span className="headline-label">Tienes saldo a favor</span>
                <span className="headline-amount">{soles(Math.abs(balance))}</span>
                <span className="headline-sub">
                  Puedes pedir su devolución (FV 1649) o compensarlo.
                </span>
              </>
            ) : (
              <>
                <span className="headline-label">Tu saldo es</span>
                <span className="headline-amount">{soles(0)}</span>
              </>
            )}
          </div>

          <p className="declare">
            {result.must_declare_annual
              ? "Estás obligado a presentar la Declaración Jurada Anual (FV 709)."
              : "Según tus ingresos brutos, no estarías obligado a la Declaración Anual."}
          </p>

          <h3>Desglose paso a paso</h3>
          <table className="steps">
            <tbody>
              {result.steps.map((s) => (
                <tr key={s.code}>
                  <td className="step-desc">
                    {s.description}
                    <span className="cita">{CITA[s.code] ?? ""}</span>
                  </td>
                  <td className="step-amount">{soles(s.amount)}</td>
                </tr>
              ))}
            </tbody>
          </table>

          {result.brackets.length > 0 && (
            <>
              <h3>Impuesto por tramo (Art. 53 LIR)</h3>
              <table className="brackets">
                <thead>
                  <tr>
                    <th>Tramo</th>
                    <th>Tasa</th>
                    <th>Base</th>
                    <th>Impuesto</th>
                  </tr>
                </thead>
                <tbody>
                  {result.brackets.map((b, i) => (
                    <tr key={i}>
                      <td>
                        {soles(b.lower)} {b.upper ? `– ${soles(b.upper)}` : "a más"}
                      </td>
                      <td>{(Number(b.rate) * 100).toFixed(0)}%</td>
                      <td>{soles(b.base)}</td>
                      <td>{soles(b.tax)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          )}
        </div>
      )}
    </section>
  );
}
