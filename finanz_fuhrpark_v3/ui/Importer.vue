<script setup lang="ts">
import { ref } from 'vue';
import {
  call,
  fileData,
  download,
  load,
  run,
  message,
  busy,
  records,
  selected,
} from './model';
const props = defineProps<{ kind: string }>();
const target = ref(
  props.kind === 'tx' ? records.accounts[0]?.id : selected.value,
);
const file = ref<File>();
function template(format: string) {
  run(async () =>
    download(
      await call('template', { kind: props.kind, format }),
      'Vorlage-' + props.kind + '.' + format,
    ),
  );
}
function apply() {
  run(async () => {
    if (!file.value || (props.kind !== 'parts' && !target.value))
      throw Error('Ziel und Datei auswählen.');
    if (
      !confirm(
        'Datei übernehmen? Vorher eine Sicherung erstellen. Buchungen ohne Bank-ID können doppelt importiert werden.',
      )
    )
      return;
    const r = await call('import', {
      kind: props.kind,
      file: await fileData(file.value),
      target: target.value,
    });
    await load(props.kind === 'tx' ? ['categories', 'tx'] : [props.kind]);
    message.value = r.added + ' übernommen, ' + r.skipped + ' übersprungen';
  });
}
</script>
<template>
  <details class="card">
    <summary>Import und Vorlagen</summary>
    <div class="stack">
      <div class="bar">
        <button @click="template('csv')">CSV-Vorlage</button
        ><button @click="template('xlsx')">Excel-Vorlage</button>
      </div>
      <p v-if="kind === 'tx'">
        Betrag mit Vorzeichen verwenden. Anfangssaldo und Startdatum bleiben
        unverändert. Buchungen vor dem Startdatum zählen nicht zum Saldo.
      </p>
      <p v-if="kind === 'parts'">
        Fahrzeugnamen mit Semikolon trennen. Bestehende OEM-Nummern werden
        übersprungen. Stücklisten werden als Text übernommen.
      </p>
      <label v-if="kind !== 'parts'"
        >{{ kind === 'fuel' ? 'Fahrzeug' : 'Zielkonto'
        }}<select v-model="target">
          <option
            v-for="x in kind === 'tx' ? records.accounts : records.cars"
            :value="x.id"
          >
            {{ x.name }}
          </option>
        </select></label
      >
      <input
        aria-label="Importdatei"
        type="file"
        accept=".xlsx,.csv"
        @change="file = ($event.target as HTMLInputElement).files?.[0]"
      />
      <button :disabled="busy || !file" @click="apply">Importieren</button>
    </div>
  </details>
</template>
