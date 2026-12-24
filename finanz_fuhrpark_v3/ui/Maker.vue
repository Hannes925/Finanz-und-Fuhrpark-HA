<script setup lang="ts">
import { ref } from 'vue';
const props = defineProps<{ names: string[] }>();
const maker = defineModel<string>({ required: true });
const adding = ref(false);
function select(e: Event) {
  const s = e.target as HTMLSelectElement;
  adding.value = s.selectedIndex === s.options.length - 1;
  maker.value = adding.value ? '' : s.value;
}
</script>
<template>
  <label v-if="!adding"
    >Hersteller<select :value="maker" @change="select">
      <option value="">Auswählen</option>
      <option v-if="maker && !props.names.includes(maker)" :value="maker">
        {{ maker }}
      </option>
      <option v-for="m in names" :key="m" :value="m">{{ m }}</option>
      <option>+ Neuer Hersteller</option>
    </select></label
  >
  <div v-else class="stack">
    <label
      >Neuer Hersteller<input
        required
        v-model="maker"
        maxlength="2000" /></label
    ><button type="button" @click="adding = false">Zur Auswahl</button>
  </div>
</template>
