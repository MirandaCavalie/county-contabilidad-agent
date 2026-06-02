// Tipos espejo de los modelos del backend (src/models/tax_result.py).
// Los montos llegan como string (Decimal serializado) para no perder precisión.

export type Profile = "only_4ta" | "4ta_5ta" | "director";

export interface CalculationStep {
  code: string;
  description: string;
  amount: string;
}

export interface BracketDetail {
  lower: string;
  upper: string | null;
  rate: string;
  base: string;
  tax: string;
}

export interface AnnualTaxResult {
  year: number;
  gross_33a: string;
  gross_33b: string;
  gross_total: string;
  deduction_20: string;
  deduction_20_capped: boolean;
  net_income_4ta: string;
  fifth_category_net: string;
  net_work_income: string;
  deduction_7uit: string;
  deduction_3uit: string;
  donations_deducted: string;
  itf_deducted: string;
  taxable_income: string;
  brackets: BracketDetail[];
  computed_tax: string;
  retentions_total: string;
  payments_on_account_total: string;
  balance: string;
  must_declare_annual: boolean;
  steps: CalculationStep[];
}

export type SuspensionRecommendation = "suspender" | "evaluar" | "no_califica";

export interface SuspensionAdvice {
  year: number;
  qualifies: boolean;
  suspension_threshold: string;
  projected_annual_income: string;
  estimated_annual_tax: string;
  retentions_so_far: string;
  projected_future_retention: string;
  projected_total_retention: string;
  projected_saldo_a_favor: string;
  already_overpaid: string;
  cash_savings_by_suspending: string;
  recommendation: SuspensionRecommendation;
  notes: string[];
}

export interface ProjectionResult {
  year: number;
  income_received_so_far: string;
  remaining_income: string;
  projected_annual_income: string;
  annual: AnnualTaxResult;
  retentions_so_far: string;
  payments_so_far: string;
  projected_balance: string;
  recommended_monthly_reserve: string;
  notes: string[];
}
