import { useState } from "react";
import { getProjection } from "../api";
import type { Profile, ProjectionResult } from "../types";
import { soles } from "../format";

interface Props {
  years: number[];
}

export function ProjectionScreen({ years }: Props) {
  // Enmarcado en el año en curso (2026): la DJ 2025 ya venció.
  const currentYear = years.includes(2026) ? 2026 : years[0];
  const [year, setYear] = useState(currentYear);
  const [profile, setProfile] = useState<Profile>("only_4ta");
  const [received, setReceived] = useState("");
  const [remaining, setRemaining] = useState("");
  const [retentions, setRetentions] = useState("");
  const [pac, setPac] = useState("");
  const [months, setMonths] = useState("6");
  const [result, setResult] = useState<ProjectionResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setResult(null);
    if (!received && !remaining) {
      setError("Ingresa cuánto llevas cobrado este año y/o cuánto falta.");
      return;
    }
    setLoading(true);
    try {
      const r = await getProjection({
        year,
        profile,
        income_received_so_far: received || "0",
        remaining_income: remaining || "0",
        retentions_so_far: retentions || "0",
        payments_on_account_so_far: pac || "0",
        months_remaining: Number(months) || 0,
      });
      setResult(r);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error desconocido.");
    } finally {
      setLoading(false);
    }
  }

  const balance = result ? Number(result.projected_balance) : 0;

  return (
    <section className="card">
      <h2>¿Cuánto voy a deber este año?</h2>
      <p className="lead">
        Proyecta tu impuesto de {year} con lo que llevas cobrado y lo que esperas
        cobrar, para que marzo no te sorprenda.
      </p>

      <form onSubmit={onSubmit} className="grid">
        <label>
          Año en curso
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
          Ya cobrado este año — S/
          <input
            inputMode="decimal"
            value={received}
            onChange={(e) => setReceived(e.target.value)}
            placeholder="Ej. 30000"
          />
        </label>
        <label>
          Estimado de lo que falta cobrar — S/
          <input
            inputMode="decimal"
            value={remaining}
            onChange={(e) => setRemaining(e.target.value)}
            placeholder="Ej. 30000"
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
        <label>
          Pagos a cuenta ya hechos — S/
          <input
            inputMode="decimal"
            value={pac}
            onChange={(e) => setPac(e.target.value)}
            placeholder="0"
          />
        </label>
        <label>
          Meses que faltan del año
          <input
            inputMode="numeric"
            value={months}
            onChange={(e) => setMonths(e.target.value)}
            placeholder="6"
          />
        </label>
        <button type="submit" disabled={loading} className="primary">
          {loading ? "Proyectando…" : "Proyectar"}
        </button>
      </form>

      {error && <p className="error">{error}</p>}

      {result && (
        <div className="result">
          <div className={balance > 0 ? "headline pay" : "headline favor"}>
            {balance > 0 ? (
              <>
                <span className="headline-label">A este ritmo, deberás</span>
                <span className="headline-amount">{soles(balance)}</span>
                {Number(result.recommended_monthly_reserve) > 0 && (
                  <span className="headline-sub">
                    Reserva ~{soles(result.recommended_monthly_reserve)} al mes para
                    no descapitalizarte.
                  </span>
                )}
              </>
            ) : balance < 0 ? (
              <>
                <span className="headline-label">A este ritmo, saldo a favor</span>
                <span className="headline-amount">{soles(Math.abs(balance))}</span>
              </>
            ) : (
              <>
                <span className="headline-label">A este ritmo, tu saldo sería</span>
                <span className="headline-amount">{soles(0)}</span>
              </>
            )}
          </div>

          <div className="advice-grid">
            <div className="advice-item">
              <span className="advice-label">Ingreso anual proyectado</span>
              <span className="advice-value">
                {soles(result.projected_annual_income)}
              </span>
            </div>
            <div className="advice-item">
              <span className="advice-label">Impuesto anual proyectado</span>
              <span className="advice-value">{soles(result.annual.computed_tax)}</span>
            </div>
            <div className="advice-item">
              <span className="advice-label">Ya te retuvieron</span>
              <span className="advice-value">{soles(result.retentions_so_far)}</span>
            </div>
            <div className="advice-item">
              <span className="advice-label">Pagos a cuenta hechos</span>
              <span className="advice-value">{soles(result.payments_so_far)}</span>
            </div>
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
