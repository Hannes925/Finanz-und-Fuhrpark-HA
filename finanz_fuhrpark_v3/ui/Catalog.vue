<script setup lang="ts">
import { ref, computed } from 'vue';
import { EllipsisVertical, Plus, Upload } from '@lucide/vue';
import {
  records,
  catKey,
  call,
  download,
  fileData,
  run,
  load,
  busy,
  message,
  type Row,
} from './model';
import CategoryDialog from './CategoryDialog.vue';
import Editor from './Editor.vue';
import { onBack } from './back';
const query = ref(''),
  expanded = ref(''),
  importing = ref(false);
const edit = ref<{ item?: Row; parent?: string }>();
const preview = ref<Row>(),
  file = ref<File>(),
  selection = ref<number[]>([]);
const groups = computed(() => {
  const map = new Map<string, { key: string; parent: string; items: Row[] }>();
  for (const c of records.categories) {
    if (!c.parent) continue;
    const key = catKey(c.parent);
    if (!map.has(key)) map.set(key, { key, parent: c.parent, items: [] });
    map.get(key)!.items.push(c);
  }
  for (const g of map.values())
    g.items.sort((a, b) => a.name.localeCompare(b.name, 'de'));
  return [...map.values()].sort((a, b) =>
    a.parent.localeCompare(b.parent, 'de'),
  );
});
type Group = (typeof groups.value)[number];
const dialog = ref<Group>();
function open(g?: Group) {
  expanded.value = '';
  dialog.value = g || { key: '', parent: '', items: [] };
}
const needle = computed(() => catKey(query.value));
const visible = computed(() =>
  groups.value.filter(
    (g) =>
      g.key.includes(needle.value) ||
      g.items.some((c) => catKey(c.name).includes(needle.value)),
  ),
);
const legacy = computed(() =>
  records.categories.filter(
    (c) => !c.parent && catKey(c.name).includes(needle.value),
  ),
);
const counts = computed(() => {
  const n = new Map<string, number>();
  for (const t of records.tx) n.set(t.category, (n.get(t.category) || 0) + 1);
  return n;
});
function group(g: Group, approved: boolean) {
  if (
    !confirm(
      'Alle ' +
        g.items.length +
        ' Unterkategorien von „' +
        g.parent +
        '“ ' +
        (approved ? 'freigeben?' : 'sperren?'),
    )
  )
    return;
  run(async () => {
    await call('category-group', {
      parent: g.parent,
      versions: Object.fromEntries(g.items.map((c) => [c.id, c.rev])),
      approved,
    });
    await load(['categories']);
    expanded.value = '';
  });
}
function template(format: string) {
  run(async () =>
    download(
      await call('template', { kind: 'categories', format }),
      'Kategorien-Vorlage.' + format,
    ),
  );
}
function reset() {
  preview.value = undefined;
  selection.value = [];
  file.value = undefined;
  importing.value = false;
}
onBack(() => {
  if (importing.value) {
    if (!busy.value) reset();
    return true;
  }
  if (expanded.value) {
    expanded.value = '';
    return true;
  }
  return false;
});
function inspect() {
  run(async () => {
    if (!file.value) return;
    const p = await call('import', {
      kind: 'categories',
      file: await fileData(file.value),
      preview: true,
    });
    preview.value = p;
    selection.value = p.changes.map((c: Row) => c.row);
  });
}
function apply() {
  run(async () => {
    if (!file.value || !preview.value || !selection.value.length) return;
    const chosen = new Set(selection.value);
    const selectionRows = preview.value.changes.filter((c: Row) =>
      chosen.has(c.row),
    );
    if (
      !confirm(
        selectionRows.length +
          ' Paare anlegen oder freigeben? Bestehende Buchungen behalten ihre Zuordnung.',
      )
    )
      return;
    const r = await call('import', {
      kind: 'categories',
      file: await fileData(file.value),
      selection: selectionRows,
    });
    reset();
    query.value = '';
    await load(['categories']);
    message.value = r.added + ' Paare übernommen';
  });
}
</script>
<template>
  <div class="stack catalog">
    <h1>Kategorien</h1>
    <div class="bar">
      <button class="primary" @click="open()">
        <Plus />Kategorie hinzufügen
      </button>
      <button
        :disabled="busy"
        @click="importing ? reset() : (importing = true)"
      >
        <Upload />{{ importing ? 'Schließen' : 'Importieren' }}
      </button>
    </div>
    <div v-if="importing" class="card stack">
      <h3>Kategorien importieren</h3>
      <small
        >Eine Zeile pro Paar. Nur die Spalten Hauptkategorie und Unterkategorie
        werden gelesen. Du kannst auch eine Buchungsliste verwenden.</small
      >
      <div class="bar">
        <button @click="template('xlsx')">Excel-Vorlage</button
        ><button @click="template('csv')">CSV-Vorlage</button>
      </div>
      <input
        aria-label="Kategoriedatei"
        type="file"
        accept=".xlsx,.csv"
        :disabled="busy"
        @change="
          preview = undefined;
          file = ($event.target as HTMLInputElement).files?.[0];
        "
      />
      <button v-if="!preview" :disabled="busy || !file" @click="inspect">
        Vorschau
      </button>
      <template v-else>
        <b
          >{{ preview.changes.length }} zur Auswahl ·
          {{ preview.active }} bereits aktiv ·
          {{ preview.repeated }} Wiederholungen</b
        >
        <small v-if="preview.errors.length"
          >Unvollständige, ungültige oder mehrdeutige Paare übersprungen (Zeilen
          {{ preview.errors.join(', ') }}).</small
        >
        <template v-if="preview.changes.length">
          <button
            @click="
              selection = selection.length
                ? []
                : preview.changes.map((c: Row) => c.row)
            "
          >
            {{ selection.length ? 'Alle abwählen' : 'Alle auswählen' }}
          </button>
          <div class="choices stack">
            <label class="check" v-for="c in preview.changes" :key="c.row"
              ><input type="checkbox" v-model="selection" :value="c.row" /><span
                >{{ c.parent }} / {{ c.name
                }}<small>{{ c.id ? 'Freigeben' : 'Neu anlegen' }}</small></span
              ></label
            >
          </div>
          <button
            class="primary"
            :disabled="busy || !selection.length"
            @click="apply"
          >
            {{ selection.length }} übernehmen
          </button>
        </template>
      </template>
    </div>
    <input
      type="search"
      aria-label="Kategorien suchen"
      placeholder="Haupt- oder Unterkategorie suchen"
      v-model="query"
      @input="expanded = ''"
    />
    <small>{{ visible.length }} von {{ groups.length }} Hauptkategorien</small>
    <div class="catalog-table">
      <table>
        <thead>
          <tr>
            <th>Name</th>
            <th>Aktiv / Gesamt</th>
            <th>Aktionen</th>
          </tr>
        </thead>
        <tbody v-for="g in visible" :key="g.key">
          <tr>
            <td>
              <button class="group-link" @click="open(g)">
                {{ g.parent }}
              </button>
            </td>
            <td>
              {{ g.items.filter((c) => c.approved).length }} /
              {{ g.items.length }}
            </td>
            <td>
              <button
                class="dots"
                :aria-label="'Aktionen für ' + g.parent"
                :aria-expanded="expanded === g.key"
                @click="expanded = expanded === g.key ? '' : g.key"
              >
                <EllipsisVertical />
              </button>
            </td>
          </tr>
          <tr v-if="expanded === g.key">
            <td colspan="3">
              <div class="bar menu">
                <button @click="open(g)">Bearbeiten</button>
                <button
                  v-if="g.items.some((c) => !c.approved)"
                  @click="group(g, true)"
                  :disabled="busy"
                >
                  Alle freigeben
                </button>
                <button
                  v-if="g.items.some((c) => c.approved)"
                  @click="group(g, false)"
                  :disabled="busy"
                >
                  Alle sperren
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
      <p v-if="!visible.length">Keine passenden Hauptkategorien.</p>
    </div>
    <CategoryDialog
      v-if="dialog"
      :parent="dialog.parent"
      :items="dialog.items"
      :counts="counts"
      @close="dialog = undefined"
    />
    <details v-if="legacy.length" class="card">
      <summary>Alte Einträge ohne Unterkategorie ({{ legacy.length }})</summary>
      <small
        >Diese Einträge sind für neue Buchungen gesperrt. Änderungen gelten für
        alle damit verknüpften Buchungen.</small
      >
      <button
        class="row"
        v-for="c in legacy"
        :key="c.id"
        @click="edit = { item: c }"
      >
        {{ c.name }} · {{ counts.get(c.id) || 0 }} Buchungen
      </button>
    </details>
    <Editor
      v-if="edit"
      kind="categories"
      :item="edit.item"
      :parent-name="edit.parent"
      @close="edit = undefined"
    />
  </div>
