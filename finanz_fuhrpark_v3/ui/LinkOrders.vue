<script setup lang="ts">
import { computed, ref } from 'vue';
import {
  records,
  name,
  date,
  fmt,
  euro,
  call,
  load,
  run,
  busy,
  type Row,
} from './model';
import { choices, plain } from './parts';
const props = defineProps<{ part: Row; clean: () => boolean }>();
const emit = defineEmits<{ linked: [text: string] }>();
const query = ref(''),
  chosen = ref<string[]>([]);
const all = computed(() =>
  records.orders
    .flatMap((o) =>
      o.items.map((x: Row, index: number) => ({
        ...x,
        key: o.id + ':' + index,
        index,
        order: o,
        text: [
          o.name,
          o.invoice,
          x.maker,
          x.number,
          x.name || (x.part && name('parts', x.part)),
        ]
          .filter(Boolean)
          .join(' · '),
      })),
    )
    .filter((x: Row) => x.part !== props.part.id && !x.friend)
    .sort((a: Row, b: Row) => b.order.date.localeCompare(a.order.date)),
);
/** Without a search: lines with a number that is stored in this part. */
const own = new Set(
  choices(props.part)
    .map((a) => plain(a.number))
    .filter(Boolean),
);
const found = computed(() => {
  const words = query.value.toLowerCase().split(/\s+/).filter(Boolean);
  return all.value.filter(
    (x: Row) =>
      chosen.value.includes(x.key) ||
      (words.length
        ? words.every((w) => x.text.toLowerCase().includes(w)) ||
          (plain(query.value).length > 2 &&
            plain(x.maker + x.number).includes(plain(query.value)))
        : own.has(plain(x.number))),
  );
});
function link() {
  run(async () => {
    if (!props.clean())
      throw Error('Bitte zuerst die Änderungen speichern oder verwerfen.');
    const lines = all.value.filter((x: Row) => chosen.value.includes(x.key));
    await call('link-orders', {
      value: { id: props.part.id, rev: props.part.rev },
      lines: lines.map((x: Row) => ({
        id: x.order.id,
        rev: x.order.rev,
        index: x.index,
      })),
    });
    await load(['parts', 'orders']);
    emit(
      'linked',
      lines.length +
        (lines.length === 1 ? ' Einkauf verknüpft' : ' Einkäufe verknüpft'),
    );
  });
}
</script>
<template>
  <details>
    <summary>Vorhandene Bestellungen verknüpfen</summary>
    <p>
      Für einzelne Einkäufe. Der Lagerbestand wandert mit. Sollen alle Einkäufe
      eines anderen Artikels hierher, leg die beiden Artikel zusammen.
    </p>
    <input
      v-model="query"
      aria-label="Bestellungen zum Verknüpfen suchen"
      placeholder="Nummer, Bezeichnung oder Bestellnummer"
    />
    <div class="choices">
      <label v-for="x in found.slice(0, 40)" :key="x.key" class="check"
        ><input v-model="chosen" type="checkbox" :value="x.key" /><span
          >{{ x.text }}
          <small
            >{{ date(x.order.date) }} · {{ fmt(x.qty) }} × {{ euro(x.price)
            }}{{ x.order.used ? ' · schon verbaut' : '' }}</small
          >
          <small>{{
            x.part ? 'Bisher bei ' + name('parts', x.part) : 'Ohne Artikel'
          }}</small></span
        ></label
      >
      <small v-if="found.length > 40"
        >{{ found.length - 40 }} weitere. Bitte die Suche eingrenzen.</small
      >
      <small v-if="!found.length">{{
        query.trim()
          ? 'Keine passende Bestellung gefunden.'
          : 'Bitte einen Suchbegriff eingeben.'
      }}</small>
    </div>
    <button type="button" :disabled="busy || !chosen.length" @click="link">
      {{ chosen.length || '' }}
      {{ chosen.length === 1 ? 'Einkauf' : 'Einkäufe' }} verknüpfen
    </button>
  </details>
</template>
