<!--
  PerformanceChart.vue - line chart of fund vs benchmark, both rebased to 100.
  Where it fits: shown inside FundDrawer.vue. It fetches its own data from
  /api/history (through api.js) and has a 1Y / 3Y / 5Y toggle.
-->
<script setup>
import { computed, ref, watch } from 'vue'
import { Line } from 'vue-chartjs'
import {
  CategoryScale, Chart as ChartJS, Filler, Legend, LineElement, LinearScale, PointElement, Tooltip,
} from 'chart.js'
import { getHistory } from '../api'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Legend, Filler)

const props = defineProps({
  fundCode: { type: String, required: true },
  asOf: { type: String, required: true },
  fundLabel: { type: String, default: 'Fund' },
})

const yearOptions = [1, 3, 5]
const years = ref(3)
const history = ref(null)
const loading = ref(false)
const errorMessage = ref('')

// Reload whenever the fund, the as-of date or the 1Y/3Y/5Y choice changes.
watch(
  () => [props.fundCode, props.asOf, years.value],
  async () => {
    loading.value = true
    errorMessage.value = ''
    try {
      history.value = await getHistory(props.fundCode, props.asOf, years.value)
    } catch (error) {
      errorMessage.value = 'Could not load price history.'
    } finally {
      loading.value = false
    }
  },
  { immediate: true },
)

const chartData = computed(() => ({
  labels: history.value?.dates ?? [],
  datasets: [
    {
      label: props.fundLabel,
      data: history.value?.fund ?? [],
      borderColor: '#1f3a5f',
      borderWidth: 2,
      pointRadius: 0,
      pointHoverRadius: 4,
      tension: 0.15,
    },
    {
      label: 'Benchmark',
      data: history.value?.benchmark ?? [],
      borderColor: '#8a9bb0',
      borderWidth: 2,
      borderDash: [6, 4],
      pointRadius: 0,
      pointHoverRadius: 4,
      tension: 0.15,
    },
  ],
}))

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  interaction: { mode: 'index', intersect: false }, // tooltip shows both lines at once
  plugins: {
    legend: { position: 'bottom', labels: { usePointStyle: true, boxWidth: 8 } },
    tooltip: {
      callbacks: { label: (item) => `${item.dataset.label}: ${item.parsed.y.toFixed(1)}` },
    },
  },
  scales: {
    x: { grid: { display: false }, ticks: { maxTicksLimit: 6, maxRotation: 0 } },
    y: { grid: { color: '#eef0f3' }, ticks: { callback: (value) => value.toFixed(0) } },
  },
}
</script>

<template>
  <div>
    <div class="chart-header">
      <h3 class="section-title">Growth of 100</h3>
      <div class="toggle">
        <button
          v-for="option in yearOptions"
          :key="option"
          :class="{ active: years === option }"
          @click="years = option"
        >{{ option }}Y</button>
      </div>
    </div>
    <p v-if="history?.truncated" class="muted note">Less than {{ years }} years of history available.</p>
    <div class="chart-box">
      <div v-if="loading && !history" class="skeleton fill"></div>
      <p v-else-if="errorMessage" class="muted">{{ errorMessage }}</p>
      <Line v-else-if="history" :data="chartData" :options="chartOptions" />
    </div>
  </div>
</template>

<style scoped>
.chart-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-3); }
.section-title { font-size: 14px; font-weight: 600; color: var(--color-primary); }
.toggle { display: inline-flex; background: var(--color-bg); border-radius: var(--radius-small); padding: 2px; }
.toggle button {
  border: none;
  background: transparent;
  padding: 4px 12px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 600;
  color: var(--color-text-muted);
  cursor: pointer;
  transition: background var(--transition), color var(--transition);
}
.toggle button.active { background: var(--color-surface); color: var(--color-primary); box-shadow: 0 1px 2px rgba(16, 24, 40, 0.1); }
.chart-box { position: relative; height: 260px; min-width: 0; }
.fill { height: 100%; }
.note { font-size: 12px; margin-bottom: var(--space-2); }
</style>
