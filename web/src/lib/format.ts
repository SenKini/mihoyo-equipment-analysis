/** 展示层格式化：纯函数，不许碰框架。 */

/** 体力或次数：整数千分位；0 或非有限值显示占位符。 */
export function formatAmount(value: number): string {
  if (!Number.isFinite(value) || value <= 0) return "—";
  return Math.round(value).toLocaleString("en-US");
}

/** 概率：百分数保留两位，极小于 0.01% 时显示 <0.01%。 */
export function formatRate(rate: number): string {
  if (!Number.isFinite(rate) || rate <= 0) return "—";
  const pct = rate * 100;
  if (pct < 0.01) return "<0.01%";
  return pct.toFixed(2) + "%";
}
