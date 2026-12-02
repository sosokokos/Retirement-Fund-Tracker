<!--
  App.vue - the single page: header, KPI cards, lineup table, drawer, fee calculator, footer.
  Where it fits: mounted by main.js. It loads data through api.js and passes it down
  to the components. Holds the page state: selected quarter-end and selected fund.
-->
<script setup>
import { onMounted, ref, watch } from 'vue'
import FeeCalculator from './components/FeeCalculator.vue'
import FundDrawer from './components/FundDrawer.vue'
import KpiCards from './components/KpiCards.vue'
import LineupTable from './components/LineupTable.vue'
import { downloadReport, getLineup, getPlan } from './api'
import { formatDate } from './format'

const plan = ref(null)
const lineup = ref(null)
const asOf = ref('')
const selectedFund = ref(null)
const loading = ref(true)
const apiError = ref(false)
const downloading = ref(false)
const downloadError = ref('')

async function loadLineup() {
  loading.value = true
  try {
    lineup.value = await getLineup(asOf.value)
    apiError.value = false
  } catch (error) {
    apiError.value = true
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  try {
    plan.value = await getPlan()
    asOf.value = plan.value.as_of_options[0] // newest quarter-end first
  } catch (error) {
    apiError.value = true
    loading.value = false
  }
})

// Whenever the as-of dropdown changes (including the first time it's set), reload.
watch(asOf, (value) => {
  selectedFund.value = null
  if (value) loadLineup()
})

async function onDownload() {
  downloading.value = true
  downloadError.value = ''
  try {
    await downloadReport(asOf.value)
  } catch (error) {
    downloadError.value = 'Could not generate the report. Is the backend running?'
  } finally {
    downloading.value = false
  }
}
</script>

<template>
  <div class="page">
    <header class="header">
      <div>
        <h1>{{ plan?.sponsor_name ?? 'Fund Lineup Monitor' }}</h1>
        <p class="muted">{{ plan?.plan_type ?? 'Loading plan…' }} · Investment lineup review</p>
      </div>
      <div class="controls">
        <label class="as-of">
          <span class="muted">As of</span>
          <select v-model="asOf" :disabled="!plan">
            <option v-for="option in plan?.as_of_options ?? []" :key="option" :value="option">
              {{ formatDate(option) }}
            </option>
          </select>
        </label>
        <button class="primary" :disabled="downloading || !asOf || apiError" @click="onDownload">
          <span v-if="downloading" class="spinner"></span>
          {{ downloading ? 'Generating…' : 'Download Plan Review' }}
        </button>
      </div>
    </header>

    <p v-if="downloadError" class="download-error">{{ downloadError }}</p>

    <div v-if="apiError" class="card error">
      <h2>Can't reach the data service</h2>
      <p class="muted">
        Start the backend with <code>uvicorn app.main:app</code> (from the <code>backend</code> folder),
        then reload this page.
      </p>
    </div>

    <template v-else>
      <KpiCards :summary="lineup?.summary" :loading="loading" />
      <LineupTable :funds="lineup?.funds ?? []" :loading="loading" @select="selectedFund = $event" />
      <FeeCalculator />
    </template>

    <footer class="footer muted">
      Prices: Yahoo Finance (last price date {{ formatDate(lineup?.summary.last_price_date) }}).
      MERs as of {{ formatDate(plan?.mer_as_of) }}. ETF proxies used for illustration.
      Not investment advice.
    </footer>

    <FundDrawer :fund="selectedFund" :as-of="asOf" @close="selectedFund = null" />
  </div>
</template>

<style scoped>
.page {
  max-width: 1200px;
  margin: 0 auto;
  padding: var(--space-6) var(--space-5);
  display: flex;
  flex-direction: column;
  gap: var(--space-5);
}
.header { display: flex; justify-content: space-between; align-items: flex-end; gap: var(--space-5); flex-wrap: wrap; }
h1 { font-size: 26px; font-weight: 700; color: var(--color-primary); letter-spacing: -0.01em; }
.controls { display: flex; align-items: flex-end; gap: var(--space-4); }
.as-of { display: flex; flex-direction: column; gap: var(--space-1); font-size: 12px; }
select {
  padding: 9px 12px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-small);
  background: var(--color-surface);
  font: inherit;
  font-size: 14px;
  cursor: pointer;
}
.primary {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  padding: 10px 18px;
  border: none;
  border-radius: var(--radius-small);
  background: var(--color-primary);
  color: white;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: background var(--transition), transform var(--transition);
}
.primary:hover:not(:disabled) { background: var(--color-primary-hover); transform: translateY(-1px); }
.primary:disabled { opacity: 0.6; cursor: not-allowed; }
.spinner {
  width: 14px;
  height: 14px;
  border: 2px solid rgba(255, 255, 255, 0.4);
  border-top-color: white;
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }
.download-error { color: var(--color-fail); font-size: 13px; text-align: right; }
.error h2 { color: var(--color-fail); font-size: 18px; margin-bottom: var(--space-2); }
code { background: var(--color-bg); padding: 2px 6px; border-radius: 4px; }
.footer { font-size: 12px; text-align: center; padding-bottom: var(--space-4); }

@media (max-width: 760px) {
  .controls { width: 100%; flex-wrap: wrap; }
}
</style>
