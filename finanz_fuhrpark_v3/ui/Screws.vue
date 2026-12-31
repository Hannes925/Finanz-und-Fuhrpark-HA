<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { ChevronRight } from '@lucide/vue';
import { cheapest, euro, fmt, type Row } from './model';
import { screwsIn, setTitle, type Screw } from './parts';
const props = defineProps<{ sets: Row[]; query: string; number: string }>();
const emit = defineEmits<{ open: [set: Row, screw: Screw] }>();
const limit = ref(30);
const screws = computed(() => screwsIn(props.sets, props.query, props.number));
watch(screws, () => (limit.value = 30));
function about(p: Row, qty: number) {
  const offer = cheapest.value.get(p.id);
  return [
    qty ? fmt(qty) + ' Stück im Set' : 'Stückzahl offen',
    fmt(p.stock) + ' ' + p.unit + ' auf Lager',
    offer ? 'ab ' + euro(offer.price) + ' bei ' + offer.dealer : '',
  ]
    .filter(Boolean)
    .join(' · ');
}
</script>
<template>
  <section v-if="screws.length" class="stack screws">
    <h2>Schrauben in Sets ({{ screws.length }})</h2>
    <div v-for="x in screws.slice(0, limit)" :key="x.key" class="list">
      <p>
        <strong>{{ x.title }}</strong><small v-if="x.oem">{{ x.oem }}</small>
      </p>
      <button
        v-for="s in x.sets"
        :key="s.part.id"
        class="row"
        @click="emit('open', s.part, x)"
      >
        <span
          ><b>{{ setTitle(s.part) }}</b
          ><small>{{ about(s.part, s.qty) }}</small></span
        ><ChevronRight />
      </button>
    </div>
    <button v-if="screws.length > limit" @click="limit += 60">
      Weitere Schrauben anzeigen
    </button>
  </section>
</template>
<style scoped>
.screws .list p {
  padding: 12px 18px;
  color: inherit;
  background: #f1f6f6;
}
.screws .row {
  padding: 11px 18px;
}
</style>
