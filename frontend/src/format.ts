// Formateo de soles. Los montos llegan como string (Decimal); se formatean solo
// para mostrar, sin alterar el valor calculado por el motor.

export function soles(value: string | number): string {
  const n = typeof value === "number" ? value : Number(value);
  if (Number.isNaN(n)) return String(value);
  return new Intl.NumberFormat("es-PE", {
    style: "currency",
    currency: "PEN",
    minimumFractionDigits: 2,
  }).format(n);
}

export function pct(rate: string | number): string {
  const n = typeof rate === "number" ? rate : Number(rate);
  return `${(n * 100).toFixed(0)}%`;
}
