<script setup lang="ts">
import { computed, ref } from 'vue';
import { question, answerPick, type PickGroup } from './pick';
import { date, euro } from './model';
const q = question.value!;
const all = q.groups.flatMap((g) => g.rows);
const chosen = ref(new Set(all.filter((r) => !r.off).map((r) => r.id)));
const count = computed(() => chosen.value.size);
const ticked = (g: PickGroup) =>
  g.rows.filter((r) => chosen.value.has(r.id)).length;
function set(rows: { id: string }[], on: boolean) {
  for (const r of rows)
    if (on) chosen.value.add(r.id);
    else chosen.value.delete(r.id);
}
const on = (e: Event) => (e.target as HTMLInputElement).checked;
</script>
<template>
  <div class="overlay" role="dialog" aria-modal="true" :aria-label="q.title">
    <div class="sheet">
      <h2>{{ q.title }}</h2>
      <small>{{
        q.hint ||
        'Buchungen ohne Haken bleiben offen und sind beim nächsten Mal nicht mehr vorausgewählt.'
      }}</small>
      <div class="line">
        <button type="button" @click="set(all, true)">Alle</button>
        <button type="button" @click="set(all, false)">Keine</button>
        <small>{{ count }} von {{ all.length }} ausgewählt</small>
      </div>
      <section v-for="g in q.groups" :key="g.title" class="group">
        <label class="check head"
          ><input
            type="checkbox"
            :checked="ticked(g) === g.rows.length"
            :indeterminate="ticked(g) > 0 && ticked(g) < g.rows.length"
            @change="set(g.rows, on($event))"
          /><span>{{ g.title }} ({{ g.rows.length }})</span></label
        >
        <label v-for="r in g.rows" :key="r.id" class="check"
          ><input
            type="checkbox"
            :checked="chosen.has(r.id)"
            @change="set([r], on($event))"
          /><span class="text"
            ><b>{{ r.name }}</b
            ><small :class="{ long: r.long }">{{
              [r.date === undefined ? '' : date(r.date), r.note]
                .filter(Boolean)
                .join(' · ')
            }}</small></span
          ><b v-if="r.amount !== undefined" class="amount">{{
            euro(r.amount)
          }}</b></label
        >
      </section>
      <div class="line">
        <button type="button" @click="answerPick(null)">Abbrechen</button>
        <button type="button" class="primary" @click="answerPick(chosen)">
          {{ count ? count + ' ' + q.action : 'Keine übernehmen' }}
        </button>
      </div>
    </div>
  </div>
</template>
<style scoped>
.group {
  border: 1px solid #dbe5e8;
  border-radius: 12px;
  overflow: hidden;
}
.group label {
  padding: 8px 12px;
  gap: 10px;
}
.group label + label {
  border-top: 1px solid #edf2f3;
}
.head {
  background: #f1f6f6;
}
.group input {
  flex-shrink: 0;
}
.group span {
  min-width: 0;
  flex: 1;
  overflow-wrap: anywhere;
}
.text small {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.text small.long {
  display: block;
  white-space: pre-line;
}
.amount {
  white-space: nowrap;
}
.sheet > small {
  white-space: pre-line;
}
</style>
