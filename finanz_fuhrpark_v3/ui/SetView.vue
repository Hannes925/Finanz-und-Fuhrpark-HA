<script setup lang="ts">
import { X } from '@lucide/vue';
import { fmt, name, recommendation, type Row } from './model';
import { screwKeys, setTitle } from './parts';
import { onBack } from './back';
defineProps<{ part: Row; screw: string }>();
const emit = defineEmits<{ close: []; edit: [] }>();
onBack(() => {
  emit('close');
  return true;
});
</script>
<template>
  <div
    class="overlay"
    role="dialog"
    aria-modal="true"
    :aria-label="setTitle(part)"
  >
    <div class="sheet">
      <div class="line">
        <h2>{{ setTitle(part) }}</h2>
        <button type="button" aria-label="Schließen" @click="emit('close')">
          <X />
        </button>
      </div>
      <p>
        {{ part.name }} · {{ fmt(part.stock) }} {{ part.unit }} auf Lager<br />
        {{ recommendation(part.id) }}
        <template v-if="part.cars.length"
          ><br />{{
            part.cars.map((id: string) => name('cars', id)).join(', ')
          }}</template
        >
      </p>
      <h3>Enthalten ({{ part.contents.length }})</h3>
      <div class="list">
        <div
          v-for="(x, i) in part.contents"
          :key="i"
          class="row"
          :class="{ chosen: screwKeys(x).includes(screw) }"
        >
          <b>{{ x.qty ? fmt(x.qty) + ' ×' : '? ×' }}</b><span
            ><strong>{{ [x.name, x.size].filter(Boolean).join(' ') }}</strong
            ><small v-if="x.oem">{{ x.oem }}</small></span
          >
        </div>
      </div>
      <div class="line">
        <button type="button" @click="emit('close')">Schließen</button
        ><button type="button" class="primary" @click="emit('edit')">
          Artikel öffnen
        </button>
      </div>
    </div>
  </div>
</template>
<style scoped>
.sheet > .list {
  overflow: hidden;
}
</style>
