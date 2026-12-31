<script setup lang="ts">
import CategoryFields from './CategoryFields.vue';
import { byCategory, completeCategories, activeCategories } from './model';
import Maker from './Maker.vue';
import LinkOrders from './LinkOrders.vue';
import MergeParts from './MergeParts.vue';
import {
  serviceKinds,
  serviceKind,
  guessKind,
  partMatches,
  choices,
  choiceText,
} from './parts';
import TransferLink from './TransferLink.vue';
import { onBack } from './back';
import { computed, ref } from 'vue';
import {
  type Row,
  type Basket,
  cheapest,
  recommendation,
  freightFor,
  suppliers,
  supplierName,
  records,
  selected,
  singular,
  title,
  today,
  amount,
  euro,
  net,
  run,
  busy,
  error,
  save,
  remove,
  paired,
  find,
  fmt,
  name,
  km,
  cost,
  transferPartners,
  call,
  load,
  message,
  dueServices,
  lines,
  date,
} from './model';
import { X, Plus, Trash2 } from '@lucide/vue';
const props = defineProps<{
  kind: string;
  parentName?: string;
  item?: Row;
  purchasePart?: string;
  basket?: Basket;
  accountId?: string;
}>();
const emit = defineEmits<{ close: []; purchase: [orderId?: string] }>();
const fields: Record<string, string[]> = {
  cars: [
    'name|Bezeichnung',
    'plate|Kennzeichen|plates',
    'year|Baujahr|num',
    'km|Ausgangsstand km|num',
    'picker|Pickerl|month',
    'vin|Fahrgestellnummer (FIN)',
    'engineCode|Motorcode',
    'gearboxCode|Getriebecode',
    'paintCode|Lacknummer',
    'prCodes|PR-Nummern',
    'bought|Anschaffungsdatum|date',
    'price|Kaufpreis|money',
    'fuel|Tanken berücksichtigen|check',
    'insurance|Versicherung berücksichtigen|check',
  ],
  plates: ['name|Kennzeichen'],
  fuel: [
    'car|Fahrzeug|cars',
    'date|Tankdatum|date',
    'km|Kilometerstand|num',
    'trip|Strecke km|num',
    'litres|Liter|num',
    'rate|Preis pro Liter (€)|num',
    'full|Vollgetankt|check',
    'note|Notiz',
  ],
  service: [
    'car|Fahrzeug|cars',
    'date|Datum|date',
    'km|Kilometerstand|num',
    'type|Art|type',
    'name|Arbeit',
    'cost|Weitere Kosten|money',
    'next|Nächster Termin|date',
    'nextKm|Nächste Wartung km|num',
    'note|Notiz',
  ],
  parts: [
    'oem|OEM-Hauptnummer',
    'name|Bezeichnung',
    'aliases|Weitere OEM-Nummern',

    'info|Weitere Angaben',
    'stock|Lagerbestand|num',
    'minimum|Mindestbestand|num',
    'unit|Einheit',
    'price|Stückpreis|money',
    'service|Serviceteil|part-kind',
  ],
  orders: [
    'name|Lieferant|supplier',
    'invoice|Bestellnummer',
    'reference|Rechnungsnummer',
    'date|Bestelldatum|date',
    'shipping|Versand|money',
    'discount|Rabatt|money',
    'used|Teile sind schon verbaut (kein Lagerzugang)|check',
  ],
  accounts: [
    'name|Kontoname',
    'start|Startdatum|date',
    'opening|Anfangssaldo|money',
    'savings|Sparkonto für Sparen / Sparen|accounts',
  ],
  categories: [
    'parent|Hauptkategorie',
    'name|Unterkategorie',
    'approved|Für Buchungen freigegeben|check',
  ],
  tx: [
    'account|Konto|accounts',
    'date|Datum|date',
    'name|Buchungstext',
    'amount|Betrag mit Vorzeichen|money',
    'category|Kategorie|categories',
    'note|Verwendungszweck',
  ],
  transfer: [
    'account|Von Konto|accounts',
    'to|Auf Konto|accounts',
    'date|Datum|date',
    'name|Buchungstext',
    'amount|Betrag|money',
  ],
};
const k = props.kind;
const form = fields[k].map((s) => s.split('|'));
const price = (n: number) => (n / 100).toFixed(2).replace('.', ',');
const init: Row = {
  date: today(),
  start: today(),
  account: props.accountId || records.accounts[0]?.id,
  car: selected.value,
  unit: 'Stk.',
  type: 'Wartung',
  name: k === 'transfer' ? 'Umbuchung' : '',
  full: true,
  fuel: true,
  insurance: true,
  km:
    k === 'cars' || !find('cars', selected.value)
      ? 0
      : km(find('cars', selected.value)!),
};
const row = ref<Row>(
  props.item
    ? JSON.parse(JSON.stringify(props.item))
    : Object.fromEntries(
        form.map(([n, , t]) => [
          n,
          init[n] ??
            (t === 'check' ? false : ['money', 'num'].includes(t) ? 0 : ''),
        ]),
      ),
);
const d = row.value;
if (k === 'categories' && !d.id) d.parent = props.parentName || '';
if (k === 'categories') d.approved = d.id ? !!d.approved : true;
const legacy =
  k === 'tx' &&
  !paired(d) &&
  d.category &&
  !completeCategories.value.has(d.category)
    ? name('categories', d.category)
    : '';
