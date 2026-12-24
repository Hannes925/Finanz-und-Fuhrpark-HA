<script setup lang="ts">
import { computed, watch } from 'vue';
import { catKey, activeCategories, byCategory } from './model';
defineProps<{ filter?: boolean; required?: boolean }>();
const id = defineModel<string>({ default: '' });
const main = defineModel<string>('main', { default: '' });
const roots = computed(
  () =>
    new Map(activeCategories.value.map((c) => [catKey(c.parent), c.parent])),
);
const subs = computed(() =>
  activeCategories.value.filter((c) => catKey(c.parent) === main.value),
);
watch(
  id,
  (v) => {
    if (v) main.value = catKey(byCategory.value.get(v)?.parent || '');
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
      <option v-for="c in subs" :key="c.id" :value="c.id">{{ c.name }}</option>
    </select></label
  >
  <small class="wide" v-if="!roots.size"
    >Bitte zuerst unter Finanzen → Einstellungen → Kategorien ein Paar
    freigeben.</small
  >
</template>
