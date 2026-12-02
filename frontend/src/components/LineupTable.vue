<!--
  LineupTable.vue - the main table: one row per fund, sortable, rows are clickable.
  Where it fits: shown by App.vue; `funds` comes from /api/lineup. Clicking a row
  emits "select" so App.vue opens FundDrawer.vue. Status cells use StatusBadge.vue.
-->
<script setup>
import { computed, ref } from 'vue'
import StatusBadge from './StatusBadge.vue'
import { formatNumber, formatPercent, formatSignedPercent } from '../format'

const props = defineProps({
  funds: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
})
const emit = defineEmits(['select'])

// Each column: header text, the field to sort by, and whether it holds a number.
const columns = [
  { label: 'Fund', key: 'name', numeric: false },
  { label: 'Asset Class', key: 'asset_class', numeric: false },
  { label: 'MER', key: 'mer', numeric: true },
  { label: '1Y', key: 'return_1y', numeric: true },
  { label: '3Y', key: 'return_3y', numeric: true },
  { label: '5Y', key: 'return_5y', numeric: true },
  { label: '3Y vs Benchmark', key: 'excess_return_3y', numeric: true },
  { label: '3Y Sharpe', key: 'sharpe_3y', numeric: true },
  { label: 'Status', key: 'status', numeric: false },
]

const sortKey = ref(null) // null = keep the plan's original order
const sortAscending = ref(true)

// Status sorts by severity (Pass < Watch < Fail), not alphabetically.
const statusRank = { Pass: 0, Watch: 1, Fail: 2 }

function sortValue(fund, key) {
  return key === 'status' ? statusRank[fund.status] : fund[key]
}

function toggleSort(key) {
  if (sortKey.value === key) {
    sortAscending.value = !sortAscending.value
  } else {
    sortKey.value = key
    sortAscending.value = true
  }
}

const sortedFunds = computed(() => {
  if (!sortKey.value) return props.funds
  const direction = sortAscending.value ? 1 : -1
  return [...props.funds].sort((a, b) => {
    const left = sortValue(a, sortKey.value)
    const right = sortValue(b, sortKey.value)
    // Missing values (null) always go to the bottom, whichever way we sort.
    if (left === null && right === null) return 0
    if (left === null) return 1
    if (right === null) return -1
    if (typeof left === 'string') return left.localeCompare(right) * direction
    return (left - right) * direction
  })
})

function excessClass(value) {
  if (value === null || value === 0) return ''
  return value > 0 ? 'positive' : 'negative'
}
</script>

<template>
  <div class="card table-card">
    <div class="table-scroll">
      <table>
        <thead>
          <tr>
            <th
              v-for="column in columns"
              :key="column.key"
              :class="{ numeric: column.numeric, sorted: sortKey === column.key }"
              @click="toggleSort(column.key)"
            >
              {{ column.label }}
              <span class="arrow">{{ sortKey === column.key ? (sortAscending ? '▲' : '▼') : '' }}</span>
            </th>
          </tr>
        </thead>
        <tbody v-if="loading">
          <tr v-for="row in 9" :key="row">
            <td v-for="column in columns" :key="column.key"><div class="skeleton cell-skeleton"></div></td>
          </tr>
        </tbody>
        <tbody v-else>
          <tr v-for="fund in sortedFunds" :key="fund.fund_code" @click="emit('select', fund)">
            <td class="fund-name">
              {{ fund.name }}
              <span v-if="fund.is_default" class="default-tag">Default</span>
            </td>
            <td class="muted">{{ fund.asset_class }}</td>
            <td class="numeric">{{ formatPercent(fund.mer, 2) }}</td>
            <td class="numeric">{{ formatPercent(fund.return_1y) }}</td>
            <td class="numeric">{{ formatPercent(fund.return_3y) }}</td>
            <td class="numeric">{{ formatPercent(fund.return_5y) }}</td>
            <td class="numeric" :class="excessClass(fund.excess_return_3y)">
              {{ formatSignedPercent(fund.excess_return_3y) }}
            </td>
            <td class="numeric">{{ formatNumber(fund.sharpe_3y) }}</td>
            <td><StatusBadge :status="fund.status" /></td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<style scoped>
.table-card { padding: var(--space-2) 0; }
.table-scroll { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; }
th {
  padding: var(--space-3) var(--space-4);
  text-align: left;
  font-size: 12px;
  font-weight: 600;
  color: var(--color-text-muted);
  white-space: nowrap;
  cursor: pointer;
  user-select: none;
  border-bottom: 1px solid var(--color-border);
  transition: color var(--transition);
}
th:hover, th.sorted { color: var(--color-primary); }
.arrow { display: inline-block; width: 10px; font-size: 9px; }
td {
  padding: var(--space-3) var(--space-4);
  border-bottom: 1px solid var(--color-border);
  white-space: nowrap;
}
tbody tr:last-child td { border-bottom: none; }
tbody tr { cursor: pointer; transition: background var(--transition); }
tbody tr:hover { background: var(--color-row-hover); }
.numeric { text-align: right; }
.fund-name { font-weight: 600; color: var(--color-primary); }
.default-tag {
  margin-left: var(--space-2);
  padding: 1px 8px;
  border-radius: 999px;
  background: #e8eef6;
  color: var(--color-primary);
  font-size: 11px;
  font-weight: 600;
}
.positive { color: var(--color-pass); font-weight: 600; }
.negative { color: var(--color-fail); font-weight: 600; }
.cell-skeleton { height: 16px; }
</style>
