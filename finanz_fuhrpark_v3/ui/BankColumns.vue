<script setup lang="ts">
import { ref, watch, computed } from 'vue';
import { call, fileData, busy, type Row } from './model';
const props = defineProps<{
  file: File;
  target: string;
  repair: boolean;
  fill: boolean;
}>();
const config = defineModel<Row | null>({ required: true });
const labels: Record<string, string> = {
  date: 'Datum',
  name: 'Buchungstext',
  amount: 'Betrag mit Vorzeichen',
  note: 'Verwendungszweck',
  main: 'Hauptkategorie',
  sub: 'Unterkategorie',
  id: 'Bank-ID',
  debit: 'Soll (Ausgang)',
  credit: 'Haben (Eingang)',
  payee: 'Empfänger',
  payer: 'Auftraggeber',
  memo: 'Notiz',
  details: 'Belegdaten',
  currency: 'Währung',
};
// Undefined lets the server find the header row.
const headerRow = ref<number>(),
  manual = ref<number>(),
  refresh = ref(0);
function choose(row: number) {
  manual.value = row;
  refresh.value++;
}
const fields = ref<Record<string, number>>({}),
  remember = ref(false);
const source = ref<Row>(),
  issue = ref(''),
  reading = ref(false),
  expanded = ref(false);
const split = computed(
  () => fields.value.debit >= 0 || fields.value.credit >= 0,
);
const required = computed(() => [
  'date',
  'name',
  ...(split.value ? [] : ['amount']),
  ...(props.repair ? ['note'] : []),
  ...(props.fill ? ['main', 'sub'] : []),
]);
const assigned = computed(() =>
  Object.fromEntries(Object.entries(fields.value).filter(([, n]) => n >= 0)),
);
const problem = computed(() => {
  const indices = Object.values(assigned.value);
  if (required.value.some((k) => assigned.value[k] === undefined))
    return 'Bitte alle Pflichtfelder (*) auswählen.';
  if (split.value && fields.value.amount >= 0)
    return 'Entweder „Betrag mit Vorzeichen“ oder Soll und Haben auswählen.';
  if (indices.length !== new Set(indices).size)
    return 'Jede Spalte darf nur einmal verwendet werden.';
  return '';
});
let task = 0;
watch(
  [() => props.file, () => props.target],
  () => (manual.value = undefined),
  {
    flush: 'sync',
  },
);
watch(
  [
    () => props.file,
    () => props.target,
    refresh,
    () => props.fill,
    () => props.repair,
  ],
  async (_, __, onCleanup) => {
    let valid = true;
    onCleanup(() => {
      valid = false;
    });
    const id = ++task;
    config.value = null;
    source.value = undefined;
    issue.value = '';
    reading.value = true;
    try {
      if (
        manual.value !== undefined &&
        (!Number.isInteger(manual.value) ||
          manual.value < 0 ||
          manual.value > 100)
      )
        throw Error('Kopfzeile zwischen 1 und 100 angeben.');
      const result = await call('import', {
        kind: 'tx',
        target: props.target,
        file: await fileData(props.file),
        inspect: true,
        headerRow: manual.value,
      });
      if (!valid || id !== task) return;
      headerRow.value = result.headerRow;
      fields.value = Object.fromEntries(
        Object.keys(labels).map((k) => [k, result.fields[k] ?? -1]),
      );
      remember.value = result.reused;
      source.value = result;
      expanded.value =
        !!problem.value ||
        (!result.reused &&
          !result.bank &&
          ((!result.fields.main && result.fields.main !== 0) ||
            result.header.length > 10));
    } catch (e) {
      if (valid) issue.value = (e as Error).message;
    } finally {
      if (valid) reading.value = false;
    }
  },
  { immediate: true },
);
watch(
  [source, assigned, remember, problem],
  () => {
    config.value =
      source.value && !problem.value
        ? {
            header: source.value.header,
            headerRow: headerRow.value,
            columns: assigned.value,
            remember: remember.value,
          }
        : null;
  },
  { immediate: true },
);
</script>
<template>
  <div class="stack mapping">
    <b v-if="source?.bank">Export der {{ source.bank }} erkannt</b>
    <label v-if="headerRow !== 0"
      >Kopfzeile<input
        type="number"
        min="1"
        max="100"
        :value="headerRow"
        @change="choose(($event.target as HTMLInputElement).valueAsNumber)"
        :disabled="busy"
    /></label>
    <label class="check"
      ><input
        type="checkbox"
        :checked="headerRow === 0"
        @change="choose(($event.target as HTMLInputElement).checked ? 0 : 1)"
        :disabled="busy"
      />Datei hat keine Kopfzeile</label
    >
    <small v-if="reading">Spalten werden gelesen …</small>
    <p v-if="issue">{{ issue }}</p>
    <details v-if="source" :open="expanded">
      <summary>Spalten zuordnen · {{ source.header.length }} Spalten</summary>
      <small
        >{{
          source.reused
            ? 'Gespeicherte Zuordnung für dieses Konto geladen.'
            : 'Bitte Vorschläge und erste Datenzeile prüfen.'
        }}
        * Pflichtfeld. Alle übrigen Spalten werden ignoriert.</small
      >
      <div class="grid">
        <label v-for="(label, k) in labels" :key="k"
          >{{ label }}{{ required.includes(k) ? ' *' : '' }}
          <select :aria-label="label" :disabled="busy" v-model="fields[k]">
            <option :value="-1">
              {{ required.includes(k) ? 'Bitte wählen' : 'Nicht übernehmen' }}
            </option>
            <option v-for="(h, i) in source.header" :key="i" :value="Number(i)">
              {{ Number(i) + 1 }} · {{ h || 'Ohne Titel' }}
            </option>
          </select>
          <small v-if="fields[k] >= 0">{{
            source.example[fields[k]] || 'Erste Zeile leer'
          }}</small>
        </label>
      </div>
      <label class="check"
        ><input
          type="checkbox"
          v-model="remember"
          :disabled="busy"
        />Spaltennamen für dieses Konto merken</label
      >
    </details>
    <small v-if="source && problem">{{ problem }}</small>
    <small v-else-if="source && fields.main < 0"
      >Die Datei enthält keine Kategorien. Regeln werden angewendet, der Rest
      bleibt zum Zuordnen offen.</small
    >
    <small v-else-if="source"
      >Kategorien aus {{ source.header[fields.main] || '–' }} /
      {{ source.header[fields.sub] || '–' }}</small
    >
  </div>
</template>
<style scoped>
.mapping {
  border: 1px solid var(--edge);
  padding: 12px;
  border-radius: 12px;
  gap: 10px;
  overflow-wrap: anywhere;
}
.mapping small {
  white-space: pre-wrap;
  display: block;
  font-weight: 400;
}
.mapping details > * + * {
  margin-top: 12px;
}
.mapping summary {
  cursor: pointer;
  font-weight: 650;
}
@media (max-width: 540px) {
  .mapping .grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
