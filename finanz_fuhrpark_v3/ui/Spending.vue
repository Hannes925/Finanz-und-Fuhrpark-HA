<script setup lang="ts">
import { computed } from 'vue'
import { type Tx, money } from './domain'
const props = defineProps<{ entries: Tx[] }>()
const rows = computed(() => {
  const groups = new Map<string, number>()
  for (const t of props.entries) {
    if (t.transfer || t.amount >= 0) continue
    const name = t.group || 'Ohne Kategorie'
    groups.set(name, (groups.get(name) || 0) - t.amount)
  }
  return [...groups.entries()].sort((a, b) => b[1] - a[1])
})
const total = computed(() => rows.value.reduce((n, r) => n + r[1], 0))
</script>
<template>
  <details class="card">
    <summary>Ausgaben nach Kategorie</summary>
    <small>Gefilterte Buchungen ohne Umbuchungen</small>
    <div v-for="[name, amount] in rows" class="row">
      <span
        >{{ name }} ·
        {{
          ((amount / total) * 100).toLocaleString('de-AT', {
            maximumFractionDigits: 1,
          })
        }}
        %<progress :value="amount" :max="total" /></span
      ><b>{{ money(amount) }}</b>
    </div>
    <p v-if="!rows.length">Keine Ausgaben in der Auswahl.</p>
  </details>
</template>