</template>
<style scoped>
.catalog,
.catalog > * {
  min-width: 0;
  overflow-wrap: anywhere;
}
.catalog-table {
  border: 1px solid var(--edge);
  border-radius: 12px;
  background: white;
  overflow: hidden;
}
table {
  width: 100%;
  border-collapse: collapse;
  table-layout: fixed;
  font-size: 0.88rem;
}
th {
  font-weight: 600;
  background: #edf5f3;
  color: #355550;
  font-size: 0.8rem;
  padding: 11px 2px;
}
th:first-child {
  text-align: left;
  padding-left: 12px;
}
th:nth-child(2) {
  width: 32%;
}
th:last-child {
  width: 72px;
}
td {
  text-align: center;
  border-top: 1px solid var(--edge);
  padding: 2px 0;
}
.group-link,
.dots {
  color: var(--accent);
  border: 0;
  background: transparent;
  min-height: 44px;
}
.group-link {
  justify-content: flex-start;
  text-align: left;
  width: 100%;
  padding: 8px 12px;
  overflow-wrap: anywhere;
}
.dots {
  margin: auto;
  padding: 8px 12px;
}
.menu {
  padding: 8px;
  background: #f2f8f6;
}
.catalog-table p {
  padding: 12px;
}
.choices {
  max-height: 38dvh;
  overflow: auto;
}
.choices small {
  display: block;
}
.catalog .bar {
  flex-wrap: wrap;
}
.catalog input {
  max-width: 100%;
}
</style>
