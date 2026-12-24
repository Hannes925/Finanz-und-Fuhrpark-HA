<script setup lang="ts">
import { computed } from 'vue';
import { catKey, type Row } from './model';
const props = defineProps<{ items: Row[] }>();
const selected = defineModel<number[]>({ required: true });
const chosen = computed(() => new Set(selected.value));
const groups = computed(() => {
  const map = new Map<string, Row[]>();
  for (const c of props.items) {
    const k = catKey(c.parent);
    if (!map.has(k)) map.set(k, []);
    map.get(k)!.push(c);
  }
  return [...map.values()].map((items) => ({
    parent: items[0].parent,
    items,
    count: items.filter((i) => chosen.value.has(i.row)).length,
  }));
});
function toggle(items: Row[], on: boolean) {
  const next = new Set(selected.value);
  for (const i of items)
    if (on) next.add(i.row);
    else next.delete(i.row);
  selected.value = [...next];
}
</script>
<template>
  <div class="stack">
    <b
      >{{ groups.length }} Hauptkategorien ·
      {{ items.length }} Unterkategorien</b
    >
    <button
      type="button"
      @click="
        selected =
          selected.length === items.length ? [] : items.map((c) => c.row)
      "
    >
      {{
        selected.length === items.length ? 'Alle abwählen' : 'Alle auswählen'
      }}
    </button>
    <div class="choices">
      <section v-for="g in groups" :key="g.parent">
        <label class="check group"
          ><input
            type="checkbox"
            :checked="g.count === g.items.length"
            :indeterminate="!!g.count && g.count < g.items.length"
            @change="toggle(g.items, g.count !== g.items.length)"
          />{{ g.parent }} ({{ g.count }}/{{ g.items.length }})</label
        >
        <label class="check subchoice" v-for="c in g.items" :key="c.row"
          ><input type="checkbox" v-model="selected" :value="c.row" /><span
            >{{ c.name
            }}<small
              >{{ c.id ? 'Freigeben' : 'Neu anlegen'
              }}{{
                c.count
                  ? ' · ' +
                    c.count +
                    (c.count === 1 ? ' Buchung' : ' Buchungen')
                  : ''
              }}</small
            ></span
          ></label
        >
      </section>
    </div>
    <small
      >Ausgewählt · {{ groups.filter((g) => g.count).length }} Hauptkategorien ·
      {{ selected.length }} Unterkategorien</small
    >
  </div>
</template>
<style scoped>
.choices {
  max-height: 38dvh;
  overflow: auto;
  overflow-wrap: anywhere;
  border: 1px solid var(--edge);
  border-radius: 10px;
}
.group {
  background: #e8f4ef;
  padding: 10px;
}
.subchoice {
  padding: 7px 10px 7px 30px;
}
input {
  flex-shrink: 0;
}
</style>
