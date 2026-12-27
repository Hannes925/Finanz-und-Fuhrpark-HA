<script setup lang="ts">
import { computed, watch } from 'vue';
import {
  catKey,
  activeCategories,
  completeCategories,
  type Row,
} from './model';
const props = defineProps<{
  filter?: boolean;
  required?: boolean;
  extra?: Row[];
}>();
const available = computed(() => [
  ...(props.filter
    ? [...completeCategories.value.values()].sort(
        (a, b) =>
          a.parent.localeCompare(b.parent, 'de') ||
          a.name.localeCompare(b.name, 'de'),
      )
    : activeCategories.value),
  ...(props.extra || []),
]);
const id = defineModel<string>({ default: '' });
const main = defineModel<string>('main', { default: '' });
const roots = computed(
  () => new Map(available.value.map((c) => [catKey(c.parent), c.parent])),
);
const subs = computed(() =>
  available.value.filter((c) => catKey(c.parent) === main.value),
);
watch(
  id,
  (v) => {
    if (v)
      main.value = catKey(
        available.value.find((c) => c.id === v)?.parent || '',
      );
  },
  { immediate: true },
);
</script>
<template>
  <label
    >Hauptkategorie<select
      aria-label="Hauptkategorie"
      :required="required"
      v-model="main"
      @change="id = ''"
    >
      <option value="">{{ filter ? 'Alle' : 'Bitte auswählen' }}</option>
      <option v-for="[key, label] in roots" :key="key" :value="key">
        {{ label }}
      </option>
    </select></label
  >
  <label
    >Unterkategorie<select
      aria-label="Unterkategorie"
      :disabled="!main"
      :required="required"
      v-model="id"
    >
      <option value="">{{ filter ? 'Alle' : 'Bitte auswählen' }}</option>
      <option v-for="c in subs" :key="c.id" :value="c.id">
        {{ c.name }}{{ c.approved === false ? ' (gesperrt)' : '' }}
      </option>
    </select></label
  >
  <small class="wide" v-if="!roots.size"
    >Bitte zuerst unter Finanzen → Einstellungen → Kategorien eine
    Unterkategorie freigeben.</small
  >
</template>
