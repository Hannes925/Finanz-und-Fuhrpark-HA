<script setup lang="ts">
import OrderSheet from './OrderSheet.vue'
import { computed, ref, watch } from 'vue'
import {
  Fuel,
  Wrench,
  Plus,
  ChevronRight,
  Search,
  CarFront,
  Package,
  ShoppingCart,
  ChartColumn,
} from '@lucide/vue'
import {
  type State,
  type Order,
  type Workspace,
  type Fuel as Fill,
  number,
  money,
  date,
  match,
  newest,
  today,
  uid,
} from './domain'
const props = defineProps<{ data: State; api: Workspace }>()
const picked = defineModel<string>()
const emit = defineEmits<{
  tools: [section: string, id?: string, action?: string, target?: string]
  save: [d: State, done: () => void]
}>()
const f = computed(() => props.data.fleet)
const car = computed(
  () => f.value.cars.find((c) => c.id === picked.value) || f.value.cars[0],
)
const id = computed(() => car.value?.id)
const sections = [
  'Übersicht',
  'Tanken',
  'Wartung',
  'Ersatzteile',
  'Bestellungen',
  'Kosten',
]
const icons = [CarFront, Fuel, Wrench, Package, ShoppingCart, ChartColumn]
const tab = ref(0),
  limit = ref(40),
  q = ref(''),
  assigned = ref(false),
  year = ref('all'),
  mode = ref('cash')
const fuels = computed(() =>
  newest(f.value.fuel.filter((t) => t.car === id.value)),
)
const service = computed(() =>
  newest(f.value.service.filter((t) => t.car === id.value)),
)
const plans = computed(() => f.value.plans.filter((t) => t.car === id.value))
const parts = computed(() =>
  f.value.parts.filter(
    (p) =>
      (!assigned.value || p.cars?.includes(id.value)) &&
      match(
        q.value,
        p.name,
        p.number,
        p.category,
        p.oemAliases,
        JSON.stringify(p.variants),
      ),
  ),
)
const orders = computed(() => {
  if (!props.data.fleet.orders) return []
  return newest(props.api.orders()).filter((o) =>
    match(q.value, o.number, o.dealer, o.date),
  )
})
const stats = computed(
  () => car.value && props.api.overview(id.value, year.value, mode.value),
)
const years = computed(() =>
  Array.from(
    new Set([
      today().slice(0, 4),
      ...fuels.value.map((v) => v.date.slice(0, 4)),
      ...service.value.map((v) => v.date.slice(0, 4)),
      ...props.data.tx.map((t) => t.date.slice(0, 4)),
    ]),
  )
    .sort()
    .reverse(),
)
const count = computed(
  () =>
    [
      0,
      fuels.value.length,
      service.value.length,
      parts.value.length,
      orders.value.length,
    ][tab.value],
)
const detail = ref<Order>()
const fill = ref<Fill>(),
  err = ref('')
