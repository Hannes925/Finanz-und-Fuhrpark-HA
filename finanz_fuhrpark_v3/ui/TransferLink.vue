<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import {
  call,
  run,
  busy,
  date,
  euro,
  transferPartners,
  counterEntries,
  type Row,
} from './model';
// `done` runs inside the same busy phase, so it is awaited here.
const props = defineProps<{
  tx: Row;
  done: (id: string) => Promise<void>;
}>();
const emit = defineEmits<{ close: [] }>();
const accounts = computed(() => transferPartners(props.tx.account));
// Start with the account that already holds a fitting entry.
const to = ref(
  accounts.value.find((a) => counterEntries(props.tx, a.id).length)?.id ||
    (accounts.value.length === 1 ? accounts.value[0].id : ''),
);
const candidates = computed(() =>
  to.value ? counterEntries(props.tx, to.value) : [],
);
const partner = ref('');
watch(to, () => (partner.value = candidates.value[0]?.id || ''), {
  immediate: true,
});
function submit() {
  run(async () => {
    const other = candidates.value.find((x) => x.id === partner.value);
    await call('pair', {
      value: { id: props.tx.id, rev: props.tx.rev },
      to: to.value,
      partner: other && { id: other.id, rev: other.rev },
    });
    await props.done(props.tx.id);
  });
}
</script>
<template>
  <div class="sub stack">
    <strong>Als Umbuchung zuordnen</strong>
    <p v-if="!accounts.length">
      Für dieses Konto ist keine Umbuchung möglich. Ein Sparkonto muss in den
      Kontoeinstellungen des zugehörigen Kontos verknüpft sein.
    </p>
    <template v-else>
      <label
        >{{ tx.amount < 0 ? 'Geht an Konto' : 'Kommt von Konto'
        }}<select v-model="to" :disabled="busy">
          <option value="">Bitte auswählen</option>
          <option v-for="a in accounts" :key="a.id" :value="a.id">
            {{ a.name }}
          </option>
        </select></label
      >
      <template v-if="to">
        <small>{{
          candidates.length
            ? 'Passende Gegenbuchung auf dem anderen Konto:'
            : 'Auf dem anderen Konto gibt es noch keine passende Buchung. Sie wird angelegt.'
        }}</small>
        <template v-if="candidates.length">
          <label v-for="x in candidates" :key="x.id" class="check"
            ><input
              type="radio"
              v-model="partner"
              :value="x.id"
              :disabled="busy"
            /><span
              >{{ date(x.date) }} · {{ euro(x.amount) }} · {{ x.name }}</span
            ></label
          >
          <label class="check"
            ><input
              type="radio"
              v-model="partner"
              value=""
              :disabled="busy"
            />Keine davon, neu anlegen</label
          >
        </template>
      </template>
    </template>
    <div class="line">
      <button type="button" :disabled="busy" @click="emit('close')">
        Verwerfen
      </button>
      <button
        v-if="accounts.length"
        type="button"
        class="primary"
        :disabled="busy || !to"
        @click="submit"
      >
        Umbuchung speichern
      </button>
    </div>
  </div>
</template>
