<script setup lang="ts">
import { computed, ref } from 'vue';
import {
  records,
  call,
  load,
  run,
  busy,
  error,
  message,
  fileData,
  amount,
  euro,
  date,
  fmt,
  lookAlike,
  sum,
  today,
  type Row,
} from './model';
import { onBack } from './back';
import { grouped, pick } from './pick';
const queue = ref<File[]>([]),
  total = ref(0),
  done = ref<string[]>([]),
  skipped = ref<string[]>([]);
const d = ref<Row>();
const money = (n: number) => (n / 100).toFixed(2).replace('.', ',');
const cents = (x: string) => {
  try {
    return amount(x || 0);
  } catch {
    return NaN;
  }
};
const number = computed(() => total.value - queue.value.length);
function choose(e: Event) {
  const input = e.target as HTMLInputElement;
  queue.value = [...(input.files || [])];
  input.value = '';
  total.value = queue.value.length;
  done.value = [];
  skipped.value = [];
  run(next);
}
/** Reads files until one needs a look. Known orders are passed over. */
async function next() {
  d.value = undefined;
  while (queue.value.length) {
    const file = queue.value.shift()!;
    try {
      const r = await call('invoice-read', { file: await fileData(file) });
      if (r.known) {
        skipped.value.push(
          file.name +
            ' (schon vorhanden als ' +
            r.knownNumber +
            (r.total && r.total !== r.knownTotal
              ? ', dort mit ' + euro(r.knownTotal) + ' statt ' + euro(r.total)
              : '') +
            ')',
        );
        continue;
      }
      // Parts from old invoices are most likely built in by now.
      const age = r.date ? Date.parse(today()) - Date.parse(r.date) : 0;
      d.value = {
        ...r,
        file: file.name,
        car: '',
        used: age > 90 * 86400000,
        shipping: money(r.shipping),
        discount: money(r.discount),
        items: r.items.map((x: Row) => ({
          ...x,
          on: true,
          price: money(x.price),
        })),
      };
      return;
    } catch (e) {
      if (!records.orders) throw e;
      skipped.value.push(file.name + ' (' + (e as Error).message + ')');
    }
  }
  if (done.value.length)
    message.value = done.value.length + ' Bestellung(en) übernommen';
}
const chosen = computed(() => d.value!.items.filter((x: Row) => x.on));
const worth = computed(
  () =>
    sum(chosen.value, (x) => Math.round(cents(x.price) * Number(x.qty))) +
    cents(d.value!.shipping) -
    cents(d.value!.discount),
);
const created = computed(
  () => chosen.value.filter((x: Row) => !x.part && !x.edited).length,
);
function submit() {
  run(async () => {
    const o = d.value!;
    if (
      o.similar &&
      !confirm(
        'Diese Bestellung hat denselben Betrag:\n\n' +
          lookAlike(o.similar) +
          '\n\nTrotzdem als eigene Bestellung übernehmen?',
      )
    )
      return;
    const input = {
      name: o.name,
      invoice: o.invoice,
      reference: o.other,
      date: o.date,
      car: o.car,
      used: o.used,
      shipping: amount(o.shipping || 0),
      discount: amount(o.discount || 0),
      items: chosen.value.map((x: Row) => ({
        name: x.name,
        maker: x.maker,
        number: x.number,
        qty: x.qty,
        price: amount(x.price),
      })),
    };
    await call('invoice-save', { order: input });
    await load(['parts', 'orders']);
    done.value.push(o.file);
    await next();
  });
}
function duplicates() {
  run(async () => {
    const p = await call('order-duplicates');
    const blocked = p.blocked
      ? ' ' +
        p.blocked +
        ' weitere haben jeweils eine eigene Zahlung und bleiben.'
      : '';
    if (!p.rows.length) {
      message.value = 'Keine doppelten Bestellungen gefunden.' + blocked;
      return;
    }
    const chosen = await pick({
      title: 'Doppelte Bestellungen löschen',
      action: 'löschen',
      hint:
        'Angehakte Bestellungen werden gelöscht, ihr Lagerzugang wird zurückgenommen. Verknüpfte Zahlungen bleiben erhalten.' +
        blocked,
      groups: grouped(
        p.rows as Row[],
        (x) =>
          (x.guess ? 'Nur der Betrag passt, bitte prüfen. ' : '') +
          'Bleibt: ' +
          (x.guess ? x.keepName + ' ' : '') +
          (x.keep || 'ohne Bestellnummer') +
          ' vom ' +
          date(x.keepDate) +
          (x.paid ? ', mit Zahlung verknüpft' : ''),
        (x) => ({
          id: x.id,
          date: x.date,
          name:
            (x.guess ? x.name + ' ' : '') + (x.number || 'Ohne Bestellnummer'),
          amount: x.amount,
          off: x.off,
          long: x.guess,
          note:
            x.positions +
            ' Positionen · ' +
            (x.stock
              ? 'Lagerbestand sinkt um ' + fmt(x.stock)
              : 'Lagerbestand bleibt gleich') +
            (x.guess
              ? '\nHier: ' +
                x.parts +
                '\nBleibt: ' +
                x.keepParts +
                ' (' +
                euro(x.keepAmount) +
                ')'
              : ''),
        }),
      ),
    });
    if (!chosen?.size) return;
    const r = await call('order-duplicates', { only: [...chosen] });
    await load(['parts', 'orders']);
    message.value = r.deleted + ' doppelte Bestellung(en) gelöscht';
  });
}
function skip() {
  skipped.value.push(d.value!.file + ' (ausgelassen)');
  run(next);
}
onBack(() => {
  if (!d.value) return false;
  if (!busy.value && confirm('Rechnungsimport abbrechen?')) {
    queue.value = [];
    d.value = undefined;
  }
  return true;
});
</script>
<template>
  <section class="card stack">
    <h3>Rechnung als PDF</h3>
    <small
      >Rechnungen und Bestellbestätigungen auswählen, auch mehrere. Die App
      erkennt Lieferant, Teile und Preise und legt fehlende Teile an. Vor dem
      Speichern kannst du alles prüfen.</small
    >
    <input
      aria-label="PDF-Rechnungen"
      type="file"
      accept=".pdf,application/pdf"
      multiple
      :disabled="busy"
      @change="choose"
    />
    <button :disabled="busy" @click="duplicates">
      Doppelte Bestellungen suchen
    </button>
    <div v-if="skipped.length" role="status">
      <small v-for="x in skipped" :key="x" class="block"
        >Nicht übernommen: {{ x }}</small
      >
    </div>
  </section>
  <div
    v-if="d"
    class="overlay"
    role="dialog"
    aria-modal="true"
    aria-label="Rechnung prüfen"
  >
    <form class="sheet" @submit.prevent="submit">
      <h2>{{ d.kind }} prüfen</h2>
      <small
        >{{ d.file
        }}{{ total > 1 ? ' · ' + number + ' von ' + total : '' }}</small
      >
      <p v-if="d.unknown">
        Dieser Lieferant ist der App noch nicht bekannt. Bitte alle Angaben
        genau mit dem PDF vergleichen.
      </p>
      <p v-if="d.similar">
        Bitte prüfen: Eine vorhandene Bestellung hat denselben Betrag.
        {{ lookAlike(d.similar) }}. Ist es dieselbe, wähle „Auslassen“.
      </p>
      <div class="grid">
        <label>Lieferant<input v-model="d.name" required /></label>
        <label>Bestellnummer<input v-model="d.invoice" required /></label>
        <label>Datum<input v-model="d.date" type="date" required /></label>
        <label
          >Für Fahrzeug<select v-model="d.car">
            <option value="">Nicht zuordnen</option>
            <option v-for="c in records.cars" :key="c.id" :value="c.name">
              {{ c.name }}
            </option>
          </select></label
        >
        <label
          >Versand und Gebühren<input v-model="d.shipping" inputmode="decimal"
        /></label>
        <label>Rabatt<input v-model="d.discount" inputmode="decimal" /></label>
      </div>
      <label class="check"
        ><input v-model="d.used" type="checkbox" />Teile sind schon verbaut
        (kein Lagerzugang)</label
      >
      <section
        v-for="(x, i) in d.items"
        :key="i"
        class="position"
        :class="{ off: !x.on }"
      >
        <label class="check"
          ><input v-model="x.on" type="checkbox" /><span
            ><b>{{ x.name }}</b
            ><small>{{
              x.edited
                ? 'Wird beim Speichern abgeglichen'
                : x.part
                  ? 'Vorhanden: ' + x.partName
                  : 'Wird neu angelegt'
            }}</small></span
          ></label
        >
        <details v-if="x.on" :open="!x.number">
          <summary>
            {{ [x.maker || 'Ohne Hersteller', x.number].join(' ') }} ·
            {{ x.qty }} × {{ x.price }} €
          </summary>
          <div class="grid">
            <label class="wide"
              >Bezeichnung<input v-model="x.name" required
            /></label>
            <label
              >Hersteller<input v-model="x.maker" @input="x.edited = true"
            /></label>
            <label
              >Artikelnummer<input
                v-model="x.number"
                required
                @input="x.edited = true"
            /></label>
            <label
              >Menge<input
                v-model.number="x.qty"
                type="number"
                min="0.001"
                step="any"
                required
            /></label>
            <label
              >Einzelpreis inkl. MwSt.<input
                v-model="x.price"
                inputmode="decimal"
                required
            /></label>
          </div>
        </details>
      </section>
      <p v-if="worth === d.total">
        Summe {{ euro(worth) }} stimmt mit dem PDF überein.
      </p>
      <p v-else-if="d.total" class="warn">
        Summe {{ Number.isNaN(worth) ? '–' : euro(worth) }}, im PDF stehen
        {{ euro(d.total) }}.
      </p>
      <small v-if="error">{{ error }}</small>
      <div class="line">
        <button type="button" :disabled="busy" @click="skip">Auslassen</button>
        <button class="primary" :disabled="busy || !chosen.length">
          {{ chosen.length }} Teile übernehmen{{
            created ? ', ' + created + ' neu' : ''
          }}
        </button>
      </div>
    </form>
  </div>
</template>
<style scoped>
.position {
  border: 1px solid #dbe5e8;
  border-radius: 12px;
  padding: 6px 12px;
}
.position.off {
  opacity: 0.55;
}
.position span,
summary {
  min-width: 0;
  overflow-wrap: anywhere;
}
.position small,
.block {
  display: block;
}
.position input[type='checkbox'] {
  flex-shrink: 0;
}
.warn {
  color: #a8322a;
}
</style>