if (legacy) d.category = '';

// A locked category may stay on the booking that already uses it.
const locked =
  k === 'tx' && d.category && !byCategory.value.has(d.category)
    ? [completeCategories.value.get(d.category)!]
    : [];

const newFill = k === 'fuel' && !props.item;
if (newFill) d.km = '';
const linking = ref(false);
function startLink() {
  if (original !== JSON.stringify(d))
    error.value = 'Bitte zuerst die Änderungen speichern oder verwerfen.';
  else linking.value = true;
}
async function finish(text: string) {
  await load(['tx']);
  message.value = text;
  emit('close');
}
const partnerOf = computed(() =>
  paired(d) ? find('tx', d.bankId.slice(5)) : undefined,
);
const dissolvable = computed(() =>
  [d, partnerOf.value].some((x) => x?.importKey || x?.sourceRef),
);
function dissolve() {
  run(async () => {
    if (
      !confirm(
        'Umbuchung lösen? Importierte Buchungen bleiben einzeln erhalten, eine dafür angelegte Gegenbuchung wird entfernt.',
      )
    )
      return;
    await call('unpair', { value: { id: d.id, rev: d.rev } });
    await finish('Umbuchung gelöst');
  });
}
const due = computed(() =>
  k === 'fuel' && d.car
    ? dueServices(d.car, Math.max(Number(d.km) || 0, lastKm.value))
    : [],
);
const lastKm = computed(() => {
  const c = find('cars', d.car);
  return c ? km(c) : 0;
});
for (const [n, , t] of form) if (t === 'money') d[n] = price(d[n] || 0);
if (k === 'parts') {
  d.alternatives ??= [];
  if (!d.alternatives.length) d.alternatives.push({ maker: '', number: '' });
  d.cars ??= [];
  d.screws ??= [];
  d.contents ??= [];
}
if (['orders', 'service'].includes(k)) {
  d.items ??= [];
  for (const x of d.items) x.price = price(x.price);
}
const addingSupplier = ref(false);
const previousSupplier = ref('');
function toggleSupplier() {
  if (!addingSupplier.value) {
    previousSupplier.value = d.name;
    d.name = '';
  } else d.name = previousSupplier.value;
  addingSupplier.value = !addingSupplier.value;
}
if (k === 'orders') {
  d.name = supplierName(d.name);
  if (!props.item && (props.purchasePart || props.basket)) {
    const id = props.purchasePart || '';
    const offer = cheapest.value.get(id);
    const basket = props.basket || {
      dealer: offer?.dealer || '',
      shipping: freightFor(offer?.dealer || '')?.shipping || 0,
      items: [{ part: id, qty: 1, offer }],
    };
    d.name = supplierName(basket.dealer);
    d.shipping = price(basket.shipping);
    for (const entry of basket.items) {
      line(entry.part);
      const x = d.items.at(-1);
      choosePart(x);
      x.qty = entry.qty;
      if (entry.offer) {
        x.price = price(entry.offer.price);
        x.maker = entry.offer.maker;
        x.number = entry.offer.number;
      }
    }
  }
}
const original = JSON.stringify(d);
function purchase(id?: string) {
  if (busy.value) return;
  if (original !== JSON.stringify(d)) {
    error.value =
      'Bitte zuerst die Änderungen am Ersatzteil speichern oder verwerfen.';
    return;
  }
  emit('purchase', id);
}
function cancel() {
  if (
    !busy.value &&
    (JSON.stringify(d) === original ||
      confirm('Ungespeicherte Änderungen verwerfen?'))
  )
    emit('close');
}
onBack(() => {
  if (linking.value) {
    linking.value = false;
    return true;
  }
  cancel();
  return true;
});
const purchases = computed(() => (d.id && k === 'parts' ? lines(d.id) : []));
const makers = computed(() => {
  const names = new Map<string, string>();
  for (const x of [
    ...records.parts.flatMap((p) => p.alternatives || []),
    ...records.orders.flatMap((o) => o.items),
    ...(d.alternatives || d.items || []),
  ]) {
    const m = x.maker?.trim();
    if (m && !names.has(m.toLowerCase())) names.set(m.toLowerCase(), m);
  }
  return [...names.values()].sort((a, b) => a.localeCompare(b, 'de'));
});
function choosePart(x: Row) {
  const part = find('parts', x.part);
  x.price = price(part?.price || 0);
  x.friend = '';
  x.car = '';
  x.name = '';
  const a = part?.alternatives?.length === 1 ? part.alternatives[0] : null;
  x.maker = a?.maker || '';
  x.number = a?.number || '';
}
function chooseVariant(x: Row, e: Event) {
  const s = e.target as HTMLSelectElement;
  const a = find('parts', x.part)?.alternatives?.[s.selectedIndex - 1];
  if (a) {
    x.maker = a.maker;
    x.number = a.number;
  }
  s.selectedIndex = 0;
}
/** The filter that went into the car, out of several that fit. */
function chooseInstalled(x: Row, e: Event) {
  const a = choices(find('parts', x.part))[
    (e.target as HTMLSelectElement).selectedIndex - 1
  ];
  x.maker = a?.maker || '';
  x.number = a?.number || '';
}
const isInstalled = (x: Row, a: Row) =>
  x.maker === a.maker && x.number === a.number;
