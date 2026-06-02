import { useEffect, useState } from "react";
import { AnnualCalculator } from "./components/AnnualCalculator";
import { SuspensionAdvisor } from "./components/SuspensionAdvisor";
import { ProjectionScreen } from "./components/ProjectionScreen";
import { supportedYears } from "./api";

type Tab = "suspension" | "proyeccion" | "anual";

export default function App() {
  const [tab, setTab] = useState<Tab>("suspension");
  const [years, setYears] = useState<number[]>([2026, 2025]);

  useEffect(() => {
    supportedYears().then(setYears);
  }, []);

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          ContaAgente
          <span className="brand-sub">Cuarta categoría, sin dolores de cabeza</span>
        </div>
        <nav className="tabs">
          <button
            className={tab === "suspension" ? "active" : ""}
            onClick={() => setTab("suspension")}
          >
            ¿Me retienen de más?
          </button>
          <button
            className={tab === "proyeccion" ? "active" : ""}
            onClick={() => setTab("proyeccion")}
          >
            ¿Cuánto voy a deber?
          </button>
          <button
            className={tab === "anual" ? "active" : ""}
            onClick={() => setTab("anual")}
          >
            Calculadora anual
          </button>
        </nav>
      </header>

      <main className="content">
        {tab === "suspension" && <SuspensionAdvisor years={years} />}
        {tab === "proyeccion" && <ProjectionScreen years={years} />}
        {tab === "anual" && <AnnualCalculator years={years} />}
      </main>

      <footer className="disclaimer">
        Herramienta de cálculo <strong>referencial</strong>. No reemplaza la
        declaración oficial ante SUNAT ni la asesoría de un contador. No te pedimos
        ni guardamos tu Clave SOL ni tus datos en ningún servidor.
      </footer>
    </div>
  );
}
