<script setup lang="ts">
import { computed, ref } from 'vue';
import { records, title, fmt, call, load, run, busy, type Row } from './model';
import { choices, choicesLine, partMatches, plain, serviceKind } from './parts';
const props = defineProps<{ part: Row; clean: () => boolean }>();
const emit = defineEmits<{ merged: [text: string] }>();
const query = ref(''),
  chosen = ref<string[]>([]);
const kind = serviceKind(props.part);
const numbers = (p: Row) =>
  choices(p)
    .map((a) => plain(a.number))
    .filter(Boolean);
const own = new Set(numbers(props.part));
const found = computed(() =>
  records.parts.filter(
    (p) =>
      p.id !== props.part.id &&
      !p.screws.length &&
      (chosen.value.includes(p.id) ||
        (query.value.trim()
          ? partMatches(p, query.value)
          : (kind && serviceKind(p) === kind) ||
            numbers(p).some((n) => own.has(n)))),
  ),
);
function merge() {
  run(async () => {
    if (!props.clean())
      throw Error('Bitte zuerst die Änderungen speichern oder verwerfen.');
    const items = records.parts.filter((p) => chosen.value.includes(p.id));
    if (
      !confirm(
        items.map((p) => '• ' + title('parts', p)).join('\n') +
          '\n\nmit „' +
          title('parts', props.part) +
          '“ zusammenlegen? Hersteller, Nummern, Einkäufe, Fahrzeuge und Lagerbestand werden übernommen. Das lässt sich nicht rückgängig machen.',
      )
    )
      return;
    const ref = (p: Row) => ({ id: p.id, rev: p.rev });
    await call('merge-parts', {
      value: ref(props.part),
      items: items.map(ref),
    });
    await load(['parts', 'orders', 'service']);
    emit('merged', 'Artikel zusammengelegt');
  });
}
</script>
<template>
  <details>
    <summary>Mit anderem Artikel zusammenlegen</summary>
    <p>
      Für austauschbare Teile, von denen nur eines verbaut wird, etwa zwei
      Innenraumfilter verschiedener Hersteller.
    </p>
    <input
      v-model="query"
      aria-label="Artikel zum Zusammenlegen suchen"
      placeholder="Name, Hersteller oder Nummer"
    />
    <div class="choices">
      <label v-for="p in found.slice(0, 40)" :key="p.id" class="check"
        ><input v-model="chosen" type="checkbox" :value="p.id" /><span
          >{{ title('parts', p) }} · {{ fmt(p.stock) }} {{ p.unit
          }}<small v-if="choicesLine(p)">{{ choicesLine(p) }}</small></span
        ></label
      >
      <small v-if="found.length > 40"
        >{{ found.length - 40 }} weitere. Bitte die Suche eingrenzen.</small
      >
      <small v-if="!found.length">{{
        query.trim() || kind
          ? 'Kein passender Artikel gefunden.'
          : 'Bitte einen Suchbegriff eingeben.'
      }}</small>
    </div>
    <button type="button" :disabled="busy || !chosen.length" @click="merge">
      {{ chosen.length || '' }} Artikel hier zusammenlegen
    </button>
  </details>
</template>
