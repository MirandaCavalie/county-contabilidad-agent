import { useState } from "react";
import { getSuspensionAdvice } from "../api";
import type { Profile, SuspensionAdvice } from "../types";
import { soles } from "../format";

interface Props {
  years: number[];
}

const REC_LABEL: Record<SuspensionAdvice["recommendation"], string> = {
  suspender: "Te conviene suspender",
  evaluar: "Revisa tu saldo a favor",
  no_califica: "No calificas para suspender",
};

export function SuspensionAdvisor({ years }: Props) {
  const [year, setYear] = useState(years[0] ?? 2026);
  const [profile, setProfile] = useState<Profile>("only_4ta");
  const [projected, setProjected] = useState("");
  const [received, setReceived] = useState("");
  const [retentions, setRetentions] = useState("");
  const [result, setResult] = useState<SuspensionAdvice | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setResult(null);
    if (!projected) {
      setError("Ingresa cuánto proyectas ganar este año en honorarios.");
      return;
    }
    setLoading(true);
    try {
      const r = await getSuspensionAdvice({
        year,
        profile,
        projected_annual_income: projected,
        income_received_so_far: received || "0",
        retentions_so_far: retentions || "0",
      });
      setResult(r);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error desconocido.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="card">
      <h2>¿Te están reteniendo de más?</h2>
      <p className="lead">
        Si proyectas ganar poco este año, puedes pedir la <strong>suspensión de
        retenciones</strong> (Formulario 1609) y dejar de prestarle plata a SUNAT
        sin querer.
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
          Perfil
          <select value={profile} onChange={(e) => setProfile(e.target.value as Profile)}>
            <option value="only_4ta">Solo honorarios (4ta)</option>
            <option value="4ta_5ta">Honorarios + sueldo (4ta + 5ta)</option>
            <option value="director">Director / dietas (33b)</option>
          </select>
        </label>
        <label>
          Proyección de honorarios del año — S/
          <input
            inputMode="decimal"
            value={projected}
            onChange={(e) => setProjected(e.target.value)}
            placeholder="Ej. 36000"
          />
        </label>
        <label>
          Honorarios ya cobrados a la fecha — S/
          <input
            inputMode="decimal"
            value={received}
            onChange={(e) => setReceived(e.target.value)}
            placeholder="0"
          />
        </label>
        <label>
          Retenciones que ya te hicieron — S/
          <input
            inputMode="decimal"
            value={retentions}
            onChange={(e) => setRetentions(e.target.value)}
            placeholder="0"
          />
        </label>
        <button type="submit" disabled={loading} className="primary">
          {loading ? "Evaluando…" : "Evaluar"}
        </button>
      </form>

      {error && <p className="error">{error}</p>}

      {result && (
        <div className="result">
          <div className={`rec rec-${result.recommendation}`}>
            {REC_LABEL[result.recommendation]}
          </div>

          <div className="advice-grid">
            <div className="advice-item">
              <span className="advice-label">Impuesto anual estimado</span>
              <span className="advice-value">{soles(result.estimated_annual_tax)}</span>
            </div>
            <div className="advice-item">
              <span className="advice-label">Umbral para suspender</span>
              <span className="advice-value">{soles(result.suspension_threshold)}</span>
            </div>
            {Number(result.cash_savings_by_suspending) > 0 && (
              <div className="advice-item highlight">
                <span className="advice-label">Dejarías de inmovilizar</span>
                <span className="advice-value">
                  {soles(result.cash_savings_by_suspending)}
                </span>
              </div>
            )}
            {Number(result.already_overpaid) > 0 && (
              <div className="advice-item highlight">
                <span className="advice-label">Saldo a favor que ya tienes</span>
                <span className="advice-value">{soles(result.already_overpaid)}</span>
              </div>
            )}
          </div>

          <ul className="notes">
            {result.notes.map((n, i) => (
              <li key={i}>{n}</li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
