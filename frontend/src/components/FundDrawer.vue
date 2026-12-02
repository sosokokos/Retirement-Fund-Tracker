<!--
  FundDrawer.vue - a side panel that slides in when a table row is clicked.
  Where it fits: opened by App.vue with the selected fund (from LineupTable.vue).
  Shows the tickers, the PerformanceChart, and each rule check with its explanation.
-->
<script setup>
import { onMounted, onUnmounted } from 'vue'
import PerformanceChart from './PerformanceChart.vue'
import StatusBadge from './StatusBadge.vue'

defineProps({
  fund: { type: Object, default: null },
  asOf: { type: String, default: '' },
})
const emit = defineEmits(['close'])

// Close with the Escape key.
function onKeydown(event) {
  if (event.key === 'Escape') emit('close')
}
onMounted(() => window.addEventListener('keydown', onKeydown))
onUnmounted(() => window.removeEventListener('keydown', onKeydown))

// One icon per check result: ✓ passed, ⚠ breached, — not applicable.
const icons = { pass: '✓', breach: '⚠', 'n/a': '—' }
</script>

<template>
  <Transition name="drawer">
    <div v-if="fund" class="overlay" @click.self="emit('close')">
      <aside class="drawer">
        <header>
          <div>
            <h2>{{ fund.name }}</h2>
            <p class="muted tickers">
              Proxy {{ fund.proxy_ticker }} · Benchmark {{ fund.benchmark_ticker }}
            </p>
          </div>
          <div class="header-right">
            <StatusBadge :status="fund.status" />
            <button class="close" aria-label="Close" @click="emit('close')">✕</button>
          </div>
        </header>

        <PerformanceChart
          :fund-code="fund.fund_code"
          :as-of="asOf"
          :fund-label="fund.proxy_ticker"
        />

        <h3 class="section-title">Watchlist checks</h3>
        <ul class="checks">
          <li v-for="check in fund.checks" :key="check.rule" :class="check.result">
            <span class="icon">{{ icons[check.result] }}</span>
            <div>
              <div class="check-label">{{ check.label }}</div>
              <div class="muted">{{ check.explanation }}</div>
            </div>
          </li>
        </ul>
      </aside>
    </div>
  </Transition>
</template>

<style scoped>
.overlay {
  position: fixed;
  inset: 0;
  background: rgba(16, 24, 40, 0.35);
  display: flex;
  justify-content: flex-end;
  z-index: 10;
}
.drawer {
  width: min(520px, 100%);
  height: 100%;
  overflow-y: auto;
  background: var(--color-surface);
  box-shadow: var(--shadow-drawer);
  padding: var(--space-5);
  display: flex;
  flex-direction: column;
  gap: var(--space-5);
}
header { display: flex; justify-content: space-between; align-items: flex-start; gap: var(--space-4); }
h2 { font-size: 20px; color: var(--color-primary); }
.tickers { font-size: 13px; margin-top: var(--space-1); }
.header-right { display: flex; align-items: center; gap: var(--space-3); }
.close {
  border: none;
  background: var(--color-bg);
  width: 32px;
  height: 32px;
  border-radius: 50%;
  cursor: pointer;
  color: var(--color-text-muted);
  transition: background var(--transition);
}
.close:hover { background: var(--color-border); }
.section-title { font-size: 14px; font-weight: 600; color: var(--color-primary); }
.checks { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: var(--space-3); }
.checks li {
  display: flex;
  gap: var(--space-3);
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-small);
  background: var(--color-bg);
}
.icon { font-weight: 700; width: 18px; text-align: center; }
.pass .icon { color: var(--color-pass); }
.breach .icon { color: var(--color-fail); }
.n\/a .icon { color: var(--color-text-muted); }
.check-label { font-weight: 600; }

/* Slide-in animation */
.drawer-enter-active, .drawer-leave-active { transition: background var(--transition); }
.drawer-enter-active .drawer, .drawer-leave-active .drawer { transition: transform 0.25s ease; }
.drawer-enter-from, .drawer-leave-to { background: transparent; }
.drawer-enter-from .drawer, .drawer-leave-to .drawer { transform: translateX(100%); }
</style>
