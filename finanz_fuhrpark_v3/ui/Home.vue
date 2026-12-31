<script setup lang="ts">
import { computed, ref } from 'vue';
import {
  Fuel,
  Wrench,
  Plus,
  ChevronRight,
  ShoppingCart,
  CarFront,
  Pencil,
  ArrowLeftRight,
} from '@lucide/vue';
import {
  type Row,
  records,
  selected,
  unlocked,
  section,
  euro,
  fmt,
  today,
  date,
  sum,
  paired,
  net,
  km,
  cost,
  name,
  title,
  find,
  distance,
} from './model';
import { filters, installedFilters, partsPreset } from './parts';
import Shop from './Shop.vue';
import Editor from './Editor.vue';
const emit = defineEmits<{ openAccount: [id: string] }>();
import { onBack } from './back';
onBack(() => {
  if (unlocked.value || section.value !== 'home') return false;
  const details = document.querySelector<HTMLDetailsElement>(
    '.vehicle-data[open]',
  );
  if (details) {
    details.open = false;
    return true;
  }
  if (selected.value) {
    selected.value = '';
    return true;
  }
  return false;
});
const editingCar = ref<Row>();
function showParts(car: string, kind: string) {
  selected.value = car;
  partsPreset.value = { kind, car: true };
  section.value = 'parts';
}
const installed = computed(
  () => new Map(cars.value.map((c) => [c.id, installedFilters(c.id)])),
);
function since(f: { source: string; date: string; km: number }, c: Row) {
  if (f.source === 'fits') return 'Zugeordnet, Einbau noch nicht erfasst';
  if (f.source === 'order')
    return 'Verbaut laut Bestellung vom ' + date(f.date);
  const driven = f.km ? km(c) - f.km : 0;
  return (
    'Eingebaut am ' +
    date(f.date) +
    (f.km ? ' bei ' + fmt(f.km) + ' km' : '') +
    (driven > 0 ? ' · seither ' + fmt(driven) + ' km' : '')
  );
}
const edit = ref(''),
  year = ref(''),
  show = ref('running');
