<script setup lang="ts">
import Assignment from './Assignment.vue';
import CategoryDialog from './CategoryDialog.vue';
import CategoryFields from './CategoryFields.vue';
import { completeCategories, activeCategories, catKey } from './model';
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
  amount,
  paired,
  sum,
  find,
  type Row,
  openReasons,
  call,
  load,
  run,
  busy,
  message,
} from './model';
import Editor from './Editor.vue';
import { grouped, pick, type PickRow } from './pick';
import {
  serviceKinds,
  serviceKind,
  isKind,
  hasSource,
  partMatches,
  partMakers,
  partsPreset,
  choicesLine,
  screwsIn,
} from './parts';
import Screws from './Screws.vue';
import SetView from './SetView.vue';
import Importer from './Importer.vue';
import InvoiceImport from './InvoiceImport.vue';
const props = defineProps<{ kind: string; accountId?: string }>();
const emit = defineEmits<{ openAccount: [id?: string]; back: [] }>();
const scope = computed(() =>
  props.accountId ? find('accounts', props.accountId) : undefined,
);
const importing = ref(false),
  queue = ref(false),
  creating = ref(false);
const picked = ref(new Set<string>());
const unassigned = (x: Row) => !x.category && !paired(x);
const outstanding = computed(() => {
  const counts = new Map<string, number>();
  for (const t of records.tx)
    if (unassigned(t)) counts.set(t.account, (counts.get(t.account) || 0) + 1);
  return counts;
});
const assigning = ref(false);
const stored = computed(
  () =>
    records.tx.filter(
      (t) =>
        props.accountId &&
        t.account === props.accountId &&
        unassigned(t) &&
        t.importMain &&
        t.importSub,
    ).length,
);
function recover() {
  run(async () => {
    const input = { kind: 'tx', recover: true, target: props.accountId };
    const p = await call('import', { ...input, preview: true });
    if (!p.updated) {
      message.value =
        'Keine passenden Kategorien vorhanden. Bitte über „Zuordnung starten“ zuordnen.';
      return;
    }
    const summary = [
      p.updated + ' vorhandene Buchungen zuordnen · ' + p.remaining + ' offen',
      p.transfers + ' Gegenbuchungen auf Sparkonten.',
      'Alle offenen Buchungen dieses Kontos anhand der gespeicherten Angaben prüfen?',
    ];
    if (!confirm(summary.join('\n'))) return;
    const r = await call('import', input);
    await load(['categories', 'tx']);
    switchView(true);
    message.value = r.updated + ' Buchungen zugeordnet';
  });
}
function learn() {
  run(async () => {
    const input = { target: props.accountId };
    const p = await call('learn', { ...input, preview: true });
    if (!p.updated) {
      message.value =
        'Noch keine offenen Buchungen, die sicher bekannt sind.' +
        openReasons(p.open);
      return;
    }
    const chosen = await pick({
      title: 'Bekannte Buchungen zuordnen',
      action: 'zuordnen',
      groups: grouped(
        p.rows as Row[],
        (x) => x.group,
        (x) => x as PickRow,
      ),
    });
    if (!chosen) return;
    const r = await call('learn', { ...input, only: [...chosen] });
    await load(['tx']);
    message.value = r.updated + ' Buchungen automatisch zugeordnet';
  });
}
function switchView(open: boolean) {
  reset();
  importing.value = extra.value = false;
  queue.value = open;
}

