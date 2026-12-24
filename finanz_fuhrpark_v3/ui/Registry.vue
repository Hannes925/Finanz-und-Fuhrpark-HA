<script setup lang="ts">
import CategoryFields from './CategoryFields.vue';
import { byCategory, activeCategories, catKey } from './model';
import { computed, ref, watch } from 'vue';
import {
  ArrowLeft,
  Upload,
  Settings,
  Plus,
  Search,
  SlidersHorizontal,
  ChevronRight,
} from '@lucide/vue';
import {
  records,
  suppliers,
  recommendation,
  supplierKey,
  selected,
  singular,
  label,
  fmt,
  date,
  today,
  euro,
  net,
  km,
  cost,
  title,
  name,
  variantText,
  amount,
  paired,
  sum,
  find,
  type Row,
  call,
  load,
  run,
  busy,
  save,
  message,
} from './model';
import Editor from './Editor.vue';
import Importer from './Importer.vue';
const props = defineProps<{ kind: string; accountId?: string }>();
const emit = defineEmits<{ openAccount: [id?: string]; back: [] }>();
const scope = computed(() =>
  props.accountId ? find('accounts', props.accountId) : undefined,
);
const importing = ref(false);
import { onBack } from './back';
onBack(() => {
  if (!importing.value) return false;
  importing.value = false;
  return true;
});
watch(scope, (x) => {
  if (props.accountId && !x) emit('back');
});

const k = props.kind;
const purchasePart = ref('');
const mainFilter = ref(''),
  missing = ref(false);
const supplier = ref('');
function purchase(orderId?: string) {
  purchasePart.value = item.value!.id;
  edit(orderId ? find('orders', orderId) : undefined, 'orders');
}
function closeEditor() {
  const part = purchasePart.value && find('parts', purchasePart.value);
  purchasePart.value = '';
  if (part) edit(part, 'parts');
  else editor.value = '';
}
const supplierParts = computed(() => {
  const ids = new Set<string>();
  if (supplier.value && k === 'parts')
    for (const o of records.orders)
      if (supplierKey(o.name) === supplier.value)
        for (const line of o.items) if (line.part) ids.add(line.part);
  return ids;
});
watch(suppliers, (items) => {
  if (!items.some((x) => supplierKey(x) === supplier.value))
    supplier.value = '';
});
const editor = ref(''),
  item = ref<Row>(),
  query = ref(''),
  account = ref(''),
  category = ref(''),
  from = ref(''),
  to = ref(''),
  low = ref(''),
  high = ref(''),
  exact = ref(false),
  assigned = ref(false),
  limit = ref(50),
  extra = ref(false),
  newCat = ref('');
