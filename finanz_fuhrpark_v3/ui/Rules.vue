<script setup lang="ts">
import { computed, ref } from 'vue';
import CategoryFields from './CategoryFields.vue';
import { onBack } from './back';
import {
  records,
  call,
  load,
  run,
  busy,
  message,
  name,
  completeCategories,
  type Row,
} from './model';
const draft = ref<Row>();
const list = computed(() =>
  [...records.rules].sort((a, b) => a.name.localeCompare(b.name, 'de')),
);
onBack(() => {
  if (!draft.value) return false;
  if (!busy.value) draft.value = undefined;
  return true;
});
function submit() {
  run(async () => {
    const { id, rev, name, category } = draft.value!;
    const r = await call('rule', { value: { id, rev, name, category } });
    await load(['rules', 'tx']);
    draft.value = undefined;
    message.value =
      'Regel gespeichert · ' + r.changed.length + ' Buchungen zugeordnet';
  });
}
function drop() {
  if (!confirm('Regel löschen? Zugeordnete Buchungen bleiben unverändert.'))
    return;
  run(async () => {
    await call('delete', { kind: 'rules', value: draft.value });
    await load(['rules']);
    draft.value = undefined;
  });
}
</script>
<template>
  <div class="stack">
    <h1>Zuordnungsregeln</h1>
    <p>
      Kommt der Text im Buchungstext oder Verwendungszweck vor, erhält die
      Buchung beim Import die gewählte Kategorie. Kategorien aus der Datei haben
      Vorrang. Bei mehreren Regeln zählt der längste Text.
    </p>
    <button
      v-if="!draft"
      class="primary"
      @click="draft = { name: '', category: '' }"
    >
      Regel hinzufügen
    </button>
    <form v-else class="card stack" @submit.prevent="submit">
      <label
        >Text enthält<input
          v-model="draft.name"
          required
          minlength="2"
          maxlength="200"
          placeholder="z. B. HOFER"
      /></label>
      <CategoryFields v-model="draft.category" required />
      <small
        >Beim Speichern werden auch vorhandene offene Buchungen aller Konten
        zugeordnet.</small
      >
      <div class="line">
        <button
          v-if="draft.id"
          type="button"
          class="negative"
          :disabled="busy"
          @click="drop"
        >
          Löschen
        </button>
        <button type="button" :disabled="busy" @click="draft = undefined">
          Abbrechen
        </button>
        <button class="primary" :disabled="busy || !draft.category">
          Speichern
        </button>
      </div>
    </form>
    <div class="list">
      <button
        v-for="r in list"
        :key="r.id"
        class="row"
        @click="draft = { ...r }"
      >
        <span
          ><strong>{{ r.name }}</strong
          ><small
            >{{ name('categories', r.category)
            }}{{
              completeCategories.get(r.category)?.approved
                ? ''
                : ' · gesperrt, Regel ruht'
            }}</small
          ></span
        >
      </button>
      <p v-if="!list.length">
        Noch keine Regeln. Du kannst sie auch beim Zuordnen anlegen.
      </p>
    </div>
  </div>
</template>