const keys = new WeakMap<object, number>();
let idx = 0;
function keyFor(x: Row) {
  if (!keys.has(x)) keys.set(x, ++idx);
  return keys.get(x);
}
const end = ref(today()),
  known = ref(''),
  filter = ref(''),
  assigned = ref(false);
const quick = computed(() =>
  records.parts.filter((p) => p.cars.includes(d.car) && serviceKind(p)),
);
const stock = computed(() =>
  records.parts.filter(
    (p) =>
      (!assigned.value || p.cars.includes(d.car)) &&
      partMatches(p, filter.value),
  ),
);
function line(id = '') {
  const part = find('parts', id);
  const only =
    k === 'service' && choices(part).length === 1 && choices(part)[0];
  d.items.push({
    part: id,
    car: '',
    name: '',
    maker: (only && only.maker) || '',
    number: (only && only.number) || '',
    friend: '',
    qty: 1,
    price: price(
      // Consumption is charged at the latest purchase price.
      (k === 'service' && lines(id).find((x) => x.price > 0)?.price) ||
        part?.price ||
        0,
    ),
  });
}
function value() {
  const v = JSON.parse(JSON.stringify(d));
  for (const x of v.contents || []) x.qty = Number(x.qty || 0);
  if (k === 'orders') v.name = supplierName(v.name);
  for (const [n, , t] of form) {
    if (t === 'money') v[n] = amount(d[n]);
    if (t === 'num') v[n] = Number(d[n] || 0);
  }
  if (v.items)
    for (const x of v.items) {
      x.qty = Number(x.qty);
      x.price = amount(x.price);
    }
  return v;
}
const total = computed(() => {
  try {
    return euro(cost(value()));
  } catch {
    return 'Betrag prüfen';
  }
});
function submit() {
  run(async () => {
    if (k === 'orders') {
      const v = value();
      if (v.discount > cost({ ...v, discount: 0 }))
        throw Error('Rabatt ist höher als Warenwert und Versand.');
    }
    if (newFill) {
      if (
        records.fuel.some(
          (t) =>
            t.car === d.car &&
            t.date === d.date &&
            t.km === d.km &&
            t.litres === Number(d.litres),
        ) &&
        !confirm('Diese Tankung ist bereits erfasst. Trotzdem speichern?')
      )
        return;
      if (!Number.isInteger(d.km) || d.km <= 0)
        throw Error('Bitte den Kilometerstand in ganzen Kilometern eingeben.');
      if (lastKm.value && d.km <= lastKm.value) {
        const reason =
          d.km === lastKm.value
            ? 'entspricht dem bisherigen Stand'
            : 'liegt unter dem bisherigen Stand';
        if (
          !confirm(
            'Der eingegebene Kilometerstand (' +
              fmt(d.km) +
              ' km) ' +
              reason +
              ' von ' +
              fmt(lastKm.value) +
              ' km. Tankung trotzdem speichern?',
          )
        )
          return;
      }
      if (
        lastKm.value &&
        d.km - lastKm.value > 5000 &&
        !confirm(
          'Das sind ' +
            fmt(d.km - lastKm.value) +
            ' km mehr als der bisherige Stand von ' +
            fmt(lastKm.value) +
            ' km. Tankung trotzdem speichern?',
        )
      )
        return;
    }
    await save(k, value());
    emit('close');
  });
}
function calc() {
  run(async () => {
    if (!end.value || !d.start || end.value < d.start)
      throw Error('Stichtag und Startdatum prüfen.');
    d.opening = price(amount(known.value) - net(d, end.value));
  });
}
</script>
<template>
  <div class="overlay">
    <form class="sheet" @submit.prevent="submit">
      <div class="line">
        <h2>
          {{
            k === 'cars'
              ? item
                ? 'Fahrzeug bearbeiten'
                : 'Fahrzeug anlegen'
              : singular[k]
          }}
        </h2>
        <button type="button" aria-label="Schließen" @click="cancel">
          <X />
        </button>
      </div>
      <template v-if="paired(d)"
        ><p>
          Umbuchung{{
            partnerOf ? ' mit ' + name('accounts', partnerOf.account) : ''
          }}. Löschen entfernt beide Seiten.
        </p>
        <button
          v-if="dissolvable"
          type="button"
          :disabled="busy"
          @click="dissolve"
        >
          Umbuchung lösen
        </button>
        <b
          >{{ date(d.date) }} · {{ euro(item!.amount) }} ·
          {{ name('accounts', d.account) }}</b
        >
        <span
          >{{ d.name
          }}{{ d.category ? ' · ' + name('categories', d.category) : '' }}</span
        >
        <label
          >Verwendungszweck<textarea
            readonly
            :value="d.note"
            rows="4"
          ></textarea>
        </label>
      </template>
      <TransferLink
        v-else-if="linking"
        :tx="item!"
        @close="linking = false"
        :done="() => finish('Umbuchung gespeichert')"
      />
      <template v-else>
        <button
          v-if="k === 'tx' && item"
          type="button"
          :disabled="busy"
          @click="startLink"
        >
          Als Umbuchung zuordnen
        </button>
        <div class="grid">
          <template v-for="[n, l, t] in form" :key="n">
            <h3 v-if="k === 'cars' && n === 'vin'" class="wide">
              Technische Daten
            </h3>
            <h3 v-if="k === 'cars' && n === 'bought'" class="wide">
              Anschaffung und Kosten
            </h3>
            <template v-if="k === 'tx' && n === 'category'">
              <small class="wide" v-if="legacy"
                >Bisherige Zuordnung zur Prüfung · {{ legacy }}</small
              >
              <CategoryFields v-model="d.category" :extra="locked" required />
            </template>
            <div v-else-if="t === 'supplier'" class="wide stack">
              <label v-if="!addingSupplier"
                >Lieferant<select v-model="d.name" required>
                  <option value="" disabled>Lieferant auswählen</option>
                  <option v-for="s in suppliers" :key="s" :value="s">
                    {{ s }}
                  </option>
                </select></label
              >
              <label v-else
                >Neuer Lieferant<input
                  v-model="d.name"
                  maxlength="2000"
                  required
                  placeholder="Name des Lieferanten"
              /></label>
              <button type="button" @click="toggleSupplier">
                {{
                  addingSupplier ? 'Zurück zur Auswahl' : '+ Neuer Lieferant'
                }}
              </button>
              <small v-if="addingSupplier"
                >Der Name wird mit der Bestellung gespeichert und steht dann in
                der Auswahl bereit.</small
              >
            </div>
            <label
              v-else
              :class="{
                check: t === 'check',
                wide:
                  (k === 'tx' && n === 'amount') ||
                  [
                    'name',
                    'savings',
                    'vin',
                    'prCodes',
                    'note',
                    'variants',
                    'info',
                  ].includes(n),
              }"
            >
              <span>{{ l }}{{ t === 'money' ? ' (€)' : '' }}</span>
              <input v-if="t === 'check'" type="checkbox" v-model="d[n]" />
              <select
                v-else-if="records[t]"
                :disabled="!!accountId && n === 'account' && !item"
                v-model="d[n]"
              >
                <option value="">
                  {{
                    n === 'savings'
                      ? 'Automatisch bei eindeutigem Sparkonto'
                      : 'Auswählen'
                  }}
                </option>
                <option
                  v-for="x in n === 'to'
                    ? transferPartners(d.account)
                    : records[t].filter(
                        (x) => n !== 'savings' || x.id !== d.id,
                      )"
                  :value="x.id"
                >
                  {{ title(t, x) }}
                </option>
              </select>
              <select v-else-if="t === 'part-kind'" v-model="d[n]">
                <option value="">
                  Automatisch ({{
                    serviceKinds[guessKind(d.name)] || 'kein Serviceteil'
                  }})
                </option>
                <option v-for="(l, s) in serviceKinds" :key="s" :value="s">
                  {{ l }}
                </option>
                <option value="none">Kein Serviceteil</option>
              </select>
              <select v-else-if="t === 'type'" v-model="d[n]">
                <option
                  v-for="s in ['Wartung', 'Service', 'Reparatur', 'Pickerl']"
                >
                  {{ s }}
                </option>
              </select>
              <input
                v-else-if="t === 'num'"
                type="number"
                :step="newFill && n === 'km' ? 1 : 'any'"
                :min="
                  k === 'fuel' && n === 'km' && (newFill || item?.km) ? 1 : 0
                "
                :required="newFill && n === 'km'"
                :placeholder="
                  newFill && n === 'km' && lastKm
                    ? 'Bisher ' + fmt(lastKm) + ' km'
                    : undefined
                "
                v-model.number="d[n]"
              />
              <template v-else-if="n === 'parent'">
                <input list="category-roots" required v-model="d.parent" />
                <datalist id="category-roots">
                  <option
                    v-for="root in new Set(
                      activeCategories.map((c) => c.parent),
                    )"
                    :value="root"
                  />
                </datalist>
              </template>
              <textarea
                v-else-if="k === 'tx' && n === 'note'"
                v-model="d[n]"
                rows="4"
                maxlength="32767"
                spellcheck="false"
              ></textarea>
              <textarea
                v-else-if="n === 'prCodes'"
                rows="3"
                maxlength="2000"
                spellcheck="false"
                placeholder="z. B. 1BA, 1ZE, 8T2"
                v-model="d[n]"
              ></textarea>
              <input
                v-else
                :type="['date', 'month'].includes(t) ? t : 'text'"
                v-model="d[n]"
                :required="['name', 'date', 'start', 'amount'].includes(n)"
              /> </label
          ></template>
        </div>
        <div v-if="newFill && due.length" class="sub">
          <strong>Wartung bald fällig</strong>
          <small
            v-for="s in due"
            :key="s.id"
            class="purpose"
            :class="{ warn: s.overdue }"
            >{{ s.text }}</small
          >
        </div>
        <details v-if="k === 'accounts'">
          <summary>Anfangssaldo berechnen</summary>
          <p>Alle Buchungen einschließlich Stichtag müssen vollständig sein.</p>
          <label>Stichtag<input type="date" v-model="end" /></label
          ><label>Endsaldo laut Bank (€)<input v-model="known" /></label
          ><button type="button" @click="calc">Berechnen</button
          ><b> Vorschlag {{ d.opening }} €</b>
        </details>
        <template v-if="k === 'parts'">
          <div class="line">
            <h3>Alternativen</h3>
            <button
              type="button"
              @click="d.alternatives.push({ maker: '', number: '' })"
            >
              <Plus />Alternative
            </button>
          </div>
          <label v-if="item?.variants"
            >Bisherige Angaben<input v-model="d.variants"
          /></label>
          <div class="sub" v-for="(a, i) in d.alternatives" :key="keyFor(a)">
            <div class="grid">
              <Maker :names="makers" v-model="a.maker" /><label
                >Zubehörnummer<input v-model="a.number"
              /></label>
              <label class="wide"
                >Hinweis<input
                  v-model="a.note"
                  maxlength="200"
                  placeholder="z. B. Aktivkohle, bessere Filterleistung"
              /></label>
            </div>
            <button type="button" @click="d.alternatives.splice(i, 1)">
              Alternative entfernen
            </button>
          </div>
          <details :open="d.contents.length > 0">
            <summary>
              Inhalt des Sets{{
                d.contents.length ? ' (' + d.contents.length + ')' : ''
              }}
            </summary>
            <div class="stack">
              <div class="sub" v-for="(x, i) in d.contents" :key="keyFor(x)">
                <div class="grid">
                  <label class="wide">Benennung<input v-model="x.name" /></label
                  ><label>Abmessung<input v-model="x.size" /></label
                  ><label
                    >Stückzahl<input
                      v-model.number="x.qty"
                      type="number"
                      min="0"
                      step="any" /></label
                  ><label class="wide"
                    >OEM-Nummer der Schraube<input v-model="x.oem"
                  /></label>
                </div>
                <button type="button" @click="d.contents.splice(i, 1)">
                  Aus dem Set entfernen
                </button>
              </div>
              <button
                type="button"
                @click="
                  d.contents.push({ name: '', size: '', oem: '', qty: 1 })
                "
              >
                <Plus />Schraube oder Mutter
              </button>
            </div>
          </details>
          <template v-if="item">
            <MergeParts
              v-if="!d.screws.length"
              :part="item"
              :clean="() => original === JSON.stringify(d)"
              @merged="
                message = $event;
                emit('close');
              "
            />
            <LinkOrders
              :part="item"
              :clean="() => original === JSON.stringify(d)"
              @linked="
                message = $event;
                emit('close');
              "
            />
            <strong class="best-price">{{ recommendation(d.id) }}</strong>
            <div class="line">
              <h3>Einkäufe ({{ purchases.length }})</h3>
              <button type="button" @click="purchase()">
                Einkauf erfassen
              </button>
            </div>
            <div class="sub" v-for="a in purchases">
              <strong>{{ a.dealer }} · {{ date(a.date) }}</strong>
              <p>
                {{ a.maker }} {{ a.number }} · {{ fmt(a.qty) }} ×
                {{ euro(a.price) }}
              </p>
              <button type="button" @click="purchase(a.orderId)">
                Bestellung öffnen {{ a.invoice }}
              </button>
            </div>
            <p
              v-for="p in records.parts.filter((p) => p.screws.includes(d.id))"
            >
              Im Set {{ title('parts', p) }}
            </p></template
          >
          <h3>Fahrzeugzuordnung</h3>
          <label class="check" v-for="c in records.cars"
            ><input type="checkbox" v-model="d.cars" :value="c.id" />{{
              c.name
            }}</label
          >
          <details v-if="d.screws.length">
            <summary>Verknüpfte Schrauben</summary>
            <label
              class="check"
              v-for="x in records.parts.filter(
                (p) =>
                  p.id !== d.id && /schraub/i.test(p.name) && !p.screws.length,
              )"
              ><input type="checkbox" v-model="d.screws" :value="x.id" />{{
                title('parts', x)
              }}</label
            >
          </details></template
        >
        <template v-if="d.items">
          <div class="line">
            <h3>Positionen</h3>
            <button v-if="k === 'orders'" type="button" @click="line()">
              <Plus />Position
            </button>
          </div>
          <template v-if="k === 'service'"
            ><div class="bar">
              <button v-for="p in quick" type="button" @click="line(p.id)">
                {{ p.name }}
              </button>
            </div>
            <details>
              <summary>Ersatzteile hinzufügen</summary>
              <input
                placeholder="OEM, Name oder Hersteller"
                v-model="filter"
              /><label class="check"
                ><input v-model="assigned" type="checkbox" />Nur zugeordnete
                Teile</label
              >
              <div class="choices">
                <button type="button" v-for="p in stock" @click="line(p.id)">
                  {{ title('parts', p) }} · {{ fmt(p.stock) }} {{ p.unit }}
                </button>
              </div>
            </details></template
          >
          <div class="sub" v-for="(x, i) in d.items" :key="keyFor(x)">
            <div class="line">
              <b
                >{{ Number(i) + 1 }} ·
                {{ x.part ? name('parts', x.part) : 'Freie Position' }}</b
              ><button
                type="button"
                @click="d.items.splice(i, 1)"
                aria-label="Position entfernen"
              >
                <Trash2 />
              </button>
            </div>
            <template v-if="k === 'orders'"
              ><label
                >Artikel<select v-model="x.part" @change="choosePart(x)">
                  <option value="">Nur in der Bestellung</option>
                  <option v-for="p in records.parts" :value="p.id">
                    {{ title('parts', p) }}
                  </option>
                </select></label
              >
              <small v-if="x.part" class="best-price">{{
                recommendation(x.part)
              }}</small>
              <label v-if="x.part"
                >Fahrzeug<select v-model="x.car">
                  <option value="">Lager</option>
                  <option v-for="c in records.cars" :value="c.id">
                    {{ c.name }}
                  </option>
                </select></label
              >
              <div v-else class="grid">
                <label
                  >Artikelname<input
                    v-model="x.name"
                    required
                    @input="x.car = ''" /></label
                ><label
                  >Für wen?<input v-model="x.friend" @input="x.car = ''"
                /></label>
              </div>
              <label v-if="find('parts', x.part)?.alternatives?.length"
                >Alternative übernehmen<select
                  @change="chooseVariant(x, $event)"
                >
                  <option>Auswählen</option>
                  <option v-for="a in find('parts', x.part)?.alternatives">
                    {{ choiceText(a) }}
                  </option>
                </select></label
              >
              <div class="grid">
                <Maker :names="makers" v-model="x.maker" />
                <label>Zubehörnummer<input v-model="x.number" /></label></div
            ></template>
            <label
              v-else-if="
                choices(find('parts', x.part)).length > 1 || x.maker || x.number
              "
              >Verbaut<select @change="chooseInstalled(x, $event)">
                <option>
                  {{
                    (x.maker || x.number) &&
                    !choices(find('parts', x.part)).some((a) =>
                      isInstalled(x, a),
                    )
                      ? choiceText(x)
                      : 'Nicht angegeben'
                  }}
                </option>
                <option
                  v-for="a in choices(find('parts', x.part))"
                  :selected="isInstalled(x, a)"
                >
                  {{ choiceText(a) }}
                </option>
              </select></label
            >
            <div class="grid">
              <label
                >Menge<input
                  v-model.number="x.qty"
                  type="number"
                  min="0.001"
                  step="any"
                  required /></label
              ><label
                >Einzelpreis (€)<input v-model="x.price" required
              /></label>
            </div></div
        ></template>
        <b v-if="d.items || k === 'fuel'">Gesamt {{ total }}</b>
      </template>
      <div v-if="!linking" class="line">
        <button
          type="button"
          v-if="item"
          :disabled="busy"
          class="negative"
          @click="
            run(async () => {
              await remove(k, d);
              emit('close');
            })
          "
        >
          Löschen</button
        ><button type="button" @click="cancel">Abbrechen</button
        ><button v-if="!paired(d)" class="primary" :disabled="busy">
          Speichern
        </button>
      </div>
    </form>
  </div>
</template>