const picker = computed(() => car.value?.picker?.slice(0, 7))
const overdue = computed(
  () => picker.value && picker.value < today().slice(0, 7),
)
function tool(s: string, action?: string, target?: string) {
  emit('tools', s, id.value, action, target)
}
function tank() {
  fill.value = {
    id: uid(),
    date: today(),
    km: car.value.km,
    litres: 0,
    price: 0,
    trip: null,
    full: true,
    car: id.value,
    note: '',
  }
  err.value = ''
}
function submit() {
  const v = fill.value!
  if (!(v.litres > 0 && v.price > 0 && Number.isInteger(v.km) && v.km >= 0)) {
    err.value = 'Bitte Menge, Preis und Kilometerstand prüfen.'
    return
  }
  if (
    fuels.value.some(
      (x) => x.date === v.date && x.km === v.km && x.litres === v.litres,
    )
  ) {
    err.value = 'Diese Tankung ist bereits erfasst.'
    return
  }
  if (
    v.km < car.value.km &&
    !confirm(
      'Der Kilometerstand liegt unter dem aktuellen Wert. Historische Tankung speichern?',
    )
  )
    return
  const d = structuredClone(props.data)
  d.fleet.fuel.push({ ...v })
  d.fleet.cars.find((x) => x.id === v.car)!.km = Math.max(car.value.km, v.km)
  emit('save', d, () => (fill.value = undefined))
}
watch([tab, id], () => {
  q.value = ''
  limit.value = 40
  year.value = 'all'
})
</script>
<template>
  <div class="line">
    <h1>Fuhrpark</h1>
    <button @click="tool('Fahrzeuge', 'newCar')"><Plus /> Fahrzeug</button>
  </div>
  <div class="rail" v-if="car">
    <button
      v-for="c in f.cars"
      :class="{ chosen: c.id === id }"
      @click="picked = c.id"
    >
      <b>{{ c.name }}</b
      ><small>{{ c.archived ? 'Archiv · ' : '' }}{{ number(c.km) }} km</small>
    </button>
  </div>
  <div v-else class="card">
    <h2>Dein erstes Fahrzeug</h2>
    <p>Lege ein Fahrzeug an, um Tankungen, Wartungen und Kosten zu erfassen.</p>
    <button @click="tool('Fahrzeuge', 'newCar')" class="primary">
      Fahrzeug anlegen
    </button>
  </div>
  <div class="tabs">
    <button
      v-for="(s, i) in sections"
      :class="{ chosen: tab === i }"
      @click="tab = i"
      :disabled="!car && ![0, 3, 4].includes(i)"
    >
      <component :is="icons[i]" />{{ s }}
    </button>
  </div>
  <template v-if="tab === 0 && car">
    <section class="hero">
      <small
        >{{ car.plate || 'Fahrzeug' }}
        {{ car.buildYear ? ' · Baujahr ' + car.buildYear : '' }}</small
      >
      <h2>{{ car.name }}</h2>
      <div class="line">
        <strong>{{ number(car.km) }} km</strong
        ><button @click="tool('Fahrzeuge', 'editCar')">
          Bearbeiten <ChevronRight />
        </button>
      </div>
      <div class="line">
        <button
          :class="{ warn: overdue }"
          @click="tool('Fahrzeuge', 'pickerDone')"
        >
          Pickerl · {{ date(picker) }} {{ overdue ? 'überfällig' : '' }}</button
        ><button @click="tool('Kennzeichen')">Kennzeichen</button>
      </div>
    </section>
    <div class="grid">
      <button
        class="primary"
        v-if="car.costFlags?.fuel !== false"
        @click="tank"
      >
        <Fuel /> Tanken</button
      ><button class="primary" @click="tool('Wartung', 'newService')">
        <Wrench /> Wartung
      </button>
    </div>
    <div class="line">
      <h2>Wartungsplan</h2>
      <button @click="tool('Wartung', 'newPlan')"><Plus /> Intervall</button>
    </div>
    <div class="list">
      <div class="row" v-for="v in plans">
        <span
          ><b>{{ v.name }}</b
          ><small>{{
            v.due ? 'Fällig am ' + date(v.due) : 'Nach Kilometerstand'
          }}</small></span
        ><b
          v-if="v.interval"
          :class="{ minus: v.lastKm + v.interval - car.km < 2000 }"
          >{{ number(v.lastKm + v.interval - car.km) }} km</b
        >
      </div>
      <p v-if="!plans.length">Noch keine Intervalle erfasst.</p>
    </div>
    <div class="line">
      <h2>Letzte Arbeiten</h2>
      <button @click="tab = 2">Alle <ChevronRight /></button>
    </div>
    <div class="list">
      <div class="row" v-for="v in service.slice(0, 3)">
        <span
          ><b>{{ v.name }}</b
          ><small>{{ date(v.date) }} · {{ number(v.km) }} km</small></span
        ><b>{{ money(v.cost) }}</b>
      </div>
      <p v-if="!service.length">Keine Arbeiten erfasst.</p>
    </div>
  </template>
  <template v-if="tab">
    <div class="line">
      <h2>{{ sections[tab] }}</h2>
      <button @click="tool(tab === 5 ? 'Kosten & Statistik' : sections[tab])">
        Alle Funktionen <ChevronRight />
      </button>
    </div>
    <div class="line" v-if="tab === 1">
      <button class="primary" @click="tank"><Plus /> Tankung</button
      ><button @click="tool('Tanken', 'fuelImport')">
        Tankliste importieren
      </button>
    </div>
    <div class="line" v-if="tab === 2">
      <button class="primary" @click="tool('Wartung', 'newService')">
        <Plus /> Wartung / Reparatur</button
      ><button @click="tool('Wartung', 'pickerDone')">Pickerl</button>
    </div>
    <div class="line" v-if="tab === 3">
      <button class="primary" @click="tool('Ersatzteile', 'newPart')">
        <Plus /> Ersatzteil</button
      ><button @click="tool('Einkaufsliste')">Einkaufsliste</button
      ><label class="check"
        ><input type="checkbox" v-model="assigned" />Nur zugeordnet</label
      >
    </div>
    <button
      v-if="tab === 4"
      class="primary"
      @click="tool('Bestellungen', 'newOrder')"
    >
      <Plus /> Bestellung
    </button>
    <div class="search" v-if="tab === 3 || tab === 4">
      <Search /><input
        v-model="q"
        :placeholder="
          tab === 3 ? 'OEM, Hersteller, Teilenummer' : 'Bestellnummer, Händler'
        "
      />
    </div>
    <div class="list" v-if="tab !== 5">
      <template v-if="tab === 1"
        ><button
          class="row"
          v-for="x in fuels.slice(0, limit)"
          @click="tool('Tanken', 'edit-fuel', x.id)"
        >
          <span
            ><b>{{ number(x.litres) }} l · {{ x.full ? 'Voll' : 'Teil' }}</b
            ><small
              >{{ date(x.date) }} · {{ number(x.km) }} km ·
              {{ number(x.price) }} €/l</small
            ></span
          ><b>{{ money(Math.round(x.litres * x.price * 100)) }}</b>
        </button></template
      >
      <template v-if="tab === 2"
        ><button
          class="row"
          v-for="x in service.slice(0, limit)"
          @click="tool('Wartung', 'edit-service', x.id)"
        >
          <span
            ><b>{{ x.name }}</b
            ><small>{{ date(x.date) }} · {{ number(x.km) }} km</small></span
          ><b>{{ money(x.cost) }}</b>
        </button></template
      >
      <template v-if="tab === 3"
        ><button
          class="row"
          v-for="x in parts.slice(0, limit)"
          @click="tool('Ersatzteile', 'oem-detail', x.id)"
        >
          <span
            ><b>{{ x.number || 'Ohne OEM-Nummer' }}</b
            ><small
              >{{ x.name }} · {{ x.variants?.length || 0 }} Alternativen</small
            ></span
          ><b :class="{ minus: x.stock < x.minStock }"
            >{{ number(x.stock) }} {{ x.unit }}</b
          >
        </button></template
      >
      <template v-if="tab === 4"
        ><button
          class="row"
          v-for="x in orders.slice(0, limit)"
          @click="detail = x"
        >
          <span
            ><b>{{ x.dealer }}</b
            ><small
              >{{ date(x.date) }} · {{ x.number }} ·
              {{ x.items.length }} Pos.</small
            ></span
          ><b>{{ money(x.total) }}</b>
        </button></template
      >
      <p v-if="!count">Keine Einträge vorhanden.</p>
    </div>
    <button v-if="count > limit" @click="limit += 100">Weitere anzeigen</button>
    <template v-if="tab === 5 && stats">
      <div class="grid">
        <label
          >Zeitraum<select v-model="year">
            <option value="all">Alle Jahre</option>
            <option v-for="y in years">{{ y }}</option>
          </select></label
        ><label
          >Berechnung<select v-model="mode">
            <option value="cash">Mit Kaufpreis</option>
            <option value="running">Laufend</option>
            <option value="depreciation">Mit Wertverlust</option>
          </select></label
        >
      </div>
      <div class="hero">
        <small>Gesamtkosten</small>
        <h1>{{ money(stats.total) }}</h1>
        <span
          >{{ number(stats.km) }} km
          {{
            stats.km
              ? ' · ' + number(stats.total / 100 / stats.km) + ' €/km'
              : ''
          }}</span
        >
      </div>
      <div class="list">
        <div class="row" v-for="[name, cost] in stats.rows">
          <span
            >{{ name
            }}<progress
              :value="Math.abs(cost)"
              :max="
                Math.max(1, ...stats.rows.map((r) => Math.abs(r[1])))
              " /></span
          ><b>{{ money(cost) }}</b>
        </div>
      </div>
    </template></template
  >
  <OrderSheet
    v-if="detail"
    :order="detail"
    :data="data"
    @close="detail = undefined"
    @edit="tool('Bestellungen', undefined, detail.id)"
  />
  <div class="overlay" v-if="fill">
    <form class="sheet" @submit.prevent="submit">
      <h2>Tankung</h2>
      <small>{{ car.name }}</small>
      <label>Datum<input type="date" v-model="fill.date" required /></label
      ><label
        >Kilometerstand<input
          type="number"
          inputmode="numeric"
          min="0"
          v-model.number="fill.km"
          required
      /></label>
      <div class="grid">
        <label
          >Liter<input
            type="number"
            inputmode="decimal"
            min="0.001"
            step="0.001"
            v-model.number="fill.litres"
            required /></label
        ><label
          >Preis pro Liter (€)<input
            type="number"
            inputmode="decimal"
            min="0.001"
            step="0.001"
            v-model.number="fill.price"
            required
        /></label>
      </div>
      <label class="check"
        ><input type="checkbox" v-model="fill.full" />Vollgetankt</label
      ><label>Notiz<input v-model="fill.note" /></label>
      <h2>{{ money(Math.round(fill.litres * fill.price * 100)) }}</h2>
      <p v-if="err">{{ err }}</p>
      <div class="line">
        <button type="button" @click="fill = undefined">Abbrechen</button
        ><button class="primary">Speichern</button>
      </div>
    </form>
  </div>
</template>
