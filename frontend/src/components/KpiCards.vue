<!--
  KpiCards.vue - four summary cards: funds in lineup, and the Pass / Watch / Fail counts.
  Where it fits: shown by App.vue under the header; `summary` comes from /api/lineup.
-->
<script setup>
import { computed } from 'vue'

const props = defineProps({
  summary: { type: Object, default: null },
  loading: { type: Boolean, default: false },
})

const cards = computed(() => [
  { label: 'Funds in lineup', value: props.summary?.total, color: 'var(--color-primary)' },
  { label: 'Pass', value: props.summary?.pass, color: 'var(--color-pass)' },
  { label: 'Watch', value: props.summary?.watch, color: 'var(--color-watch)' },
  { label: 'Fail', value: props.summary?.fail, color: 'var(--color-fail)' },
])
</script>

<template>
  <div class="kpi-grid">
    <div v-for="card in cards" :key="card.label" class="card kpi">
      <div class="label muted">{{ card.label }}</div>
      <div v-if="loading || card.value === undefined" class="skeleton value-skeleton"></div>
      <div v-else class="value" :style="{ color: card.color }">{{ card.value }}</div>
    </div>
  </div>
</template>

<style scoped>
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: var(--space-4);
}
.kpi { padding: var(--space-4) var(--space-5); transition: transform var(--transition); }
.kpi:hover { transform: translateY(-2px); }
.label { font-size: 13px; font-weight: 500; }
.value { font-size: 34px; font-weight: 700; line-height: 1.2; margin-top: var(--space-1); }
.value-skeleton { height: 40px; width: 60px; margin-top: var(--space-1); }

@media (max-width: 760px) {
  .kpi-grid { grid-template-columns: repeat(2, 1fr); }
}
</style>
