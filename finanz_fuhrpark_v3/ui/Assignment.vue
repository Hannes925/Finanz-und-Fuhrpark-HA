<script setup lang="ts">
import { ref, computed } from 'vue';
import CategoryFields from './CategoryFields.vue';
import {
  type Row,
  byCategory,
  call,
  run,
  load,
  busy,
  error,
  message,
  date,
  euro,
  name,
  catKey,
} from './model';
import { onBack } from './back';
const props = defineProps<{ rows: Row[] }>();
const emit = defineEmits<{ close: []; create: [] }>();
const order = props.rows.map((x) => x.id);
const cursor = ref(0),
  category = ref(''),
  same = ref(false),
  saved = ref(0);
const available = computed(() => new Map(props.rows.map((x) => [x.id, x])));
const current = computed(() => available.value.get(order[cursor.value]));
const identical = computed(() =>
  current.value
    ? props.rows.filter((x) => catKey(x.name) === catKey(current.value!.name))
    : [],
);
function close() {
  if (!busy.value) emit('close');
}
onBack(() => {
  close();
  return true;
});
function move(dir: number) {
  let i = cursor.value + dir;
  while (i >= 0 && i < order.length && !available.value.has(order[i])) i += dir;
  cursor.value = i;
  category.value = '';
  same.value = false;
}
function assign() {
  run(async () => {
    if (!current.value || !byCategory.value.has(category.value)) return;
    const targets = same.value ? identical.value : [current.value];
    if (
      (targets.length > 1 ||
        catKey(name('categories', category.value)) === 'sparen / sparen') &&
      !confirm(
        targets.length +
          ' Buchung(en) „' +
          name('categories', category.value) +
          '“ zuordnen?',
      )
    )
      return;
    await call('bulk', {
      category: category.value,
      changes: targets.map((t) => ({ id: t.id, rev: t.rev })),
    });
    saved.value += targets.length;
    await load(['tx']);
    move(1);
  });
}
function finish() {
  message.value = saved.value + ' zugeordnet · ' + props.rows.length + ' offen';
  close();
}
</script>
<template>
  <div
    class="overlay"
    role="dialog"
    aria-modal="true"
    aria-label="Buchungen zuordnen"
  >
    <form class="sheet" @submit.prevent="assign">
      <div class="line">
        <strong>Buchungen zuordnen</strong
        ><button type="button" :disabled="busy" @click="close">
          Schließen
        </button>
      </div>
      <small
        >{{ saved }} gespeichert · {{ rows.length }} offen in dieser
        Auswahl</small
      >
      <template v-if="current">
        <div class="line">
          <b>{{ date(current.date) }}</b
          ><b>{{ euro(current.amount) }}</b>
        </div>
        <strong>{{ current.name }}</strong>
        <div class="purpose">{{ current.note || 'Kein Verwendungszweck' }}</div>
        <small v-if="current.importMain || current.importSub"
          >Datei · {{ current.importMain || '–' }} /
          {{ current.importSub || '–' }}</small
        >
        <CategoryFields :key="current.id" required v-model="category" />
        <button type="button" @click="emit('create')" :disabled="busy">
          Kategorie anlegen
        </button>
        <label class="check" v-if="identical.length > 1"
          ><input type="checkbox" v-model="same" />Alle
          {{ identical.length }} offenen Treffer mit gleichem Buchungstext
          zuordnen</label
        >
        <small v-if="error">{{ error }}</small>
        <button class="primary" :disabled="busy || !category">
          Speichern und weiter
        </button>
        <button type="button" @click="move(1)" :disabled="busy">
          Überspringen
        </button>
      </template>
      <template v-else>
        <b>{{
          rows.length ? 'Auswahl durchgesehen' : 'Alle Treffer zugeordnet'
        }}</b>
        <button
          v-if="rows.length"
          type="button"
          @click="
            cursor = -1;
            move(1);
          "
        >
          Übersprungene prüfen
        </button>
        <button class="primary" type="button" @click="finish">Fertig</button>
      </template>
    </form>
  </div>
</template>