function edit(x?: Row, kind = k) {
  item.value = x;
  editor.value = kind;
}
const bounds = computed(() => {
  try {
    const a = low.value ? amount(low.value) : -Infinity;
    return [
      a,
      exact.value && low.value
        ? a
        : high.value && !exact.value
          ? amount(high.value)
          : Infinity,
    ];
  } catch {
    return null;
  }
});
const list = computed(() =>
  records[k]
    .filter((x) => {
      if (
        supplier.value &&
        ((k === 'orders' && supplierKey(x.name) !== supplier.value) ||
          (k === 'parts' && !supplierParts.value.has(x.id)))
      )
        return false;
      if (
        k === 'tx' &&
        (!bounds.value ||
          x.amount < bounds.value[0] ||
          x.amount > bounds.value[1] ||
          (props.accountId
            ? x.account !== props.accountId
            : account.value && x.account !== account.value) ||
          (missing.value && (paired(x) || byCategory.value.has(x.category))) ||
          (mainFilter.value &&
            catKey(byCategory.value.get(x.category)?.parent || '') !==
              mainFilter.value) ||
          (category.value && x.category !== category.value))
      )
        return false;
      if (
        ['service', 'fuel'].includes(k) &&
        selected.value &&
        selected.value !== x.car
      )
        return false;
      if (k === 'parts' && assigned.value && !x.cars.includes(selected.value))
        return false;
      if (
        (from.value && x.date < from.value) ||
        (to.value && x.date > to.value)
      )
        return false;
      return [
        x.name,
        x.note,
        x.invoice,
        x.oem,
        x.aliases,
        x.info,
        variantText(x),
        k === 'orders'
          ? x.items
              .map((a: Row) =>
                [
                  a.name,
                  a.maker,
                  a.number,
                  a.friend,
                  a.part ? name('parts', a.part) : '',
                ].join(' '),
              )
              .join(' ')
          : '',
        x.type,
      ]
        .join(' ')
        .toLowerCase()
        .includes(query.value.toLowerCase().trim());
    })
    .sort((a, b) => (b.date || '').localeCompare(a.date || '')),
);
watch(list, () => (limit.value = 50));
function reset() {
  missing.value = false;
  mainFilter.value = '';
  query.value =
    account.value =
    category.value =
    from.value =
    to.value =
    low.value =
    high.value =
      '';
  exact.value = assigned.value = false;
}
function info(x: Row) {
  switch (k) {
    case 'accounts':
      return 'Start ' + date(x.start) + ' · ' + euro(x.opening);
    case 'tx':
      return [
        date(x.date),
        name('accounts', x.account),
        paired(x)
          ? 'Umbuchung' +
            (x.category ? ' · ' + name('categories', x.category) : '')
          : name('categories', x.category),
        x.date < find('accounts', x.account)?.start ? 'Vor Kontostart' : '',
      ]
        .filter(Boolean)
        .join(' · ');
    case 'cars':
      return [name('plates', x.plate), 'Pickerl ' + date(x.picker)].join(' · ');
    case 'fuel':
      return [
        date(x.date),
        fmt(x.km) + ' km',
        x.full ? 'Voll' : 'Teil',
        fmt(x.rate) + ' €/l',
      ].join(' · ');
    case 'service':
      return date(x.date) + ' · ' + fmt(x.km) + ' km · ' + x.type;
    case 'orders':
      return [date(x.date), x.invoice, x.items.length + ' Positionen'].join(
        ' · ',
      );
    case 'parts':
      return [x.cars.map((id: string) => name('cars', id)).join(', ')]
        .filter(Boolean)
        .join(' · ');
    case 'plates':
      return (
        records.cars
          .filter((c) => c.plate === x.id)
          .map((c) => c.name)
          .join(' · ') || 'Kein Fahrzeug'
      );
    default:
      return '';
  }
}
function right(x: Row) {
  if (k === 'accounts')
    return euro(x.start > today() ? 0 : x.opening + net(x, today()));
  if (k === 'cars') return fmt(km(x)) + ' km';
  if (k === 'parts') return fmt(x.stock) + ' ' + x.unit;
  if (k === 'tx') return euro(x.amount);
  return ['service', 'fuel', 'orders'].includes(k) ? euro(cost(x)) : '';
}
function bulk() {
  run(async () => {
    const changes = list.value
      .filter((t) => !paired(t))
      .map((t) => ({ id: t.id, rev: t.rev }));
    if (
      !newCat.value ||
      !changes.length ||
      !confirm(changes.length + ' gefilterte Buchungen zuordnen?')
    )
      return;
    await call('bulk', { changes, category: newCat.value });
    await load(['tx']);
    message.value = 'Kategorie geändert';
  });
}
</script>
<template>
  <template v-if="k === 'tx'">
    <div class="line">
      <button @click="emit('back')" :disabled="busy">
        <ArrowLeft /> Zurück zu Konten
      </button>
    </div>
    <div v-if="scope" class="hero">
      <small>{{ scope.name }}</small>
      <h1>
        {{
          euro(scope.start > today() ? 0 : scope.opening + net(scope, today()))
        }}
      </h1>
      <small
        >Kontostand heute · Anfangssaldo {{ euro(scope.opening) }} ab
        {{ date(scope.start) }}</small
      >
    </div>
    <div v-if="scope" class="grid account-actions">
      <button
        class="primary"
        :aria-expanded="importing"
        @click="importing = !importing"
        :disabled="busy"
      >
        <Upload />Neue Buchungen importieren
      </button>
      <button @click="edit(scope, 'accounts')" :disabled="busy">
        <Settings />Kontoeinstellungen
      </button>
    </div>
    <Importer
      v-if="scope && importing"
      kind="tx"
      :account-id="scope.id"
      @imported="
        reset();
        importing = false;
      "
    />
  </template>
  <div class="line">
    <h1 v-if="k !== 'tx'">{{ label[k] }}</h1>
    <h2 v-else>{{ scope ? 'Buchungen' : 'Alle Buchungen' }}</h2>
    <button class="primary" @click="edit()"><Plus />{{ singular[k] }}</button>
  </div>
  <div class="bar" v-if="k === 'tx'">
    <button @click="edit(undefined, 'transfer')">Umbuchung</button
    ><button @click="extra = !extra"><SlidersHorizontal />Filter</button>
  </div>
  <button
    v-if="k === 'accounts' && records.accounts.length"
    @click="emit('openAccount')"
  >
    Alle Buchungen <ChevronRight />
  </button>
  <Importer
    v-if="!accountId && ['tx', 'fuel', 'parts', 'orders'].includes(k)"
    :kind="k"
  />
  <label v-if="['parts', 'orders'].includes(k) && suppliers.length"
    >Lieferant filtern<select v-model="supplier">
      <option value="">Alle Lieferanten</option>
      <option v-for="s in suppliers" :key="s" :value="supplierKey(s)">
        {{ s }}
      </option>
    </select></label
  >
  <div class="search">
    <Search /><input placeholder="Suchen …" v-model="query" /><button
      v-if="query"
      @click="query = ''"
    >
      ×
    </button>
  </div>
  <label class="check" v-if="k === 'parts' && selected"
    ><input v-model="assigned" type="checkbox" />Nur dem Fahrzeug zugeordnete
    Teile</label
  >
  <div v-if="extra" class="grid card">
    <label v-if="!accountId"
      >Konto<select v-model="account">
        <option value="">Alle</option>
        <option v-for="a in records.accounts" :value="a.id">
          {{ a.name }}
        </option>
      </select></label
    >
    <CategoryFields filter v-model="category" v-model:main="mainFilter" />
    <label class="check wide"
      ><input
        type="checkbox"
        v-model="missing"
        @change="
          category = '';
          mainFilter = '';
        "
      />Nur ungeklärte Buchungen</label
    >
    <label>Von<input type="date" v-model="from" /></label
    ><label>Bis<input type="date" v-model="to" /></label>
    <label>{{ exact ? 'Betrag' : 'Betrag von' }}<input v-model="low" /></label
    ><label v-if="!exact">Betrag bis<input v-model="high" /></label
    ><label class="check"><input type="checkbox" v-model="exact" />Exakt</label>
    <p v-if="!bounds">Betrag prüfen</p>
    <button @click="reset">Zurücksetzen</button>
    <hr class="wide" />
    <strong class="wide">Allen Treffern zuordnen</strong>
    <CategoryFields v-model="newCat" />
    <button :disabled="busy || !newCat" @click="bulk">Übernehmen</button>
  </div>
  <small
    >{{ list.length }} Einträge
    {{
      k === 'tx' ? ' · Summe ' + euro(sum(list, (x) => x.amount)) : ''
    }}</small
  >
  <p v-if="k === 'categories'">
    Nur freigegebene Paare sind auswählbar. Bitte bisherige Paare einmal prüfen
    und einzeln freigeben. Einzelne Hauptkategorien brauchen zuerst eine
    Unterkategorie. Gesperrte Zuordnungen bleiben in alten Buchungen erhalten.
  </p>
  <div class="list">
    <section v-for="x in list.slice(0, limit)" :key="x.id">
      <button
        class="row"
        @click="k === 'accounts' ? emit('openAccount', x.id) : edit(x)"
      >
        <span
          ><strong>{{
            k === 'fuel'
              ? fmt(x.litres) + ' l · ' + name('cars', x.car)
              : title(k, x)
          }}</strong
          ><small>{{ info(x) }}</small
          ><small v-if="k === 'parts'" class="best-price">{{
            recommendation(x.id)
          }}</small></span
        ><b :class="{ negative: x.amount < 0 || x.stock < x.minimum }">{{
          right(x)
        }}</b
        ><ChevronRight />
      </button>
      <button
        v-if="k === 'categories' && x.parent"
        :disabled="busy"
        @click="run(() => save('categories', { ...x, approved: !x.approved }))"
      >
        {{ x.approved ? 'Freigegeben · Sperren' : 'Freigeben' }}
      </button>
    </section>
    <p v-if="!list.length">Keine passenden Einträge.</p>
  </div>
  <button v-if="list.length > limit" @click="limit += 100">
    Weitere anzeigen
  </button>
  <Editor
    v-if="editor"
    :kind="editor"
    :account-id="accountId"
    :item="item"
    :key="editor"
    :purchase-part="purchasePart"
    @purchase="purchase"
    @close="closeEditor"
  />
</template>