import { onBack } from './back';
onBack(() => {
  if (!importing.value && queue.value) {
    switchView(false);
    return true;
  }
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
  missing = ref(false),
  onlyLearned = ref(false);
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
const maker = ref(''),
  partNumber = ref(''),
  service = ref('');
if (k === 'parts' && partsPreset.value) {
  service.value = partsPreset.value.kind;
  assigned.value = partsPreset.value.car;
  partsPreset.value = undefined;
}
const kindCounts = computed(() => {
  const counts: Record<string, number> = { all: 0 };
  if (k === 'parts')
    for (const p of records.parts) {
      const s = serviceKind(p);
      if (s) {
        counts.all++;
        counts[s] = (counts[s] || 0) + 1;
      }
    }
  return counts;
});
const narrowed = computed(
  () =>
    k === 'parts' &&
    !!(
      maker.value ||
      partNumber.value ||
      service.value ||
      supplier.value ||
      query.value ||
      assigned.value
    ),
);
const contentLine = (p: Row) =>
  p.contents.length
    ? 'Set mit ' +
      p.contents.length +
      (p.contents.length === 1 ? ' Position' : ' Positionen')
    : '';
/** Sets that pass the filters, apart from what is searched inside them. */
const sets = computed(() =>
  k === 'parts' &&
  ['', 'set', 'screw'].includes(service.value) &&
  (service.value === 'screw' || query.value.trim() || partNumber.value.trim())
    ? records.parts.filter(
        (p) =>
          p.contents.length &&
          (!supplier.value || supplierParts.value.has(p.id)) &&
          (!assigned.value || p.cars.includes(selected.value)) &&
          hasSource(p, maker.value, ''),
      )
    : [],
);
const hits = computed(
  () => screwsIn(sets.value, query.value, partNumber.value).length,
);
const viewed = ref(''),
  screw = ref('');
const viewedSet = computed(() =>
  viewed.value ? find('parts', viewed.value) : undefined,
);
/** A set shows what is in it first, everything else opens for editing. */
function show(x: Row) {
  if (k === 'accounts') emit('openAccount', x.id);
  else if (k === 'parts' && x.contents.length) {
    viewed.value = x.id;
    screw.value = '';
  } else edit(x);
}
const setCount = computed(() =>
  k === 'parts' ? records.parts.filter((p) => p.contents.length).length : 0,
);
function showAll() {
  reset();
  supplier.value = maker.value = partNumber.value = service.value = '';
}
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
          (queue.value && !unassigned(x)) ||
          (onlyLearned.value && !x.learned) ||
          (missing.value &&
            (paired(x) || completeCategories.value.has(x.category))) ||
          (mainFilter.value &&
            catKey(completeCategories.value.get(x.category)?.parent || '') !==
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
      if (k === 'parts')
        return (
          isKind(x, service.value) &&
          hasSource(x, maker.value, partNumber.value) &&
          partMatches(x, query.value)
        );
      if (
        (from.value && x.date < from.value) ||
        (to.value && x.date > to.value)
      )
        return false;
      return [
        x.name,
        x.note,
        !x.category ? x.importMain : '',
        !x.category ? x.importSub : '',
        x.invoice,
        x.reference,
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
watch(list, () => {
  limit.value = 50;
  picked.value = new Set();
});
watch(
  () => props.accountId,
  () => switchView(false),
);
function toggleAll() {
  picked.value =
    picked.value.size === list.value.length
      ? new Set()
      : new Set(list.value.map((t) => t.id));
}

function reset() {
  newCat.value = '';
  picked.value = new Set();
  missing.value = onlyLearned.value = false;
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
      return (
        'Start ' +
        date(x.start) +
        ' · ' +
        euro(x.opening) +
        (outstanding.value.get(x.id)
          ? ' · ' + outstanding.value.get(x.id) + ' nicht zugeordnet'
          : '')
      );
    case 'tx':
      return [
        date(x.date),
        name('accounts', x.account),
        paired(x)
          ? 'Umbuchung' +
            (x.category ? ' · ' + name('categories', x.category) : '')
          : x.category
            ? name('categories', x.category)
            : 'Nicht zugeordnet',
        x.learned ? 'automatisch' : '',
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
      return [
        date(x.date),
        x.invoice,
        x.items.length + (x.items.length === 1 ? ' Position' : ' Positionen'),
        x.used ? 'schon verbaut' : '',
      ]
        .filter(Boolean)
        .join(' · ');
    case 'parts':
      return [
        serviceKinds[serviceKind(x)],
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
      .filter((t) => !paired(t) && (!queue.value || picked.value.has(t.id)))
      .map((t) => ({ id: t.id, rev: t.rev }));
    if (
      !newCat.value ||
      !changes.length ||
      !confirm(
        changes.length +
          ' Buchung(en) der Kategorie „' +
          name('categories', newCat.value) +
          '“ zuordnen?',
      )
    )
      return;
    await call('bulk', { changes, category: newCat.value });
    await load(['tx']);
    picked.value = new Set();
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
    <div
      v-if="scope"
      class="view-tabs"
      role="group"
      aria-label="Buchungsansicht"
    >
      <button
        :aria-pressed="!queue"
        @click="switchView(false)"
        :disabled="busy"
      >
        Alle Buchungen
      </button>
      <button :aria-pressed="queue" @click="switchView(true)" :disabled="busy">
        Nicht zugeordnet ({{ outstanding.get(scope.id) || 0 }})
      </button>
    </div>
    <button
      v-if="scope && stored && !importing"
      :disabled="busy"
      @click="recover"
    >
      Gespeicherte Kategorien übernehmen ({{ stored }})
    </button>
    <Importer
      v-if="scope && importing"
      kind="tx"
      :account-id="scope.id"
      @imported="switchView(queue || $event > 0)"
    />
  </template>
  <div class="line">
    <h1 v-if="k !== 'tx'">{{ label[k] }}</h1>
    <h2 v-else>
      {{ queue ? 'Nicht zugeordnet' : scope ? 'Buchungen' : 'Alle Buchungen' }}
    </h2>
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
  <InvoiceImport v-if="k === 'orders'" />
  <label v-if="['parts', 'orders'].includes(k) && suppliers.length"
    >Lieferant filtern<select v-model="supplier">
      <option value="">Alle Lieferanten</option>
      <option v-for="s in suppliers" :key="s" :value="supplierKey(s)">
        {{ s }}
      </option>
    </select></label
  >
  <div v-if="k === 'parts'" class="grid">
    <label
      >Hersteller<input
        v-model="maker"
        type="search"
        list="part-makers"
        placeholder="Alle Hersteller"
    /></label>
    <datalist id="part-makers">
      <option v-for="m in partMakers" :key="m" :value="m" />
    </datalist>
    <label
      >Herstellernummer<input
        v-model="partNumber"
        type="search"
        placeholder="z. B. CUK 26010"
    /></label>
    <label class="wide"
      >Teileart<select v-model="service">
        <option value="">Alle Teile</option>
        <option value="all">Nur Serviceteile ({{ kindCounts.all }})</option>
        <option value="screw">Schrauben in Sets</option>
        <option value="set">Sets mit Inhalt ({{ setCount }})</option>
        <option v-for="(l, s) in serviceKinds" :key="s" :value="s">
          {{ l }} ({{ kindCounts[s] || 0 }})
        </option>
      </select></label
    >
  </div>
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
  <button v-if="narrowed" @click="showAll">Filter zurücksetzen</button>
  <div v-if="extra" class="grid card">
    <label v-if="!accountId"
      >Konto<select v-model="account">
        <option value="">Alle</option>
        <option v-for="a in records.accounts" :value="a.id">
          {{ a.name }}
        </option>
      </select></label
    >
    <template v-if="!queue"
      ><CategoryFields filter v-model="category" v-model:main="mainFilter" />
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
      <label class="check wide"
        ><input type="checkbox" v-model="onlyLearned" />Nur automatisch gelernte
        Zuordnungen</label
      > </template
    ><label>Von<input type="date" v-model="from" /></label
    ><label>Bis<input type="date" v-model="to" /></label>
    <label>{{ exact ? 'Betrag' : 'Betrag von' }}<input v-model="low" /></label
    ><label v-if="!exact">Betrag bis<input v-model="high" /></label
    ><label class="check"><input type="checkbox" v-model="exact" />Exakt</label>
    <p v-if="!bounds">Betrag prüfen</p>
    <button @click="reset">Zurücksetzen</button>
    <template v-if="!queue"
      ><hr class="wide" />
      <strong class="wide">Allen Treffern zuordnen</strong>
      <CategoryFields v-model="newCat" />
      <button :disabled="busy || !newCat" @click="bulk">
        Übernehmen
      </button></template
    >
  </div>
  <div v-if="queue && list.length" class="card stack">
    <button class="primary" :disabled="busy" @click="assigning = true">
      Zuordnung starten ({{ list.length }})
    </button>
    <button :disabled="busy" @click="learn">
      Bekannte Buchungen automatisch zuordnen
    </button>
    <small
      >Tippe auf eine Buchung oder markiere mehrere. Die Auswahl gilt für die
      aktuellen Suchtreffer.</small
    >
    <button @click="toggleAll" :disabled="busy">
      {{
        picked.size === list.length
          ? 'Auswahl aufheben'
          : 'Alle ' + list.length + ' Treffer markieren'
      }}
    </button>
    <button v-if="!activeCategories.length" @click="creating = true">
      Erste Kategorie anlegen
    </button>
    <div class="grid" v-else-if="picked.size">
      <CategoryFields v-model="newCat" />
      <button class="primary wide" :disabled="!newCat || busy" @click="bulk">
        {{ picked.size }} zuordnen
      </button>
    </div>
  </div>
  <Screws
    v-if="sets.length"
    :sets="sets"
    :query="query"
    :number="partNumber"
    @open="
      (set, x) => {
        viewed = set.id;
        screw = x.key;
      }
    "
  />
  <template v-if="service !== 'screw' && (list.length || !hits)">
    <small
      >{{ list.length }} Einträge
      {{
        k === 'tx' ? ' · Summe ' + euro(sum(list, (x) => x.amount)) : ''
      }}</small
    >
    <div class="list">
      <section
        v-for="x in list.slice(0, limit)"
        :key="x.id"
        :class="{ pickable: queue }"
      >
        <label v-if="queue"
          ><input
            type="checkbox"
            v-model="picked"
            :value="x.id"
            :aria-label="'Markieren ' + x.name"
            :disabled="busy"
        /></label>
        <button class="row" @click="show(x)">
          <span
            ><strong>{{
              k === 'fuel'
                ? fmt(x.litres) + ' l · ' + name('cars', x.car)
                : title(k, x)
            }}</strong
            ><small>{{ info(x) }}</small
            ><small v-if="queue && (x.importMain || x.importSub)"
              >Datei · {{ x.importMain || '–' }} /
              {{ x.importSub || '–' }}</small
            ><small v-if="queue && x.note">{{ x.note }}</small
            ><small v-if="k === 'parts' && choicesLine(x)">{{
              choicesLine(x)
            }}</small
            ><small v-if="k === 'parts' && contentLine(x)">{{
              contentLine(x)
            }}</small
            ><small v-if="k === 'parts'" class="best-price">{{
              recommendation(x.id)
            }}</small></span
          ><b :class="{ negative: x.amount < 0 || x.stock < x.minimum }">{{
            right(x)
          }}</b
          ><ChevronRight />
        </button>
      </section>
      <p v-if="!list.length">
        {{
          queue && !outstanding.get(accountId || '')
            ? 'Alle Buchungen sind zugeordnet.'
            : 'Keine passenden Einträge.'
        }}
      </p>
    </div>
    <button v-if="list.length > limit" @click="limit += 100">
      Weitere anzeigen
    </button>
  </template>
  <p v-else-if="!hits">Keine passende Schraube gefunden.</p>
  <SetView
    v-if="viewedSet && !editor"
    :part="viewedSet"
    :screw="screw"
    @close="viewed = ''"
    @edit="edit(viewedSet, 'parts')"
  />
  <Assignment v-if="assigning" :rows="list" @close="assigning = false" />
  <CategoryDialog
    v-if="creating"
    parent=""
    :items="[]"
    :counts="new Map()"
    @close="creating = false"
  />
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
<style scoped>
.view-tabs {
  display: grid;
  grid-template-columns: 1fr 1.25fr;
  gap: 4px;
  padding: 4px;
  background: #dfeae8;
  border-radius: 12px;
}
.view-tabs button {
  font-size: 0.87rem;
  padding: 7px;
  border: 0;
  background: transparent;
}
.view-tabs button[aria-pressed='true'] {
  background: white;
  color: var(--accent);
  box-shadow: 0 1px 3px #153d3526;
}
.pickable {
  display: flex;
  align-items: center;
}
.pickable label {
  display: grid;
  place-items: center;
  min-width: 42px;
  min-height: 48px;
}
.pickable .row {
  padding-left: 0;
  gap: 5px;
}
</style>
