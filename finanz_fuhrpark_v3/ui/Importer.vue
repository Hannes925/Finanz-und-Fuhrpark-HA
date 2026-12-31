<script setup lang="ts">
import CategorySelection from './CategorySelection.vue';
import BankColumns from './BankColumns.vue';
import CategoryFields from './CategoryFields.vue';
import {
  lookAlike,
  catKey,
  activeCategories,
  euro,
  fmt,
  date,
  type Row,
  error,
  learnedText,
} from './model';
import { findMatches, offerLinks } from './matching';
import { grouped, pick, type PickRow } from './pick';
import { computed, watch } from 'vue';
import { onBack } from './back';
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
  sum,
} from './model';
const props = defineProps<{ kind: string; accountId?: string }>();
const emit = defineEmits<{ imported: [open: number] }>();
const target = ref(
  props.kind === 'tx'
    ? props.accountId || records.accounts[0]?.id
    : selected.value,
);
const file = ref<File>();
const config = ref<Row | null>(null);
watch([file, target], () => (config.value = null));
const mode = ref('new'),
  fill = computed(() => mode.value === 'fill'),
  repair = computed(() => mode.value !== 'new'),
  oldUsed = ref(true),
  defer = ref(true),
  learn = ref(true);
const pending = ref<Row[]>([]),
  index = ref(0),
  choices = ref<Record<string, string>>({});
const current = computed(() => pending.value[index.value]);
// Later imports use the existing categories only.
const first = computed(() => !records.tx.length);
const proposing = ref(false),
  reviewed = ref(false),
  suggestions = ref<Row[]>([]),
  selection = ref<number[]>([]);
// Answers from the lists before the import, valid for the chosen file.
let keep: number[] = [],
  checkedDoubles = false,
  decline: number[] = [],
  checkedLearned = false;
const reasons: Record<string, string> = {
  similar: 'Vermutlich schon vorhanden, Betrag und Tag passen',
  pair: 'Passt zu einer vorhandenen Umbuchung',
  gap: 'Fehlt im bereits importierten Zeitraum',
};
const manualParent = ref(''),
  manualSub = ref('');
