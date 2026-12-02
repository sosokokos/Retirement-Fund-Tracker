<!--
  FeeCalculator.vue - "What do fees cost a member?" Compares two MERs over time.
  Where it fits: a card at the bottom of App.vue. Computed entirely in the browser;
  it never calls the backend.
-->
<script setup>
import { computed, reactive } from 'vue'
import { Line } from 'vue-chartjs'
import {
  CategoryScale, Chart as ChartJS, Legend, LineElement, LinearScale, PointElement, Tooltip,
} from 'chart.js'
import { formatMoney } from '../format'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Legend)

// Inputs, with the defaults from the spec. MERs are typed as percents (0.25 = 0.25%).
const inputs = reactive({
  startingBalance: 50000,
  annualContribution: 5000,
  years: 25,
  expectedReturn: 6,
  lowMer: 0.25,
  highMer: 1.25,
})

// Balance at the end of each year, from year 0 to `years`.
// Each year: balance grows by (expected return - MER), then the contribution is added.
// Example: $1,000 at 6% return and 1% MER, no contribution -> 1000 x 1.05 = $1,050.
function balancesByYear(merPercent) {
  const netRate = (inputs.expectedReturn - merPercent) / 100
  const balances = [inputs.startingBalance]
  for (let year = 1; year <= inputs.years; year++) {
    balances.push(balances[year - 1] * (1 + netRate) + inputs.annualContribution)
  }
  return balances
}

const lowBalances = computed(() => balancesByYear(inputs.lowMer))
const highBalances = computed(() => balancesByYear(inputs.highMer))
const lowEnd = computed(() => lowBalances.value.at(-1))
const highEnd = computed(() => highBalances.value.at(-1))
const difference = computed(() => lowEnd.value - highEnd.value)

const chartData = computed(() => ({
  labels: lowBalances.value.map((_, year) => `Year ${year}`),
  datasets: [
    { label: `MER ${inputs.lowMer}%`, data: lowBalances.value, borderColor: '#1e8e5a', borderWidth: 2, pointRadius: 0, tension: 0.2 },
    { label: `MER ${inputs.highMer}%`, data: highBalances.value, borderColor: '#c0392b', borderWidth: 2, pointRadius: 0, tension: 0.2 },
  ],
}))

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  interaction: { mode: 'index', intersect: false },
  plugins: {
    legend: { position: 'bottom', labels: { usePointStyle: true, boxWidth: 8 } },
    tooltip: { callbacks: { label: (item) => `${item.dataset.label}: ${formatMoney(item.parsed.y)}` } },
  },
  scales: {
    x: { grid: { display: false }, ticks: { maxTicksLimit: 6, maxRotation: 0 } },
    y: { grid: { color: '#eef0f3' }, ticks: { callback: (value) => '$' + Math.round(value / 1000) + 'k' } },
  },
}

const fields = [
  { key: 'startingBalance', label: 'Starting balance ($)', step: 1000 },
  { key: 'annualContribution', label: 'Annual contribution ($)', step: 500 },
  { key: 'years', label: 'Years', step: 1 },
  { key: 'expectedReturn', label: 'Expected return (%)', step: 0.5 },
  { key: 'lowMer', label: 'Lower MER (%)', step: 0.05 },
  { key: 'highMer', label: 'Higher MER (%)', step: 0.05 },
]
</script>

<template>
  <section class="card">
    <h2 class="card-title">What do fees cost a member?</h2>
    <p class="muted intro">
      Two members invest the same way, but one pays a higher annual fee (MER).
    </p>
    <div class="layout">
      <div class="left">
        <div class="inputs">
          <label v-for="field in fields" :key="field.key">
            <span class="muted">{{ field.label }}</span>
            <input v-model.number="inputs[field.key]" type="number" :step="field.step" min="0" />
          </label>
        </div>
        <div class="results">
          <div>
            <div class="muted">Ending balance at {{ inputs.lowMer }}%</div>
            <div class="amount">{{ formatMoney(lowEnd) }}</div>
          </div>
          <div>
            <div class="muted">Ending balance at {{ inputs.highMer }}%</div>
            <div class="amount">{{ formatMoney(highEnd) }}</div>
          </div>
        </div>
        <div class="difference">
          <div class="muted">Cost of the higher fee</div>
          <div class="big">{{ formatMoney(difference) }}</div>
        </div>
      </div>
      <div class="chart-box">
        <Line :data="chartData" :options="chartOptions" />
      </div>
    </div>
  </section>
</template>

<style scoped>
.intro { margin: var(--space-1) 0 var(--space-4); }
.layout { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: var(--space-5); align-items: start; }
.inputs { display: grid; grid-template-columns: 1fr 1fr; gap: var(--space-3); }
label { display: flex; flex-direction: column; gap: var(--space-1); font-size: 12px; }
input {
  padding: 8px 10px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-small);
  font: inherit;
  font-size: 14px;
  color: var(--color-text);
  transition: border-color var(--transition), box-shadow var(--transition);
}
input:focus { outline: none; border-color: var(--color-primary); box-shadow: 0 0 0 3px rgba(31, 58, 95, 0.12); }
.results { display: grid; grid-template-columns: 1fr 1fr; gap: var(--space-3); margin-top: var(--space-4); }
.amount { font-size: 20px; font-weight: 600; }
.difference { margin-top: var(--space-4); padding: var(--space-4); border-radius: var(--radius-small); background: var(--color-fail-bg); }
.big { font-size: 36px; font-weight: 700; color: var(--color-fail); line-height: 1.2; }
.left { min-width: 0; }
.chart-box { position: relative; height: 320px; min-width: 0; }

@media (max-width: 900px) {
  .layout { grid-template-columns: minmax(0, 1fr); }
}
</style>
