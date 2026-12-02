// api.js - the only file that talks to the backend
// App.vue and PerformanceChart.vue call these functions
// They hit the FastAPI endpoints in backend/app/main.py

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

// fetch JSON from the backend, throw an Error on any HTTP failure
async function getJson(path) {
  const response = await fetch(API_URL + path)
  if (!response.ok) throw new Error(`Request failed (${response.status}) for ${path}`)
  return response.json()
}

// GET /api/plan -> sponsor, plan type, default fund, MER date, as-of options
export function getPlan() {
  return getJson('/api/plan')
}

// GET /api/lineup -> every fund's numbers + summary for one quarter-end
export function getLineup(asOf) {
  return getJson(`/api/lineup?as_of=${asOf}`)
}

// GET /api/history/{fund} -> fund and benchmark rebased to 100
export function getHistory(fundCode, asOf, years) {
  return getJson(`/api/history/${fundCode}?as_of=${asOf}&years=${years}`)
}

// download the PowerPoint, fetch it as a blob then click a temporary link
export async function downloadReport(asOf) {
  const response = await fetch(`${API_URL}/api/report.pptx?as_of=${asOf}`)
  if (!response.ok) throw new Error(`Report failed (${response.status})`)
  const blob = await response.blob()
  const link = document.createElement('a')
  link.href = URL.createObjectURL(blob)
  link.download = `Plan Review ${asOf}.pptx`
  link.click()
  URL.revokeObjectURL(link.href)
}
