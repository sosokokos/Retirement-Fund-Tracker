<!--
  StatusBadge.vue - small coloured pill for Pass, Watch or Fail
  Used by LineupTable.vue and FundDrawer.vue
  It only displays the status, the backend (rules.py) decides it
-->
<script setup>
defineProps({ status: { type: String, required: true } })
</script>

<template>
  <span class="badge" :class="status.toLowerCase()">{{ status }}</span>
</template>

<style scoped>
.badge {
  display: inline-block;
  padding: 2px 10px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 0.01em;
}
.pass { color: var(--color-pass); background: var(--color-pass-bg); }
.watch { color: var(--color-watch); background: var(--color-watch-bg); }
.fail { color: var(--color-fail); background: var(--color-fail-bg); }
</style>
