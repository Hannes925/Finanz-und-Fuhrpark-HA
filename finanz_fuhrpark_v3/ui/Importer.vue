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
const props = defineProps<{ kind: string; accountId?: string }>();
const emit = defineEmits<{ imported: [] }>();
const target = ref(
  props.kind === 'tx'
    ? props.accountId || records.accounts[0]?.id
    : selected.value,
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
    if (
      !file.value ||
      (!['parts', 'orders'].includes(props.kind) && !target.value)
    )
      throw Error('Ziel und Datei auswählen.');
    if (props.kind === 'orders') {
      const input = { kind: 'orders', file: await fileData(file.value) };
      const summary = (r: any) =>
        r.added +
        (r.added === 1 ? ' Bestellung · ' : ' Bestellungen · ') +
        r.positions +
        (r.positions === 1 ? ' Position · ' : ' Positionen · ') +
        r.created +
        (r.created === 1 ? ' neuer Artikel · ' : ' neue Artikel · ') +
        r.foreign +
        (r.foreign === 1 ? ' Fremdposition · ' : ' Fremdpositionen · ') +
        r.skipped +
        (r.skipped === 1
          ? ' bereits vorhandene Bestellung'
          : ' bereits vorhandene Bestellungen');
      const preview = await call('import', { ...input, preview: true });
      if (!preview.added) {
        message.value = summary(preview);
        return;
      }
      if (
        !confirm(
          summary(preview) +
            '\n\nBestellungen übernehmen und Lagerbestand erhöhen?',
        )
      )
        return;
      const result = await call('import', input);
      await load(['parts', 'orders']);
      message.value = summary(result);
      return;
    }
    if (
      !confirm(
        props.kind === 'tx'
          ? 'Buchungen in „' +
              records.accounts.find((a) => a.id === target.value)?.name +
              '“ importieren? Vorher sichern. Ohne Bank-ID können Buchungen doppelt importiert werden.'
          : 'Datei übernehmen? Vorher eine Sicherung erstellen.',
      )
    )
      return;
    const r = await call('import', {
      kind: props.kind,
      file: await fileData(file.value),
      target: target.value,
    });
    await load(props.kind === 'tx' ? ['categories', 'tx'] : [props.kind]);
    emit('imported');
    message.value = r.added + ' übernommen, ' + r.skipped + ' übersprungen';
  });
}
</script>
<template>
  <component :is="accountId ? 'section' : 'details'" class="card">
    <summary v-if="!accountId">Import und Vorlagen</summary>
    <h3 v-else>
      Import für {{ records.accounts.find((a) => a.id === accountId)?.name }}
    </h3>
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
      <label v-if="kind === 'fuel' || (kind === 'tx' && !accountId)"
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
      <p v-if="kind === 'orders'">
        Eine Zeile pro Position. Lieferant, Bestellnummer und Datum in jeder
        Zeile wiederholen. Versand und Rabatt zählen einmal pro Bestellung.
      </p>
      <p v-if="kind === 'orders'">
        Für Lagerartikel die OEM-Nummer oder Hersteller und Artikelnummer
        angeben. Neue Artikel brauchen zusätzlich eine Bezeichnung. Fahrzeug für
        Lagerware leer lassen. „Für wen“ ist nur für Mitbestellungen ohne
        Lagerzugang. Vorhandene Bestellungen werden übersprungen.
      </p>
      <input
        aria-label="Importdatei"
        type="file"
        accept=".xlsx,.csv"
        @change="file = ($event.target as HTMLInputElement).files?.[0]"
      />
      <button :disabled="busy || !file" @click="apply">
        {{ kind === 'orders' ? 'Vorschau prüfen' : 'Importieren' }}
      </button>
    </div>
  </component>
</template>
