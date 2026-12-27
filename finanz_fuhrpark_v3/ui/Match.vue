<script setup lang="ts">
import { computed, ref } from 'vue';
import {
  call,
  records,
  run,
  save,
  remove,
  load,
  busy,
  name,
  date,
  cost,
  euro,
  message,
  type Row,
} from './model';
import { findMatches, offerLinks } from './matching';
const days = ref(7),
  q = ref(''),
  manual = ref(''),
  choice = ref(''),
  limit = ref(60);
const targets = computed(() =>
  ['fuel', 'orders', 'service', 'plates'].flatMap((k) =>
    records[k].map((x) => ({
      id: x.id,
      date: x.date,
      value: cost(x),
      label:
        k === 'plates'
          ? 'Versicherung · ' + x.name
          : (k === 'fuel' ? name('cars', x.car) + ' · Tanken' : x.name) +
            ' · ' +
            date(x.date) +
            ' · ' +
            euro(cost(x)),
      kind: k,
    })),
  ),
);
const byId = computed(() => new Map(targets.value.map((t) => [t.id, t])));
const result = computed(() =>
  findMatches(days.value)
    .filter(({ t }) =>
      [t.name, t.note, name('categories', t.category)]
        .join(' ')
        .toLowerCase()
        .includes(q.value.toLowerCase()),
    )
    .map((x) => ({
      ...x,
      label: x.candidate && byId.value.get(x.candidate.id)?.label,
    }))
    .sort(
      (a, b) =>
        Number(!!b.candidate) - Number(!!a.candidate) ||
        b.t.date.localeCompare(a.t.date),
    ),
);
function insurances() {
  run(async () => {
    const p = await call('insurance', { preview: true });
    if (!p.rows.length) {
      message.value = p.plates
        ? 'Keine offene Versicherungszahlung mit einem Kennzeichen aus dem Fuhrpark gefunden.'
        : 'Im Fuhrpark ist noch kein Kennzeichen angelegt.';
      return;
    }
    const n = await offerLinks([], p.rows);
    if (n !== null) message.value = n + ' Versicherungszahlung(en) verknüpft';
  });
}
function release(m: Row) {
  run(async () => {
    await remove('matches', m);
    await load(['tx']);
  });
}
function connect(tx: string, target: string) {
  run(async () => {
    await save('matches', { tx, target });
    manual.value = '';
  });
}
function batch() {
  run(async () => {
    // The search only narrows the list, so it narrows the offer as well.
    const n = await offerLinks(
      result.value.filter((x) => x.candidate),
      [],
    );
    if (n !== null) message.value = n + ' Verknüpfungen gespeichert';
  });
}
</script>
<template>
  <h1>Buchungsabgleich</h1>
  <p>
    Vorschläge verwenden den Betrag und den Abstand in Tagen, bei Tankungen mit
    einem Cent Spielraum. Mehrdeutige Treffer bleiben offen. Versicherungen
    werden über das Kennzeichen im Verwendungszweck erkannt.
  </p>
  <div class="grid">
    <label>Freitext<input v-model="q" /></label
    ><label
      >Abstand in Tagen<input
        type="number"
        min="0"
        max="60"
        v-model.number="days"
    /></label>
  </div>
  <button
    class="primary"
    :disabled="busy || !result.some((r) => r.candidate)"
    @click="batch"
  >
    {{ result.filter((r) => r.candidate).length }} eindeutige Treffer verbinden
  </button>
  <button :disabled="busy" @click="insurances">
    Versicherungen nach Kennzeichen verknüpfen
  </button>
  <div class="list">
    <section
      v-for="{ t, m, candidate, label } in result.slice(0, limit)"
      :key="t.id"
      class="stack"
    >
      <div class="line">
        <strong>{{ t.name }}</strong><b>{{ euro(t.amount) }}</b>
      </div>
      <small>{{ date(t.date) }} · {{ name('categories', t.category) }}</small>
      <button v-if="m" @click="release(m)">
        {{ byId.get(m.target)?.label || 'Zuordnung' }} · Lösen
      </button>
      <template v-else
        ><button v-if="candidate" @click="connect(t.id, candidate.id)">
          {{ label }} · Verbinden
        </button>
        <button
          v-if="manual !== t.id"
          @click="
            manual = t.id;
            choice = '';
          "
        >
          Manuell auswählen
        </button>
        <template v-else
          ><select v-model="choice">
            <option value="">Ziel wählen</option>
            <option v-for="x in targets" :value="x.id">
              {{ x.label }}
            </option></select
          ><button :disabled="!choice" @click="connect(t.id, choice)">
            Verbinden
          </button></template
        ></template
      >
    </section>
  </div>
  <button v-if="result.length > limit" @click="limit += 100">
    Weitere anzeigen
  </button>
</template>
