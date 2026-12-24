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
const repair = ref(false);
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
    const input = {
      kind: props.kind,
      file: await fileData(file.value),
      target: target.value,
      repair: repair.value,
    };
    if (props.kind === 'tx') {
      const preview = await call('import', { ...input, preview: true });
      const account = records.accounts.find((a) => a.id === target.value);
      const summary = [
        'Konto „' + account?.name + '“',
        'Hauptkategorie: ' +
          (preview.mapping.main || '–') +
          ' · Unterkategorie: ' +
          (preview.mapping.sub || '–') +
          ' · Verwendungszweck: ' +
          (preview.mapping.note || '–'),
        preview.ambiguous.length
          ? 'Mehrdeutige Treffer übersprungen (Zeilen ' +
            preview.ambiguous.slice(0, 20).join(', ') +
            (preview.ambiguous.length > 20 ? ' …' : '') +
            ')'
          : '',
        preview.paired.length
          ? 'Bereits als Umbuchung erfasst (Zeilen ' +
            preview.paired.slice(0, 20).join(', ') +
            ')'
          : '',
        preview.added +
          ' neue Buchungen · ' +
          preview.updated +
          ' Korrekturen · ' +
          preview.skipped +
          ' übersprungen',
        preview.created.length + ' neue Kategorien',
        preview.created.slice(0, 10).join(', ') +
          (preview.created.length > 10 ? ' …' : ''),
        preview.transfers
          ? preview.transfers +
            ' Gegenbuchungen auf ' +
            preview.destinations.join(', ')
          : '',
        repair.value
          ? 'Kategorie und Verwendungszweck vorhandener Treffer ersetzen? Vorher sichern.'
          : 'Jetzt importieren? Ohne Bank-ID kann ein erneuter Import Duplikate anlegen.',
      ];
      if (!confirm(summary.filter(Boolean).join('\n'))) return;
    } else if (!confirm('Datei übernehmen? Vorher eine Sicherung erstellen.'))
      return;
    const r = await call('import', input);
    await load(
      props.kind === 'tx' ? ['categories', 'accounts', 'tx'] : [props.kind],
    );
    emit('imported');
    message.value =
      (r.updated || r.added) +
      (repair.value ? ' korrigiert, ' : ' übernommen, ') +
      r.skipped +
      ' übersprungen';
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
      <template v-if="kind === 'tx'">
        <label
          >Importmodus<select v-model="repair">
            <option :value="false">Neue Buchungen importieren</option>
            <option :value="true">Bestehende Buchungen korrigieren</option>
          </select></label
        >
        <p v-if="repair">
          Originaldatei auswählen. Nur eindeutige Treffer im Zielkonto werden
          korrigiert. Der Abgleich verwendet die Bank-ID oder Datum, Betrag und
          Buchungstext. Bestehende Umbuchungen werden übersprungen.
        </p>
        <p>
          Hauptkategorie, Unterkategorie und Verwendungszweck in getrennten
          Spalten angeben. Nach dem ersten Kategorieimport neue Kategorien unter
          Einstellungen anlegen.
        </p>
        <p>
          Für „Sparen / Sparen“ das Ziel in den Kontoeinstellungen festlegen.
          Bei genau einem Sparkonto wird es automatisch erkannt.
        </p>
      </template>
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