const shortage = computed(() =>
  records.parts.filter((p) => p.stock < p.minimum),
);
const cars = computed(() =>
  records.cars.filter((c) => !selected.value || c.id === selected.value),
);
const period = (t: Row) => !year.value || t.date.startsWith(year.value);
const ledger = computed(() =>
  records.tx.filter((t) => !paired(t) && period(t)),
);
const total = computed(() =>
  sum(records.accounts, (a) =>
    a.start > today() ? 0 : a.opening + net(a, today()),
  ),
);
const years = computed(() =>
  Array.from(
    new Set([
      today().slice(0, 4),
      ...[...records.tx, ...records.fuel, ...records.service].map((t) =>
        t.date.slice(0, 4),
      ),
      ...records.cars.map((c) => c.bought.slice(0, 4)).filter(Boolean),
    ]),
  )
    .sort()
    .reverse(),
);
import CategoryView from './CategoryView.vue';
function insurance(c: Row) {
  if (!c.insurance || !c.plate) return 0;
  const group = records.cars.filter((x) => x.plate === c.plate && x.insurance);
  const ids = new Set(
    records.matches.filter((m) => m.target === c.plate).map((m) => m.tx),
  );
  const value = -sum(
    ledger.value.filter((t) => ids.has(t.id)),
    (t) => t.amount,
  );
  return (
    Math.floor(value / group.length) +
    (group.indexOf(c) < value % group.length ? 1 : 0)
  );
}
function previous(c: Row) {
  return records.service
    .filter((x) => x.car === c.id)
    .sort((a, b) => b.date.localeCompare(a.date))
    .slice(0, 4);
}
function expense(c: Row) {
  const fuel = records.fuel
    .filter((t) => t.car === c.id && period(t))
    .sort((a, b) => a.km - b.km);
  const service = records.service.filter((t) => t.car === c.id && period(t));
  const rate = (age: number) =>
    age < 1 ? 0.2 : age < 4 ? 0.12 : age < 9 ? 0.08 : 0.04;
  let price = c.price,
    loss = 0;
  if (c.bought && c.year)
    for (
      let y = Number(c.bought.slice(0, 4));
      y <= Number(today().slice(0, 4));
      y++
    ) {
      const amount = Math.round(price * rate(y - c.year));
      price -= amount;
      if (!year.value || +year.value === y) loss += amount;
    }
  const running = sum(service, cost) + (c.fuel ? sum(fuel, cost) : 0);
  const purchase =
    show.value === 'cash' && (!year.value || c.bought.startsWith(year.value))
      ? c.price
      : show.value === 'loss'
        ? loss
        : 0;
  const first = fuel.findIndex((t) => t.full),
    last = fuel.map((t) => t.full).lastIndexOf(true);
  const avg =
    first >= 0 && last > first && fuel[last].km > fuel[first].km
      ? (100 * sum(fuel.slice(first + 1, last + 1), (t) => t.litres)) /
        (fuel[last].km - fuel[first].km)
      : 0;
  return {
    fuel: c.fuel ? sum(fuel, cost) : 0,
    service: sum(service, cost),
    total: running + purchase,
    avg,
    distance: distance(c.id, year.value),
    purchase,
  };
}
</script>
<template>
  <template v-if="unlocked">
    <h1>Finanzen</h1>
    <div class="hero">
      <small>Kontostand heute · alle Konten</small>
      <h1>{{ euro(total) }}</h1>
      <button v-if="!records.accounts.length" @click="edit = 'accounts'">
        <Plus />Erstes Konto anlegen
      </button>
      <div v-else class="bar">
        <button @click="edit = 'tx'"><Plus /> Buchung</button
        ><button @click="edit = 'transfer'">
          <ArrowLeftRight /> Umbuchung
        </button>
      </div>
    </div>
    <div class="rail">
      <button v-for="a in records.accounts" @click="emit('openAccount', a.id)">
        {{ a.name
        }}<b>{{ euro(a.start > today() ? 0 : a.opening + net(a, today())) }}</b>
      </button>
    </div>
    <label
      >Auswertungszeitraum<select v-model="year">
        <option value="">Alle Jahre</option>
        <option v-for="y in years">{{ y }}</option>
      </select></label
    >
    <div class="grid">
      <div class="card">
        <small>Einnahmen</small
        ><b class="positive">{{
          euro(
            sum(
              ledger.filter((t) => t.amount > 0),
              (t) => t.amount,
            ),
          )
        }}</b>
      </div>
      <div class="card">
        <small>Ausgaben</small
        ><b class="negative">{{
          euro(
            sum(
              ledger.filter((t) => t.amount < 0),
              (t) => t.amount,
            ),
          )
        }}</b>
      </div>
    </div>
    <CategoryView :year="year" />
    <h2>Versicherung nach Fahrzeug</h2>
    <p>Je Kennzeichen gleichmäßig auf die aktivierten Fahrzeuge verteilt.</p>
    <div class="list">
      <div
        class="row"
        v-for="c in records.cars.filter((x) => x.insurance && x.plate)"
      >
        <span
          >{{ c.name }}<small>{{ name('plates', c.plate) }}</small></span
        ><b>{{ euro(insurance(c)) }}</b>
      </div>
    </div>
  </template>
  <Shop v-else-if="section === 'shop'" :parts="shortage" />
  <template v-else-if="section === 'stats'"
    ><h1>Fahrzeugkosten</h1>
    <div class="grid">
      <label
        >Zeitraum<select v-model="year">
          <option value="">Alle Jahre</option>
          <option v-for="y in years">{{ y }}</option>
        </select></label
      ><label
        >Anschaffung<select v-model="show">
          <option value="running">Laufende Kosten</option>
          <option value="cash">Mit Kaufpreis</option>
          <option value="loss">Mit Wertverlust</option>
        </select></label
      >
    </div>
    <p>
      Versicherungsbuchungen sind nur unter Finanzen sichtbar. Die Strecke
      ergibt sich aus den Kilometerständen der Tankungen. Ohne vorherigen Stand
      zählt die eingetragene Strecke.
    </p>
    <p v-if="show === 'loss'">
      Schätzung je Kalenderjahr ab Kauf auf Basis des Restwerts. Im Baujahr 20
      %, bis drei Jahre 12 %, bis acht Jahre 8 %, danach 4 %. Baujahr und
      Kaufdatum erforderlich.
    </p>
    <div class="card stack" v-for="c in cars">
      <h2>{{ c.name }}</h2>
      <div class="line">
        Kraftstoff <b>{{ euro(expense(c).fuel) }}</b>
      </div>
      <div class="line">
        Werkstatt <b>{{ euro(expense(c).service) }}</b>
      </div>
      <div class="line" v-if="show !== 'running'">
        {{ show === 'loss' ? 'Wertverlust' : 'Kaufpreis' }}
        <b>{{ euro(expense(c).purchase) }}</b>
      </div>
      <div class="line">
        <strong>Summe</strong><strong>{{ euro(expense(c).total) }}</strong>
      </div>
      <small v-if="expense(c).distance"
        >{{ fmt(expense(c).distance) }} km ·
        {{ fmt(expense(c).total / 100 / expense(c).distance) }} €/km</small
      ><small v-if="expense(c).avg && c.fuel"
        >{{ fmt(expense(c).avg) }} l/100 km zwischen Volltankungen</small
      >
    </div></template
  >
  <template v-else>
    <div class="line">
      <h1>Fuhrpark</h1>
      <button class="primary" @click="edit = 'cars'">
        <Plus /> Fahrzeug anlegen
      </button>
    </div>
    <div v-if="records.cars.length" class="vehicle-picker">
      <button
        :class="{ chosen: !selected }"
        :aria-pressed="!selected"
        @click="selected = ''"
      >
        <CarFront />Alle Fahrzeuge ({{ records.cars.length }})
      </button>
      <button
        v-for="c in records.cars"
        :key="c.id"
        :aria-pressed="c.id === selected"
        :class="{ chosen: c.id === selected }"
        @click="selected = c.id"
      >
        <span
          >{{ c.name
          }}<small>{{
            c.plate ? name('plates', c.plate) : fmt(km(c)) + ' km'
          }}</small></span
        >
      </button>
    </div>
    <div v-if="!cars.length" class="card">
      <h2>Noch kein Fahrzeug</h2>
      <p>Lege ein Fahrzeug an, um mit der Wartungshistorie zu beginnen.</p>
    </div>
    <article v-for="c in cars" :key="c.id" class="stack vehicle">
      <div class="hero">
        <div class="line">
          <div>
            <small
              >{{ c.plate ? name('plates', c.plate) : 'Ohne Kennzeichen' }} ·
              {{ c.year || 'Baujahr offen' }}</small
            >
            <h2>{{ c.name }}</h2>
          </div>
          <button
            @click="
              editingCar = c;
              edit = 'cars';
            "
          >
            <Pencil />Bearbeiten
          </button>
        </div>
        <div class="line">
          <strong>{{ fmt(km(c)) }} km</strong
          ><b :class="{ warn: c.picker && c.picker < today().slice(0, 7) }"
            >Pickerl {{ date(c.picker) }}</b
          >
        </div>
        <details class="vehicle-data">
          <summary>Technische Daten</summary>
          <dl class="grid">
            <div class="wide">
              <dt>Fahrgestellnummer (FIN)</dt>
              <dd>{{ c.vin || '–' }}</dd>
            </div>
            <div>
              <dt>Motorcode</dt>
              <dd>{{ c.engineCode || '–' }}</dd>
            </div>
            <div>
              <dt>Getriebecode</dt>
              <dd>{{ c.gearboxCode || '–' }}</dd>
            </div>
            <div>
              <dt>Lacknummer</dt>
              <dd>{{ c.paintCode || '–' }}</dd>
            </div>
            <div class="wide">
              <dt>PR-Nummern</dt>
              <dd>{{ c.prCodes || '–' }}</dd>
            </div>
          </dl>
        </details>
      </div>
      <div class="grid">
        <button
          class="primary"
          v-if="c.fuel"
          @click="
            selected = c.id;
            edit = 'fuel';
          "
        >
          <Fuel />Tanken</button
        ><button
          class="primary"
          @click="
            selected = c.id;
            edit = 'service';
          "
        >
          <Wrench />Wartung
        </button>
      </div>
      <details class="card filters" :open="!!selected">
        <summary>Verbaute Filter</summary>
        <div class="list">
          <button
            v-for="f in installed.get(c.id)"
            :key="f.kind"
            class="row"
            @click="showParts(c.id, f.kind)"
          >
            <span
              ><small>{{ filters[f.kind] }}</small
              ><strong v-if="f.source">{{ f.title }}</strong
              ><small>{{
                f.source ? since(f, c) : 'Noch nicht erfasst'
              }}</small></span
            ><ChevronRight />
          </button>
        </div>
        <button @click="showParts(c.id, 'all')">
          Serviceteile für dieses Fahrzeug <ChevronRight />
        </button>
      </details>
      <div class="line">
        <h3>Letzte Arbeiten</h3>
        <button
          @click="
            selected = c.id;
            section = 'service';
          "
        >
          Alle <ChevronRight />
        </button>
      </div>
      <div class="list">
        <div class="row" v-for="s in previous(c)">
          <span
            ><strong>{{ s.name }}</strong
            ><small>{{ date(s.date) }} · {{ fmt(s.km) }} km</small>
            <small v-if="s.next || s.nextKm"
              >Nächster Termin {{ date(s.next) }}
              {{ s.nextKm ? ' · ' + fmt(s.nextKm - km(c)) + ' km' : '' }}</small
            ></span
          ><b>{{ euro(cost(s)) }}</b>
        </div>
        <p v-if="!previous(c).length">Noch keine Wartungen erfasst.</p>
      </div>
    </article>
    <button @click="section = 'shop'">
      <ShoppingCart />{{ shortage.length }} Artikel unter Mindestbestand
    </button></template
  >
  <Editor
    v-if="edit"
    :kind="edit"
    :item="editingCar"
    @close="
      edit = '';
      editingCar = undefined;
    "
  />
</template>
<style scoped>
.filters {
  padding: 8px 18px;
}
.filters .list {
  margin: 4px 0 12px;
}
.filters .row {
  padding: 10px 14px;
}
.filters > button {
  width: 100%;
  margin-bottom: 10px;
}
</style>
