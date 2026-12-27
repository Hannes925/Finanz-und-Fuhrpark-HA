<script setup lang="ts">
import { ref, computed, watch } from 'vue';
import CategoryFields from './CategoryFields.vue';
import NewCategory from './NewCategory.vue';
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
  find,
  catKey,
  merchant,
  orderNumber,
  suggestion,
} from './model';
import { onBack } from './back';
const props = defineProps<{ rows: Row[] }>();
const emit = defineEmits<{ close: [] }>();
const order = props.rows.map((x) => x.id);
const cursor = ref(0),
  category = ref(''),
  main = ref(''),
  same = ref(false),
  rule = ref(false),
  ruleText = ref(''),
  creating = ref(false),
  note = ref('');
type Step = {
  cursor: number;
  ids: string[];
  rule?: Row;
  note?: { id: string; text: string };
};
const steps = ref<Step[]>([]);
const saved = computed(() =>
  steps.value.reduce((n, step) => n + step.ids.length, 0),
);
const available = computed(() => new Map(props.rows.map((x) => [x.id, x])));
const current = computed(() => available.value.get(order[cursor.value]));
const similar = computed(() => {
  if (!current.value) return [];
  const key = merchant(current.value),
    sign = Math.sign(current.value.amount);
  return props.rows.filter(
    (x) => Math.sign(x.amount) === sign && merchant(x) === key,
  );
});
const hint = computed(() => current.value && suggestion(current.value));
// The text a rule looks for has to occur literally in the booking.
function literal(t: Row) {
  const words = t.name.trim().split(/\s+/);
  const end = words.findIndex((w: string, i: number) => i > 0 && /\d/.test(w));
  return words.slice(0, end < 0 ? 4 : Math.min(end, 4)).join(' ');
}
watch(
  () => current.value?.id,
  () => {
    category.value = hint.value?.category || '';
    if (!category.value) main.value = '';
    note.value = current.value?.note || '';
    same.value = rule.value = creating.value = false;
    ruleText.value = current.value ? literal(current.value) : '';
  },
  { immediate: true },
);
function close() {
  if (!busy.value) emit('close');
}
onBack(() => {
  if (creating.value) creating.value = false;
  else close();
  return true;
});
function seek(from: number, dir: number) {
  let i = from;
  while (i >= 0 && i < order.length && !available.value.has(order[i])) i += dir;
  return i;
}
const previous = computed(() => seek(cursor.value - 1, -1));
function move() {
  cursor.value = seek(cursor.value + 1, 1);
}
function assign() {
  run(async () => {
    if (!current.value || !byCategory.value.has(category.value)) return;
    const targets = same.value ? similar.value : [current.value];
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
    const step: Step = { cursor: cursor.value, ids: targets.map((t) => t.id) };
    const changes = targets.map((t) => ({ id: t.id, rev: t.rev }));
    if (note.value !== current.value.note) {
      const { id, note: text } = current.value;
      step.note = { id, text };
      const value = { ...current.value, note: note.value };
      // Saving the category too keeps the first booking and its note together.
      await call('save', {
        kind: 'tx',
        value: { ...value, category: category.value },
      });
      changes.splice(
        changes.findIndex((t) => t.id === id),
        1,
      );
    }
    if (changes.length)
      await call('bulk', { category: category.value, changes });
    steps.value.push(step);
    let problem = '';
    if (rule.value) {
      try {
        const r = await call('rule', {
          value: { name: ruleText.value, category: category.value },
        });
        step.rule = r.rule;
        step.ids.push(...r.changed);
        steps.value = [...steps.value];
      } catch (e) {
        problem =
          'Zugeordnet, aber die Regel wurde nicht angelegt: ' +
          (e as Error).message;
      }
    }
    await load(['tx', 'rules']);
    move();
    if (problem) throw Error(problem);
  });
}
function undo() {
  run(async () => {
    const step = steps.value.at(-1);
    if (!step) return;
    const changes = step.ids
      .map((id) => find('tx', id))
      .filter((t) => t?.category)
      .map((t) => ({ id: t!.id, rev: t!.rev }));
    if (changes.length)
      await call('unassign', { changes, note: step.note });
    if (step.rule)
      await call('delete', { kind: 'rules', value: step.rule }).catch(() => {});
    steps.value = steps.value.slice(0, -1);
    await load(['tx', 'rules']);
    cursor.value = step.cursor;
    message.value = changes.length + ' Zuordnung(en) zurückgenommen';
  });
}
async function copy() {
  const text = orderNumber(current.value!);
  try {
    await navigator.clipboard.writeText(text);
    message.value = 'Bestellnummer kopiert';
  } catch {
    error.value = 'Kopieren nicht möglich. Bitte die Nummer markieren.';
  }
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
        <div v-if="orderNumber(current)" class="line">
          <span>Bestellnummer {{ orderNumber(current) }}</span
          ><button type="button" @click="copy">Kopieren</button>
        </div>
        <label
          >Verwendungszweck<textarea
            v-model="note"
            rows="3"
            maxlength="32767"
            placeholder="Zum Beispiel, was du gekauft hast"
          ></textarea>
        </label>
        <small v-if="current.importMain || current.importSub"
          >Datei · {{ current.importMain || '–' }} /
          {{ current.importSub || '–' }}</small
        >
        <small v-if="hint"
          >Vorschlag aus
          {{
            hint.count
              ? hint.count +
                (hint.count === 1 ? ' früheren Buchung' : ' früheren Buchungen')
              : 'der Datei'
          }}
          ·
          {{ name('categories', hint.category) }}</small
        >
        <CategoryFields
          v-if="!creating"
          :key="current.id"
          required
          v-model="category"
          v-model:main="main"
        />
        <button
          v-if="!creating"
          type="button"
          @click="creating = true"
          :disabled="busy"
        >
          Neue Kategorie anlegen
        </button>
        <NewCategory
          v-else
          :parent="main"
          :proposal="current"
          @close="creating = false"
          @created="
            category = $event;
            creating = false;
          "
        />
        <label class="check" v-if="similar.length > 1"
          ><input type="checkbox" v-model="same" />Alle
          {{ similar.length }} ähnlichen offenen Buchungen zuordnen</label
        >
        <details v-if="similar.length > 1 && same">
          <summary>Ähnliche Buchungen anzeigen</summary>
          <small v-for="t in similar" :key="t.id" class="purpose"
            >{{ date(t.date) }} · {{ euro(t.amount) }} · {{ t.name }}</small
          >
        </details>
        <label class="check"
          ><input type="checkbox" v-model="rule" />Künftig automatisch
          zuordnen</label
        >
        <label v-if="rule"
          >Wenn der Text vorkommt<input
            v-model="ruleText"
            required
            minlength="2"
            maxlength="200"
          /><small
            >Gilt auch für alle bereits offenen Buchungen mit diesem
            Text.</small
          ></label
        >
        <small v-if="error">{{ error }}</small>
        <button class="primary" :disabled="busy || !category || creating">
          Speichern und weiter
        </button>
        <div class="line">
          <button
            type="button"
            @click="cursor = previous"
            :disabled="busy || previous < 0"
          >
            Zurück
          </button>
          <button type="button" @click="move" :disabled="busy">
            Überspringen
          </button>
        </div>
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
            move();
          "
        >
          Übersprungene prüfen
        </button>
        <button class="primary" type="button" @click="finish">Fertig</button>
      </template>
      <button v-if="steps.length" type="button" :disabled="busy" @click="undo">
        Letzte Zuordnung rückgängig
      </button>
    </form>
  </div>
</template>
