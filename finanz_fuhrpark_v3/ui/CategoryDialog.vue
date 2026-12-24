<script setup lang="ts">
import { ref, computed, nextTick } from 'vue';
import { PlusCircle, X, ChevronLeft, ChevronRight } from '@lucide/vue';
import { busy, call, load, message, run, catKey, type Row } from './model';
import { onBack } from './back';
const props = defineProps<{
  parent: string;
  items: Row[];
  counts: Map<string, number>;
}>();
const emit = defineEmits<{ close: [] }>();
const parent = ref(props.parent),
  page = ref(0),
  limit = 8;
let serial = 0;
function draft(c?: Row) {
  return {
    key: ++serial,
    id: c?.id || '',
    name: c?.name || '',
    approved: c ? !!c.approved : true,
  };
}
const items = ref(props.items.length ? props.items.map(draft) : [draft()]);
const pages = computed(() =>
  Math.max(1, Math.ceil(items.value.length / limit)),
);
const shown = computed(() =>
  items.value.slice(page.value * limit, (page.value + 1) * limit),
);
const removed = computed(() =>
  props.items.filter((c) => !items.value.some((v) => v.id === c.id)),
);
const original = JSON.stringify(items.value);
function cancel() {
  if (
    !busy.value &&
    ((original === JSON.stringify(items.value) &&
      parent.value === props.parent) ||
      confirm('Änderungen verwerfen?'))
  )
    emit('close');
}
onBack(() => {
  cancel();
  return true;
});
async function add() {
  const v = draft();
  items.value.push(v);
  page.value = pages.value - 1;
  await nextTick();
  document.getElementById('child-' + v.key)?.focus();
}
function drop(key: number) {
  items.value = items.value.filter((v) => v.key !== key);
  page.value = Math.min(page.value, pages.value - 1);
}
function submit() {
  run(async () => {
    if (!parent.value.trim()) throw Error('Hauptkategorie angeben.');
    const seen = new Set<string>();
    for (const [i, v] of items.value.entries()) {
      const key = catKey(v.name);
      if (!key || seen.has(key)) {
        page.value = Math.floor(i / limit);
        await nextTick();
        document.getElementById('child-' + v.key)?.focus();
        throw Error(
          key
            ? 'Unterkategorie doppelt vorhanden.'
            : 'Unterkategorie eingeben oder leere Zeile löschen.',
        );
      }
      seen.add(key);
    }
    if (!items.value.length && !props.items.length)
      throw Error('Unterkategorie hinzufügen.');
    if (
      removed.value.length &&
      !confirm(
        items.value.length
          ? removed.value.length + ' Unterkategorien endgültig löschen?'
          : 'Hauptkategorie mit allen Unterkategorien löschen?',
      )
    )
      return;
    await call('category-save', {
      original: props.parent,
      parent: parent.value,
      items: items.value,
      deleted: removed.value.map((c) => c.id),
      versions: Object.fromEntries(props.items.map((c) => [c.id, c.rev])),
    });
    await load(['categories']);
    message.value = 'Kategorien gespeichert';
    emit('close');
  });
}
</script>
<template>
  <div
    class="overlay"
    role="dialog"
    aria-modal="true"
    aria-labelledby="category-title"
  >
    <form
      class="sheet cat-dialog"
      @submit.prevent="submit"
      @keydown.esc.prevent="cancel"
    >
      <div class="line">
        <h2 id="category-title">
          {{ props.parent ? 'Kategorie bearbeiten' : 'Kategorie hinzufügen' }}
        </h2>
        <button type="button" aria-label="Schließen" @click="cancel">
          <X />
        </button>
      </div>
      <label
        >Hauptkategorie<input
          v-model="parent"
          maxlength="2000"
          placeholder="z. B. Fahrzeug"
          required
      /></label>
      <button type="button" class="primary add" @click="add">
        <PlusCircle />Unterkategorie hinzufügen
      </button>
      <small
        >Häkchen gibt den Eintrag frei. Bei Buchungen bleibt die Zuordnung auch
        nach dem Umbenennen erhalten.</small
      >
      <div class="options">
        <div v-for="(v, i) in shown" :key="v.key">
          <div class="option-row">
            <input
              type="checkbox"
              v-model="v.approved"
              :aria-label="'Freigabe ' + (v.name || i + 1)"
            />
            <input
              type="text"
              :id="'child-' + v.key"
              :aria-label="'Unterkategorie ' + (page * limit + i + 1)"
              placeholder="Unterkategorie"
              maxlength="2000"
              v-model="v.name"
            />
            <button
              type="button"
              :disabled="!!counts.get(v.id)"
              @click="drop(v.key)"
            >
              Löschen
            </button>
          </div>
          <small v-if="counts.get(v.id)"
            >{{ counts.get(v.id) }} Buchung(en) · Zum Sperren Häkchen
            entfernen</small
          >
        </div>
      </div>
      <div class="pager" v-if="pages > 1">
        <button
          type="button"
          aria-label="Vorherige Seite"
          :disabled="!page"
          @click="page--"
        >
          <ChevronLeft /></button
        >{{ page + 1 }} / {{ pages
        }}<button
          type="button"
          aria-label="Nächste Seite"
          :disabled="page + 1 >= pages"
          @click="page++"
        >
          <ChevronRight />
        </button>
      </div>
      <div class="line">
        <button type="button" :disabled="busy" @click="cancel">Abbrechen</button
        ><button class="primary" :disabled="busy">Speichern</button>
      </div>
    </form>
  </div>
</template>
<style scoped>
.cat-dialog {
  gap: 12px;
  grid-template-columns: minmax(0, 1fr);
  padding: 16px;
}
.cat-dialog h2 {
  font-size: 1.15rem;
  margin: 0;
}
.add {
  justify-self: start;
}
.options {
  display: grid;
  gap: 8px;
  grid-template-columns: minmax(0, 1fr);
}
.option-row {
  display: grid;
  grid-template-columns: 30px minmax(0, 1fr) auto;
  align-items: center;
}
.option-row input[type='text'] {
  min-width: 0;
  margin: 0;
  border-radius: 8px 0 0 8px;
  padding: 8px;
}
.option-row button {
  border-radius: 0 8px 8px 0;
  color: #ac2939;
  border-color: #cc6872;
  padding: 8px;
}
.options small {
  margin: 3px 0 0 30px;
  font-size: 0.73rem;
}
.pager {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 10px;
}
.cat-dialog > .line:last-child {
  justify-content: flex-end;
  bottom: -16px;
}
</style>
