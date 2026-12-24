<script setup lang="ts">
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
  lines,
  amount,
  paired,
  sum,
  find,
  type Row,
  call,
  load,
  run,
  busy,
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
watch(scope, (x) => {
  if (props.accountId && !x) emit('back');
});

const k = props.kind;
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
        k === 'tx' &&
        (!bounds.value ||
          x.amount < bounds.value[0] ||
          x.amount > bounds.value[1] ||
          (props.accountId
            ? x.account !== props.accountId
            : account.value && x.account !== account.value) ||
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
        x.variants,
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
        paired(x) ? 'Umbuchung' : name('categories', x.category),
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
      return [
        x.variants,
        x.cars.map((id: string) => name('cars', id)).join(', '),
      ]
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
  <button v-if="k === 'accounts'" @click="emit('openAccount')">
    Alle Buchungen <ChevronRight />
  </button>
  <Importer
    v-if="!accountId && ['tx', 'fuel', 'parts', 'orders'].includes(k)"
    :kind="k"
  />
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
    <label
      >Kategorie<select v-model="category">
        <option value="">Alle</option>
        <option v-for="c in records.categories" :value="c.id">
          {{ title('categories', c) }}
        </option>
      </select></label
    >
    <label>Von<input type="date" v-model="from" /></label
    ><label>Bis<input type="date" v-model="to" /></label>
    <label>{{ exact ? 'Betrag' : 'Betrag von' }}<input v-model="low" /></label
    ><label v-if="!exact">Betrag bis<input v-model="high" /></label
    ><label class="check"><input type="checkbox" v-model="exact" />Exakt</label>
    <p v-if="!bounds">Betrag prüfen</p>
    <button @click="reset">Zurücksetzen</button>
    <hr class="wide" />
    <label
      >Allen Treffern zuordnen<select v-model="newCat">
        <option value="">Kategorie wählen</option>
        <option v-for="c in records.categories" :value="c.id">
          {{ title('categories', c) }}
        </option>
      </select></label
    ><button :disabled="busy || !newCat" @click="bulk">Übernehmen</button>
  </div>
  <small
    >{{ list.length }} Einträge
    {{
      k === 'tx' ? ' · Summe ' + euro(sum(list, (x) => x.amount)) : ''
    }}</small
  >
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
          ><small>{{ info(x) }}</small></span
        ><b :class="{ negative: x.amount < 0 || x.stock < x.minimum }">{{
          right(x)
        }}</b
        ><ChevronRight />
      </button>
      <details v-if="k === 'parts'">
        <summary>Alternativen &amp; Einkäufe</summary>
        <p>{{ x.aliases }} {{ x.info }}</p>
        <p v-for="p in records.parts.filter((p) => p.screws.includes(x.id))">
          Im Set {{ title('parts', p) }}
        </p>
        <p v-for="i in lines(x.id)">
          {{ date(i.date) }} · {{ i.dealer }} · {{ i.maker }} {{ i.number }} ·
          {{ fmt(i.qty) }} × {{ euro(i.price) }}
        </p>
      </details>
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
    @close="editor = ''"
  />
</template>
