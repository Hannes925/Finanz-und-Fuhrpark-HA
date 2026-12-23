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
  paired,
  name,
  date,
  cost,
  euro,
  message,
  type Row,
} from './model';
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
const result = computed(() => {
  const linked = new Map(records.matches.map((m) => [m.tx, m]));
  const used = new Set(records.matches.map((m) => m.target));
  const byAmount = new Map<number, Row[]>();
  for (const t of targets.value)
    if (!used.has(t.id) && t.kind !== 'plates') {
      if (!byAmount.has(t.value)) byAmount.set(t.value, []);
      byAmount.get(t.value)!.push(t);
    }
  const counts = new Map<string, number>();
  const all = records.tx
    .filter((t) => t.amount < 0 && !paired(t))
    .map((t) => {
      const m = linked.get(t.id);
      const matches = m
        ? []
        : (byAmount.get(-t.amount) || []).filter(
            (y) =>
              Math.abs(Date.parse(y.date) - Date.parse(t.date)) <=
              days.value * 86400000,
          );
      for (const x of matches) counts.set(x.id, (counts.get(x.id) || 0) + 1);
      return { t, m, matches };
    });
  return all
    .filter(({ t }) =>
      [t.name, t.note, name('categories', t.category)]
        .join(' ')
        .toLowerCase()
        .includes(q.value.toLowerCase()),
    )
    .map((x) => ({
      ...x,
      candidate:
        x.matches.length === 1 && counts.get(x.matches[0].id) === 1
          ? x.matches[0]
          : null,
    }))
    .sort(
      (a, b) =>
        Number(!!b.candidate) - Number(!!a.candidate) ||
        b.t.date.localeCompare(a.t.date),
    );
});
function connect(tx: string, target: string) {
  run(async () => {
    await save('matches', { tx, target });
    manual.value = '';
  });
}
function batch() {
  run(async () => {
    const pairs = result.value
      .filter((x) => x.candidate)
      .map((x) => ({ tx: x.t.id, target: x.candidate!.id }));
    if (
      !pairs.length ||
      !confirm(pairs.length + ' eindeutige Treffer verbinden?')
    )
      return;
    await call('match', { pairs });
    await load(['matches']);
    message.value = 'Verknüpfungen gespeichert';
  });
}
</script>
<template>
  <h1>Buchungsabgleich</h1>
  <p>
    Vorschläge verwenden den exakten Betrag und den Abstand in Tagen.
    Mehrdeutige Treffer bleiben offen. Versicherungen kannst du einem
    Kennzeichen zuordnen.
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
  <button class="primary" :disabled="busy" @click="batch">
    {{ result.filter((r) => r.candidate).length }} eindeutige Treffer verbinden
  </button>
  <div class="list">
    <section
      v-for="{ t, m, candidate } in result.slice(0, limit)"
      :key="t.id"
      class="stack"
    >
      <div class="line">
        <strong>{{ t.name }}</strong
        ><b>{{ euro(t.amount) }}</b>
      </div>
      <small>{{ date(t.date) }} · {{ name('categories', t.category) }}</small>
      <button v-if="m" @click="run(() => remove('matches', m))">
        {{ byId.get(m.target)?.label || 'Zuordnung' }} · Lösen
      </button>
      <template v-else
        ><button v-if="candidate" @click="connect(t.id, candidate.id)">
          {{ candidate.label }} · Verbinden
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
