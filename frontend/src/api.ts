// Cliente API. El frontend NO calcula impuestos: delega en el motor verificado.

import type {
  AnnualTaxResult,
  Profile,
  ProjectionResult,
  SuspensionAdvice,
} from "./types";

async function postJSON<T>(path: string, body: unknown): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch {
    throw new Error(
      "No se pudo conectar con el servidor de cálculo. ¿Está corriendo el backend?",
    );
  }
  if (!res.ok) {
    let detail = `Error ${res.status}`;
    try {
      const data = await res.json();
      if (data?.detail) detail = typeof data.detail === "string" ? data.detail : detail;
    } catch {
      /* respuesta sin cuerpo JSON */
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export interface AnnualInput {
  year: number;
  gross_33a?: string;
  gross_33b?: string;
  fifth_category_net?: string;
  retentions_total?: string;
  payments_on_account_total?: string;
}

export function computeAnnualTax(input: AnnualInput): Promise<AnnualTaxResult> {
  return postJSON<AnnualTaxResult>("/api/v1/annual-tax", input);
}

export interface SuspensionInput {
  year: number;
  profile: Profile;
  projected_annual_income: string;
  income_received_so_far?: string;
  retentions_so_far?: string;
  fifth_category_net?: string;
}

export function getSuspensionAdvice(input: SuspensionInput): Promise<SuspensionAdvice> {
  return postJSON<SuspensionAdvice>("/api/v1/suspension-advice", input);
}

export interface ProjectionInput {
  year: number;
  profile: Profile;
  income_received_so_far: string;
  remaining_income: string;
  retentions_so_far?: string;
  payments_on_account_so_far?: string;
  fifth_category_net?: string;
  months_remaining?: number;
}

export function getProjection(input: ProjectionInput): Promise<ProjectionResult> {
  return postJSON<ProjectionResult>("/api/v1/projection", input);
}

export async function supportedYears(): Promise<number[]> {
  try {
    const res = await fetch("/health");
    if (!res.ok) return [2026, 2025];
    const data = await res.json();
    return (data.supported_years as number[]) ?? [2026, 2025];
  } catch {
    return [2026, 2025];
  }
}
