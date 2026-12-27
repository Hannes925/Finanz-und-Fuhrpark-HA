<script setup lang="ts">
import { completeCategories, catKey } from './model';
import { computed, ref, watch } from 'vue';
import { type Row, records, paired, euro, name, date } from './model';
import { onBack } from './back';
import Editor from './Editor.vue';
const props = defineProps<{ year: string }>();
const mode = ref('Ausgaben');
const parent = ref<string>();
const child = ref<string>();
const selected = ref<Row>();
const limit = ref(50);
function reset() {
  parent.value = child.value = undefined;
  limit.value = 50;
}
watch([mode, () => props.year], reset);
onBack(() => {
  if (child.value !== undefined) {
    child.value = undefined;
    return true;
  }
  if (parent.value !== undefined) {
    reset();
    return true;
  }
  return false;
});
type Branch = { key: string; label: string; amount: number; entries: Row[] };
type Root = Branch & { children: Map<string, Branch> };
const groups = computed(() => {
  const map = new Map<string, Root>();
  const cats = completeCategories.value;
  for (const row of records.tx) {
    if (props.year && !row.date.startsWith(props.year)) continue;
    if (
      mode.value === 'Umbuchungen'
        ? !paired(row) || row.amount >= 0
        : paired(row) ||
          (mode.value === 'Ausgaben' ? row.amount >= 0 : row.amount <= 0)
    )
      continue;
    const cat = cats.get(row.category);
    const label = cat ? cat.parent || cat.name : 'Zu prüfen';
    const key = cat ? 'cat:' + catKey(label) : 'none';
    let root = map.get(key);
    if (!root) {
      root = { key, label, amount: 0, entries: [], children: new Map() };
      map.set(key, root);
    }
    const value = Math.abs(row.amount);
    root.amount += value;
    root.entries.push(row);
    const subkey = cat?.id || 'none';
    let sub = root.children.get(subkey);
    if (!sub) {
      sub = {
        key: subkey,
        label: cat?.parent ? cat.name : 'Ohne Unterkategorie',
        amount: 0,
        entries: [],
      };
      root.children.set(subkey, sub);
    }
    sub.amount += value;
    sub.entries.push(row);
  }
  return [...map.values()].sort((a, b) => b.amount - a.amount);
});
function expand(g: Root) {
  if (parent.value === g.key) {
    reset();
    return;
  }
  parent.value = g.key;
  child.value = undefined;
  limit.value = 50;
  if (
    g.children.size === 1 &&
    g.children.values().next().value?.label === 'Ohne Unterkategorie'
  )
    child.value = 'all';
}
function select(key: string) {
  child.value = child.value === key ? undefined : key;
  limit.value = 50;
}
// The first click of a double click may just have closed the list.
function open(key: string) {
  child.value = key;
}
/** Subcategories by amount, then everything in one list. */
const branches = (g: Root): Branch[] => [
  ...[...g.children.values()].sort((a, b) => b.amount - a.amount),
  { ...g, key: 'all', label: 'Alle Buchungen dieser Hauptkategorie' },
];
const transactions = computed(() => {
  const group = groups.value.find((g) => g.key === parent.value);
  const items =
    child.value === 'all'
      ? group?.entries
      : group?.children.get(child.value || '')?.entries;
  return [...(items || [])].sort((a, b) => b.date.localeCompare(a.date));
});
</script>
<template>
  <h2>{{ mode }} nach Kategorie</h2>
  <label
    >Auswertung<select v-model="mode">
      <option>Ausgaben</option>
      <option>Einnahmen</option>
      <option>Umbuchungen</option>
    </select></label
  >
  <small v-if="mode === 'Umbuchungen'"
    >Jede Umbuchung erscheint einmal auf der Abbuchungsseite.</small
  >
  <div class="list categories">
    <section v-for="g in groups" :key="g.key">
      <button class="row" :aria-expanded="parent === g.key" @click="expand(g)">
        <span
          >{{ g.label
          }}<progress :value="g.amount" :max="groups[0].amount" /></span
        ><b>{{ euro(g.amount) }}</b
        >{{ parent === g.key ? '−' : '+' }}
      </button>
      <div v-if="parent === g.key" class="branches">
        <template v-for="sub in branches(g)" :key="sub.key">
          <button
            class="row"
            :class="{ chosen: child === sub.key }"
            :aria-expanded="child === sub.key"
            @click="select(sub.key)"
            @dblclick="open(sub.key)"
          >
            <span
              >{{ sub.label
              }}<small>{{
                sub.entries.length === 1
                  ? '1 Buchung'
                  : sub.entries.length + ' Buchungen'
              }}</small></span
            ><b>{{ euro(sub.amount) }}</b
            >{{ child === sub.key ? '−' : '+' }}
          </button>
          <div v-if="child === sub.key" class="list entries">
            <button
              class="row"
              v-for="t in transactions.slice(0, limit)"
              :key="t.id"
              @click="selected = t"
            >
              <span
                ><strong>{{ t.name }}</strong
                ><small
                  >{{ date(t.date) }} · {{ name('accounts', t.account) }}</small
                ><small class="purpose">{{ t.note }}</small></span
              ><b>{{ euro(t.amount) }}</b>
            </button>
            <button v-if="limit < transactions.length" @click="limit += 100">
              Weitere anzeigen
            </button>
          </div>
        </template>
      </div>
    </section>
    <p v-if="!groups.length">Keine passenden Buchungen im Zeitraum.</p>
  </div>
  <Editor
    v-if="selected"
    kind="tx"
    :item="selected"
    @close="selected = undefined"
  />
</template>
<style scoped>
.entries {
  margin: 0 0 10px 12px;
}
</style>