const approvals = computed(() => {
  const chosen = new Set(selection.value);
  return suggestions.value.filter((c) => chosen.has(c.row));
});
const extra = computed(() =>
  approvals.value.map((c, i) => ({ ...c, id: 'draft:' + i })),
);
function append() {
  const parent = manualParent.value.trim(),
    name = manualSub.value.trim();
  if (!parent || !name) return;
  const matches = (c: Row) =>
    catKey(c.parent) === catKey(parent) && catKey(c.name) === catKey(name);
  let item = suggestions.value.find(matches);
  if (!item) {
    const old = records.categories.filter((c) => c.parent && matches(c));
    if (old.length > 1 || old[0]?.approved) {
      error.value =
        'Bereits vorhanden. Bitte in der Einzelprüfung auswählen oder unter Einstellungen prüfen.';
      return;
    }
    item = {
      parent,
      name,
      row: -(suggestions.value.length + 1),
      id: old[0]?.id,
      rev: old[0]?.rev,
    };
    suggestions.value.push(item);
  }
  if (!selection.value.includes(item.row)) selection.value.push(item.row);
  manualParent.value = manualSub.value = error.value = '';
}
function revise() {
  if (
    Object.keys(choices.value).length &&
    !confirm('Einzelzuordnungen zurücksetzen?')
  )
    return;
  proposing.value = true;
  reviewed.value = true;
  choices.value = {};
}
function proceed() {
  reviewed.value = true;
  choices.value = {};
  apply();
}
function reset() {
  proposing.value = reviewed.value = checkedDoubles = false;
  decline = [];
  checkedLearned = false;
  keep = [];
  suggestions.value = [];
  selection.value = [];
  manualParent.value = manualSub.value = '';

  pending.value = [];
  choices.value = {};
  index.value = 0;
}
watch([file, target, mode, defer, learn, config], reset);
function cancel() {
  if (
    !busy.value &&
    (!Object.keys(choices.value).length ||
      confirm('Bisherige Zuordnungen verwerfen?'))
  )
    reset();
}
onBack(() => {
  if (proposing.value) {
    cancel();
    return true;
  }
  if (!current.value) return false;
  if (!busy.value && index.value) index.value--;
  else cancel();
  return true;
});
let lastActive = 0;
function next() {
  if (!choices.value[current.value.row]) return;
  if (index.value + 1 === pending.value.length) {
    apply();
    return;
  }
  index.value++;
  if (Date.now() - lastActive > 90000) {
    lastActive = Date.now();
    void call('list', { kinds: [] }).catch((e) => {
      error.value = e.message;
    });
  }
}
function template(format: string) {
  run(async () =>
    download(
      await call('template', { kind: props.kind, format }),
      'Vorlage-' + props.kind + '.' + format,
    ),
  );
}
/** A list of screw sets, told by its columns. */
async function screws(input: Row, preview: Row) {
  const unclear = preview.unclear.length
    ? '\n\nMehrere Artikel mit dieser Nummer, bitte zuerst zusammenlegen: ' +
      preview.unclear.join(', ')
    : '';
  const news = preview.sets.filter((x: Row) => !x.same);
  if (!news.length) {
    const text = 'Alle Sets der Datei sind schon erfasst.' + unclear;
    if (unclear) error.value = text;
    else message.value = text;
    return;
  }
  const chosen = await pick({
    title: 'Schraubensätze übernehmen',
    action: 'übernehmen',
    hint:
      'Der Lagerbestand ändert sich nicht. Fehlende Stückzahlen kannst du später im Ersatzteil ergänzen.' +
      unclear,
    groups: grouped(
      news as Row[],
      (x) =>
        x.part
          ? 'Artikel vorhanden, Inhalt wird ergänzt'
          : 'Neuer Artikel wird angelegt',
      (x) => ({
        id: x.id,
        name: x.name,
        note: [
          x.part,
          x.entries + (x.entries === 1 ? ' Position' : ' Positionen'),
          x.pieces ? fmt(x.pieces) + ' Stück' : '',
          x.open ? x.open + '× Stückzahl offen' : '',
        ]
          .filter(Boolean)
          .join(' · '),
      }),
    ),
  });
  if (!chosen?.size) return;
  const r = await call('import', { ...input, only: [...chosen] });
  await load(['parts']);
  message.value =
    'Schraubensätze neu angelegt: ' + r.created + ' · ergänzt: ' + r.updated;
}
function apply() {
  run(async () => {
    if (
      !file.value ||
      (!['parts', 'orders'].includes(props.kind) && !target.value)
    )
      throw Error('Ziel und Datei auswählen.');
    if (props.kind === 'orders') {
      const input = {
        kind: 'orders',
        file: await fileData(file.value),
        oldUsed: oldUsed.value,
      };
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
          : ' bereits vorhandene Bestellungen') +
        (r.grown.length
          ? '\n\nIn der Datei stehen mehr Positionen als gespeichert. Bitte dort selbst ergänzen: ' +
            r.grown.slice(0, 10).join(', ')
          : '') +
        (r.undated.length
          ? '\n\nOhne Datum, daher nicht übernommen: ' + r.undated.join(', ')
          : '');
      const preview = await call('import', { ...input, preview: true });
      if (!preview.added) {
        if (preview.grown.length || preview.undated.length)
          error.value = summary(preview);
        else message.value = summary(preview);
        return;
      }
      const chosen = await pick({
        title: 'Bestellungen übernehmen',
        action: 'übernehmen',
        hint:
          summary(preview) +
          (preview.orders.some((x: Row) => x.similar)
            ? '\n\nBestellungen mit gleichem Betrag sind nicht angehakt. Hak sie an, wenn es eigene Bestellungen sind.'
            : ''),
        groups: grouped(
          preview.orders as Row[],
          (x) =>
            x.similar
              ? 'Betrag wie bei einer vorhandenen Bestellung, bitte prüfen'
              : x.used
                ? 'Schon verbaut, Lagerbestand bleibt gleich'
                : 'Lagerbestand wird erhöht',
          (x) => ({
            id: x.id,
            date: x.date,
            name: x.name + ' ' + x.invoice,
            amount: x.amount,
            off: !!x.similar,
            long: !!x.similar,
            note:
              x.positions +
              (x.positions === 1 ? ' Position' : ' Positionen') +
              (x.similar
                ? (x.used
                    ? ' · schon verbaut'
                    : ' · Lagerbestand wird erhöht') +
                  '\nIn der Datei: ' +
                  x.parts +
                  '\nSchon vorhanden: ' +
                  lookAlike(x.similar)
                : ''),
          }),
        ),
      });
      if (!chosen?.size) return;
      const result = await call('import', { ...input, only: [...chosen] });
      const left = preview.orders.length - chosen.size;
      await load(['parts', 'orders']);
      const text =
        summary(result) + (left ? '\n\nNicht ausgewählt: ' + left : '');
      if (result.undated.length) error.value = text;
      else message.value = text;
      return;
    }
    const input = {
      ...(props.kind === 'tx' ? config.value : {}),
      kind: props.kind,
      file: await fileData(file.value),
      target: target.value,
      repair: repair.value,
      fill: fill.value,
      defer: !repair.value && defer.value,
      assignments: choices.value,
      approvals: approvals.value,
      keep,
      resume: true,
      learn: learn.value,
      decline,
    };
    if (props.kind === 'parts') {
      const preview = await call('import', { ...input, preview: true });
      if (preview.sets) return screws(input, preview);
    }
    if (props.kind === 'tx') {
      let preview = await call('import', { ...input, preview: true });
      // Exact repetitions are left out without asking.
      const unsure = preview.duplicates.filter((x: Row) => reasons[x.reason]);
      if (unsure.length && !checkedDoubles) {
        const chosen = await pick({
          title: 'Diese Buchungen auslassen?',
          action: 'trotzdem übernehmen',
          hint:
            'Der letzte Import endete am ' +
            date(preview.lastImport) +
            '. Diese Buchungen liegen davor und werden ausgelassen. Setze nur dort einen Haken, wo du sie trotzdem übernehmen willst.',
          groups: grouped(
            unsure as Row[],
            (x) => reasons[x.reason],
            (x) => ({ ...(x as PickRow), id: String(x.row), off: true }),
          ),
        });
        if (!chosen) return reset();
        checkedDoubles = true;
        input.keep = keep = [...chosen].map(Number);
        if (keep.length)
          preview = await call('import', { ...input, preview: true });
      }
      if (preview.learnedRows.length && !checkedLearned) {
        const chosen = await pick({
          title: 'Bekannte Buchungen zuordnen',
          action: 'zuordnen',
          groups: grouped(
            preview.learnedRows as Row[],
            (x) => x.group,
            (x) => x as PickRow,
          ),
        });
        if (!chosen) return reset();
        checkedLearned = true;
        decline = preview.learnedRows
          .filter((x: Row) => !chosen.has(x.id))
          .map((x: Row) => Number(x.id));
        input.decline = decline;
        if (decline.length)
          preview = await call('import', { ...input, preview: true });
      }
      if (
        !preview.first &&
        preview.issues.length &&
        !activeCategories.value.length
      )
        throw Error(
          'Bitte zuerst unter Einstellungen → Kategorien eine Kategorie anlegen.',
        );
      if (
        preview.first &&
        !reviewed.value &&
        preview.issues.length &&
        (preview.suggestions.length || !activeCategories.value.length)
      ) {
        suggestions.value = preview.suggestions;
        selection.value = [];
        proposing.value = true;
        return;
      }
      if (preview.issues.length) {
        proposing.value = false;
        pending.value = preview.issues;
        index.value = 0;
        lastActive = Date.now();
        return;
      }
      if (!preview.added && !preview.updated) {
        reset();
        message.value =
          'Keine neuen Buchungen in der Datei.' +
          (preview.lastImport
            ? ' Letzter Import bis ' + date(preview.lastImport) + '.'
            : '');
        return;
      }
      const account = records.accounts.find((a) => a.id === target.value);
      const summary = [
        'Konto „' + account?.name + '“',
        'Datum: ' +
          preview.mapping.date +
          ' · Buchungstext: ' +
          preview.mapping.name +
          ' · Betrag: ' +
          preview.mapping.amount,
        preview.added +
          preview.updated -
          preview.unassigned +
          ' zugeordnet · ' +
          preview.unassigned +
          ' offen',
        preview.changes.length
          ? preview.changes.length +
            ' Unterkategorien anlegen oder freigeben, davon ' +
            preview.changes.filter((c: Row) => c.reactivated).length +
            ' bisher gesperrt.'
          : '',
        ...preview.changes
          .slice(0, 6)
          .map((c: Row) => c.parent + ' / ' + c.name),
        preview.changes.length > 6
          ? '… weitere ' + (preview.changes.length - 6)
          : '',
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
        preview.lastImport
          ? 'Letzter Import bis ' +
            date(preview.lastImport) +
            (preview.skipped
              ? ' · ' + preview.skipped + ' schon vorhandene ausgelassen'
              : '')
          : '',
        preview.ignored.length
          ? 'Summen- und Hinweiszeilen ausgelassen (Zeilen ' +
            preview.ignored.slice(0, 20).join(', ') +
            ')'
          : '',
        preview.automatic ? preview.automatic + ' durch Regeln zugeordnet' : '',
        preview.learned.length
          ? sum(preview.learned, (x) => x.count) +
            ' gelernt und automatisch zugeordnet:\n' +
            learnedText(preview.learned)
          : '',
        preview.unknown.length
          ? preview.unknown.length +
            ' unbekannte oder gesperrte Kategorien werden nicht angelegt, die Buchungen bleiben offen: ' +
            preview.unknown
              .slice(0, 5)
              .map((c: Row) => c.parent + ' / ' + c.name)
              .join(', ') +
            (preview.unknown.length > 5 ? ' …' : '')
          : '',
        preview.savingsOpen
          ? preview.savingsOpen +
            ' mit „Sparen“ bleiben offen, weil kein Sparkonto festgelegt ist'
          : '',
        preview.added +
          ' neue Buchungen · ' +
          preview.updated +
          ' Korrekturen · ' +
          preview.skipped +
          ' übersprungen',
        preview.unassigned
          ? preview.unassigned +
            ' ohne Kategorie · später im Konto unter „Nicht zugeordnet“ bearbeiten'
          : '',
        approvals.value.length
          ? approvals.value.length + ' Unterkategorien anlegen oder freigeben'
          : '',
        Object.keys(choices.value).length + ' einzeln zugeordnet',
        preview.transfers
          ? preview.transfers +
            ' Gegenbuchungen auf ' +
            preview.destinations.join(', ')
          : '',
        fill.value
          ? 'Nur fehlende Kategorien ergänzen? Vorhandene Zuordnungen und Verwendungszwecke bleiben erhalten.'
          : repair.value
            ? 'Kategorie und Verwendungszweck vorhandener Treffer ersetzen? Vorher sichern.'
            : 'Jetzt importieren?',
      ];
      if (!confirm(summary.filter(Boolean).join('\n'))) return;
    } else {
      const p = await call('import', { ...input, preview: true });
      if (!p.added) {
        message.value = 'Alle ' + p.skipped + ' Zeilen sind bereits vorhanden.';
        return;
      }
      const summary =
        props.kind === 'fuel'
          ? [
              p.added + ' neue Tankungen · ' + p.skipped + ' bereits vorhanden',
              date(p.dates[0]) + ' bis ' + date(p.dates[1]),
              'Kilometerstand ' + fmt(p.km[0]) + ' bis ' + fmt(p.km[1]) + ' km',
              'Tankkosten gesamt ' + euro(p.value),
            ]
          : [
              p.added +
                ' neue Ersatzteile · ' +
                p.skipped +
                ' bereits vorhanden',
              'Lagerwert ' + euro(p.value),
            ];
      if (!confirm(summary.join('\n') + '\n\nDatei übernehmen?')) return;
    }
    const r = await call('import', input);
    await load(
      props.kind === 'tx'
        ? ['categories', 'accounts', 'tx', 'matches']
        : [props.kind],
    );
    reset();
    emit('imported', r.unassigned || 0);
    message.value =
      (r.updated || r.added) +
      (repair.value ? ' korrigiert, ' : ' übernommen, ') +
      r.skipped +
      ' übersprungen' +
      (r.unassigned ? ' · ' + r.unassigned + ' nicht zugeordnet' : '');
    if (props.kind === 'tx') await offer();
  });
}
async function offer() {
  const found = findMatches(7).filter(
    (x) => x.candidate?.kind === 'fuel' && !x.t.released,
  );
  const p = await call('insurance', { preview: true });
  const insured = p.rows.filter((x: Row) => !x.off);
  if (!found.length && !insured.length) return;
  const n = await offerLinks(found, insured);
  if (n) message.value = n + ' Buchung(en) mit dem Fuhrpark verbunden';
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
          >Importmodus<select :disabled="busy" v-model="mode">
            <option value="new">Neue Buchungen importieren</option>
            <option value="fill">Nur fehlende Kategorien ergänzen</option>
            <option value="repair">Bestehende Buchungen korrigieren</option>
          </select></label
        >
        <p v-if="fill">
          Originaldatei auswählen und beide Kategoriespalten prüfen. Nur
          eindeutige Treffer ohne Kategorie werden ergänzt.
        </p>
        <p v-else-if="repair">
          Originaldatei auswählen. Nur eindeutige Treffer im Zielkonto werden
          korrigiert. Der Abgleich verwendet die Bank-ID oder Datum, Betrag und
          Buchungstext. Bestehende Umbuchungen werden übersprungen.
        </p>
        <label v-else
          >Offene Kategorien<select v-model="defer" :disabled="busy">
            <option :value="true">
              Kategorien übernehmen, Rest später zuordnen
            </option>
            <option :value="false">Vor dem Import prüfen</option>
          </select></label
        >
        <label v-if="!repair" class="check"
          ><input type="checkbox" v-model="learn" :disabled="busy" />Bekannte
          Buchungen automatisch zuordnen</label
        >
        <small v-if="!repair && learn"
          >Gilt ab drei früheren Buchungen mit ähnlichem Text, die alle dieselbe
          Kategorie haben. Amazon und PayPal bleiben offen.</small
        >
        <p v-if="(!repair && defer) || fill">
          <template v-if="first"
            >Beim ersten Import werden Haupt- und Unterkategorien aus der Datei
            angelegt. Spätere Importe verwenden nur diese.</template
          >
          <template v-else
            >Vorhandene Kategorien werden übernommen. Neue legt der Import nicht
            an. Buchungen mit unbekannter, gesperrter oder fehlender Kategorie
            bleiben offen und stehen unter „Nicht zugeordnet“.</template
          >
        </p>
        <p v-else-if="!first">
          Buchungen mit unbekannter oder fehlender Kategorie ordnest du einzeln
          einer vorhandenen Kategorie zu.
        </p>
        <p v-else>
          Neue Unterkategorien kannst du gesammelt freigeben. Offene Buchungen
          prüfst du einzeln.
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
      <p v-if="kind === 'parts'">
        Eine Schraubenliste mit den Spalten Set, Inhalt, Schraube, Abmessung und
        OEM-Nummer wird erkannt. Je Schraube eine Zeile, der Hersteller und die
        Nummer des Sets stehen in jeder Zeile.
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
      <label v-if="kind === 'orders'" class="check"
        ><input v-model="oldUsed" type="checkbox" :disabled="busy" />Teile aus
        Bestellungen, die älter als drei Monate sind, sind schon verbaut (kein
        Lagerzugang)</label
      >
      <input
        aria-label="Importdatei"
        :disabled="busy"
        type="file"
        accept=".xlsx,.xls,.csv"
        @change="file = ($event.target as HTMLInputElement).files?.[0]"
      />
      <BankColumns
        v-if="kind === 'tx' && file"
        :file="file"
        :target="target"
        :repair="repair && !fill"
        :fill="fill"
        v-model="config"
      />
      <button
        :disabled="busy || !file || (kind === 'tx' && !config)"
        @click="apply"
      >
        {{ kind === 'orders' ? 'Vorschau prüfen' : 'Importieren' }}
      </button>
    </div>
  </component>
  <div
    class="overlay"
    v-if="proposing"
    role="dialog"
    aria-modal="true"
    aria-label="Kategorien prüfen"
  >
    <div class="sheet">
      <h2>Kategorien prüfen</h2>
      <small
        >Wähle die Unterkategorien aus, die du freigeben möchtest. Übrige
        Buchungen ordnest du einzeln zu. Erst die abschließende Bestätigung
        speichert alles.</small
      >
      <fieldset :disabled="busy" class="stack">
        <CategorySelection
          v-if="suggestions.length"
          :items="suggestions"
          v-model="selection"
        />
        <details :open="!suggestions.length && !activeCategories.length">
          <summary>Eigene Kategorie ergänzen</summary>
          <label
            >Hauptkategorie<input v-model="manualParent" maxlength="2000"
          /></label>
          <label
            >Unterkategorie<input v-model="manualSub" maxlength="2000"
          /></label>
          <button
            type="button"
            @click="append"
            :disabled="!manualParent.trim() || !manualSub.trim()"
          >
            Hinzufügen
          </button>
        </details>
      </fieldset>
      <small v-if="!selection.length && !activeCategories.length"
        >Wähle mindestens eine Unterkategorie aus oder ergänze eine
        eigene.</small
      >
      <small v-if="error">{{ error }}</small>
      <div class="line">
        <button :disabled="busy" @click="cancel">Abbrechen</button
        ><button
          class="primary"
          :disabled="
            busy ||
            (!selection.length && !activeCategories.length) ||
            !!manualSub ||
            !!manualParent
          "
          @click="proceed"
        >
          Weiter
        </button>
      </div>
    </div>
  </div>
  <div
    class="overlay"
    v-if="current && !proposing"
    role="dialog"
    aria-modal="true"
    aria-label="Kategorie zuordnen"
  >
    <form class="sheet" :key="current.row" @submit.prevent="next">
      <strong
        >Kategorie zuordnen · {{ index + 1 }} von {{ pending.length }}</strong
      >
      <small
        >Zeile {{ current.row }} · {{ date(current.date) }} ·
        {{ euro(current.amount) }}</small
      >
      <b>{{ current.name }}</b>
      <div class="purpose">{{ current.note || 'Kein Verwendungszweck' }}</div>
      <small
        >In der Datei · {{ current.main || '(leer)' }} /
        {{ current.sub || '(leer)' }}</small
      >
      <CategoryFields :extra="extra" v-model="choices[current.row]" required />
      <button v-if="first" type="button" :disabled="busy" @click="revise">
        Kategorien ändern
      </button>
      <small v-if="error">{{ error }}</small>
      <div class="line">
        <button type="button" @click="cancel" :disabled="busy">
          Abbrechen
        </button>
        <button type="button" v-if="index" @click="index--" :disabled="busy">
          Zurück
        </button>
        <button class="primary" :disabled="busy || !choices[current.row]">
          {{ index + 1 === pending.length ? 'Vorschau' : 'Weiter' }}
        </button>
      </div>
    </form>
  </div>
</template>
