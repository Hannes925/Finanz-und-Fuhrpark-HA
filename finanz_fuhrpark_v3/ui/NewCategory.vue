<script setup lang="ts">
import { computed, ref } from 'vue';
import {
  records,
  activeCategories,
  byCategory,
  catKey,
  call,
  load,
  run,
  busy,
  type Row,
} from './model';
const props = defineProps<{ parent?: string; proposal?: Row }>();
const emit = defineEmits<{ created: [id: string]; close: [] }>();
const parent = ref(
    activeCategories.value.find((c) => catKey(c.parent) === props.parent)
      ?.parent ||
      props.proposal?.importMain ||
      '',
  ),
  name = ref(props.parent ? '' : props.proposal?.importSub || '');
const roots = computed(() => [
  ...new Set(activeCategories.value.map((c) => c.parent as string)),
]);
function create() {
  run(async () => {
    const same = (a: string, b: string) => catKey(a) === catKey(b);
    const found = records.categories.filter(
      (c) =>
        c.parent && same(c.parent, parent.value) && same(c.name, name.value),
    );
    let id = found.find((c) => byCategory.value.has(c.id))?.id;
    if (!id) {
      // A locked entry is released again instead of creating a second one.
      const value: Row = found[0]
        ? { ...found[0], approved: true }
        : {
            parent:
              records.categories.find((c) => same(c.parent, parent.value))
                ?.parent || parent.value.trim(),
            name: name.value.trim(),
            approved: true,
          };
      id = (await call('save', { kind: 'categories', value })).id;
      await load(['categories']);
    }
    emit('created', id!);
  });
}
</script>
<template>
  <div class="sub stack">
    <strong>Neue Kategorie</strong>
    <label
      >Neue oder vorhandene Hauptkategorie<input
        v-model="parent"
        list="new-category-roots"
        maxlength="2000"
        placeholder="z. B. Haushalt"
    /></label>
    <datalist id="new-category-roots">
      <option v-for="r in roots" :key="r" :value="r" />
    </datalist>
    <label
      >Neue Unterkategorie<input
        v-model="name"
        maxlength="2000"
        placeholder="z. B. Lebensmittel"
        @keydown.enter.prevent="parent.trim() && name.trim() && create()"
    /></label>
    <div class="line">
      <button type="button" :disabled="busy" @click="emit('close')">
        Verwerfen
      </button>
      <button
        type="button"
        class="primary"
        :disabled="busy || !parent.trim() || !name.trim()"
        @click="create"
      >
        Anlegen und auswählen
      </button>
    </div>
  </div>
</template>
