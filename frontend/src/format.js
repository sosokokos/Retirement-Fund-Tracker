// format.js - turns the API's decimals into display text (0.0123 -> "1.23%")
// Used by the components that show numbers
// The backend sends plain decimals on purpose, all the formatting happens here

const MINUS = '−' // real minus sign, lines up better than a hyphen

// percent without a sign, 0.1234 -> "12.3%", null -> "—"
export function formatPercent(value, decimals = 1) {
  if (value === null || value === undefined) return '—'
  const text = (Math.abs(value) * 100).toFixed(decimals) + '%'
  return value < 0 ? MINUS + text : text
}

// percent with an explicit + or − sign, -0.0075 -> "−0.75%"
export function formatSignedPercent(value, decimals = 2) {
  if (value === null || value === undefined) return '—'
  const text = (Math.abs(value) * 100).toFixed(decimals) + '%'
  if (value > 0) return '+' + text
  if (value < 0) return MINUS + text
  return text
}

// plain number with fixed decimals (Sharpe ratios), null -> "—"
export function formatNumber(value, decimals = 2) {
  if (value === null || value === undefined) return '—'
  const text = Math.abs(value).toFixed(decimals)
  return value < 0 ? MINUS + text : text
}

// dollar amount with thousands separators, 123456.7 -> "$123,457"
export function formatMoney(value) {
  return '$' + Math.round(value).toLocaleString('en-CA')
}

// "2026-09-30" -> "September 30, 2026", split by hand to avoid time zone shifts
export function formatDate(isoDate) {
  if (!isoDate) return '—'
  const [year, month, day] = isoDate.split('-').map(Number)
  return new Date(year, month - 1, day).toLocaleDateString('en-CA', {
    year: 'numeric', month: 'long', day: 'numeric',
  })
}
