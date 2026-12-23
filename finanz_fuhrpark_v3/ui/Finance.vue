<script setup lang="ts">
import Spending from './Spending.vue'
import { computed, ref, watch } from 'vue'
import { Plus, ArrowLeftRight, Search, SlidersHorizontal } from '@lucide/vue'
import {
  type State,
  type Account,
  type Tx,
  balance,
  opening,
  cents,
  today,
  money,
  match,
  date,
  newest,
  sum,
  uid,
} from './domain'
const props = defineProps<{ data: State }>()
const emit = defineEmits<{
  tools: [section: string, id?: string, action?: string, target?: string]
  save: [d: State, done: () => void]
}>()
const account = ref(''),
  q = ref(''),
  from = ref(''),
  to = ref(''),
  low = ref(''),
  high = ref(''),
  cat = ref(''),
  exact = ref(false),
  limit = ref(50),
  more = ref(false)
const modal = ref(''),
  msg = ref(''),
  a = ref<Account>(),
  end = ref(today()),
  known = ref(''),
  start = ref('')
const tx = ref<Tx>(),
  amount = ref(''),
  dest = ref('')
const entries = computed(() => newest(props.data.tx))
const accounts = computed(() =>
  props.data.accounts.map((a) => ({
    ...a,
    balance: balance(a, props.data.tx, today()),
  })),
)
const totals = computed(() => accounts.value.reduce((n, a) => n + a.balance, 0))
const names = computed(() => new Map(accounts.value.map((x) => [x.id, x.name])))
const linked = computed(
  () => new Set(props.data.fleet.links.flatMap((l) => l.txIds || [l.tx])),
)
const range = computed(() => {
  try {
    const min = low.value ? cents(low.value) : -Infinity
    return [
      min,
      exact.value && low.value
        ? min
        : !exact.value && high.value
          ? cents(high.value)
          : Infinity,
    ]
  } catch {
    return null
  }
})
const rows = computed(() =>
  entries.value.filter(
    (t) =>
      range.value &&
      (!account.value || t.account === account.value) &&
      match(q.value, t.payee, t.notes) &&
      (!from.value || t.date >= from.value) &&
      (!to.value || t.date <= to.value) &&
      t.amount >= range.value[0] &&
      t.amount <= range.value[1] &&
      (!cat.value || t.group === cat.value),
  ),
)
const flow = computed(() => rows.value.filter((t) => !t.transfer))
const income = computed(() => sum(flow.value.filter((t) => t.amount > 0)))
const expense = computed(() => sum(flow.value.filter((t) => t.amount < 0)))
watch(rows, () => (limit.value = 50))
function reset() {
  account.value =
    q.value =
    from.value =
    to.value =
    low.value =
    high.value =
    cat.value =
      ''
  exact.value = false
}
function edit(acc?: Account) {
  msg.value = ''
  modal.value = 'Konto'
  known.value = ''
  end.value = today()
  a.value = acc
    ? { ...acc }
    : { id: uid(), name: '', start: 0, startDate: today() }
  start.value = (a.value.start / 100).toFixed(2).replace('.', ',')
}
function calculate() {
  try {
    start.value = (
      opening(a.value!, props.data.tx, end.value, cents(known.value)) / 100
    )
      .toFixed(2)
      .replace('.', ',')
    msg.value = 'Vorschlag übernommen. Bitte vor dem Speichern prüfen.'
  } catch (e) {
    msg.value = (e as Error).message
  }
}
function booking(transfer = false) {
  msg.value = ''
  modal.value = transfer ? 'Umbuchung' : 'Buchung'
  amount.value = ''
  dest.value = ''
  tx.value = {
    id: uid(),
    date: today(),
    account: account.value || accounts.value[0].id,
    amount: 0,
    payee: '',
    group: '',
    cat: '',
    notes: '',
  }
}
function submit() {
  try {
    const d = structuredClone(props.data)
    if (modal.value === 'Konto') {
      const v = {
        ...a.value!,
        start: cents(start.value),
        name: a.value!.name.trim(),
      }
      if (!v.name) throw Error('Kontoname fehlt.')
      const i = d.accounts.findIndex((x) => x.id === v.id)
      const early = d.tx.filter(
        (t) => t.account === v.id && t.date < v.startDate,
      )
      if (
        early.length &&
        !confirm(
          early.length +
            ' Buchungen liegen vor Kontostart und zählen nicht zum Saldo. Speichern?',
        )
      )
        return
      if (i < 0) d.accounts.push(v)
      else d.accounts[i] = v
    } else {
      const t = { ...tx.value!, amount: cents(amount.value) }
      if (!t.amount) throw Error('Betrag darf nicht null sein.')
      if (modal.value === 'Umbuchung') {
        if (t.account === dest.value || !dest.value)
          throw Error('Bitte ein anderes Zielkonto wählen.')
        t.amount = -Math.abs(t.amount)
        t.transfer = uid()
        t.payee = t.payee.trim() || 'Umbuchung'
        d.tx.push({ ...t, id: uid(), account: dest.value, amount: -t.amount })
      }
      if (
        d.accounts.some(
          (a) =>
            (a.id === t.account ||
              (modal.value === 'Umbuchung' && a.id === dest.value)) &&
            a.startDate > t.date,
        ) &&
        !confirm(
          'Das Datum liegt vor dem Start eines beteiligten Kontos. Trotzdem speichern?',
        )
      )
        return
      d.tx.push(t)
    }
    emit('save', d, () => {
      modal.value = ''
      reset()
    })
  } catch (e) {
    msg.value = (e as Error).message
  }
}
</script>
<template>
  <div class="line">
    <h1>Finanzen</h1>
    <button @click="emit('tools', 'Import')">Import</button>
  </div>
  <div class="hero">
    <small>Kontostand heute · alle Konten</small>
    <h1>{{ money(totals) }}</h1>
    <div class="line">
      <button @click="edit()"><Plus /> Konto</button
      ><button @click="emit('tools', 'Konten')">Konten verwalten</button>
    </div>
  </div>
  <div class="rail">
    <button
      v-for="x in accounts"
      :class="{ chosen: account === x.id }"
      @click="account = account === x.id ? '' : x.id"
    >
      <small>{{ x.name }}</small
      ><b>{{ money(x.balance) }}</b>
    </button>
  </div>
  <div class="line">
    <h2>Buchungen</h2>
    <button
      v-if="account"
      @click="edit(data.accounts.find((x) => x.id === account))"
    >
      Konto bearbeiten
    </button>
  </div>
  <div class="line">
    <button class="primary" @click="booking()"><Plus />Buchung</button
    ><button @click="booking(true)" :disabled="accounts.length < 2">
      <ArrowLeftRight /> Umbuchung</button
    ><button @click="emit('tools', 'Buchungen')">Mehrfachzuordnung</button>
  </div>
  <div class="search">
    <Search /><input
      placeholder="Buchungstext, Verwendungszweck"
      v-model="q"
    /><button @click="more = !more"><SlidersHorizontal /> Filter</button>
  </div>
  <div v-if="more" class="grid card">
    <label>Von<input type="date" v-model="from" /></label
    ><label>Bis<input type="date" v-model="to" /></label>
    <label
      >Kategorie<select v-model="cat">
        <option value="">Alle</option>
        <option v-for="(_, k) in data.categories">{{ k }}</option>
      </select></label
    >
    <label class="check"
      ><input type="checkbox" v-model="exact" />Exakter Betrag</label
    >
    <label
      >{{ exact ? 'Betrag' : 'Betrag von'
      }}<input v-model="low" placeholder="-50,00" /></label
    ><label v-if="!exact">Betrag bis<input v-model="high" /></label
    ><button @click="reset">Zurücksetzen</button>
    <p v-if="!range">Betrag prüfen.</p>
  </div>
  <p>
    {{ rows.length }} Treffer · ohne Umbuchungen
    <b class="plus">{{ money(income) }}</b> /
    <b class="minus">{{ money(expense) }}</b>
  </p>
  <Spending :entries="flow" />
  <div class="list">
    <button
      class="row"
      v-for="t in rows.slice(0, limit)"
      :key="t.id"
      @click="emit('tools', 'Buchungen', undefined, 'editTx', t.id)"
    >
      <span
        ><b>{{ t.payee || 'Buchung' }}</b
        ><small
          >{{ date(t.date) }} · {{ names.get(t.account) }} ·
          {{ t.transfer ? 'Umbuchung' : t.cat || t.group || 'Offen' }}
          {{ linked.has(t.id) ? ' · Fuhrpark' : '' }}</small
        ></span
      ><b :class="t.amount < 0 ? 'minus' : 'plus'">{{ money(t.amount) }}</b>
    </button>
  </div>
  <button v-if="rows.length > limit" @click="limit += 100">
    Weitere anzeigen
  </button>
  <div v-if="modal" class="overlay">
    <form class="sheet" @submit.prevent="submit">
      <h2>{{ modal }}</h2>
      <template v-if="modal === 'Konto' && a"
        ><label>Kontoname<input required v-model="a.name" /></label
        ><label
          >Startdatum<input type="date" required v-model="a.startDate" /></label
        ><label>Anfangssaldo (€)<input required v-model="start" /></label>
        <details>
          <summary>Anfangssaldo berechnen</summary>
          <p>Alle Buchungen einschließlich Stichtag müssen vollständig sein.</p>
          <label>Stichtag<input type="date" v-model="end" /></label
          ><label>Tagesendsaldo (€)<input v-model="known" /></label
          ><button type="button" @click="calculate">Berechnen</button>
        </details></template
      >
      <template v-else-if="tx"
        ><label
          >Konto<select v-model="tx.account">
            <option v-for="x in accounts" :value="x.id">{{ x.name }}</option>
          </select></label
        >
        <label v-if="modal === 'Umbuchung'"
          >Zielkonto<select required v-model="dest">
            <option value="">Auswählen</option>
            <option
              v-for="x in accounts.filter((x) => x.id !== tx?.account)"
              :value="x.id"
            >
              {{ x.name }}
            </option>
          </select></label
        >
        <label>Datum<input type="date" required v-model="tx.date" /></label
        ><label
          >Buchungstext<input
            :required="modal === 'Buchung'"
            v-model="tx.payee" /></label
        ><label
          >Betrag (€) {{ modal === 'Buchung' ? '· Ausgaben negativ' : ''
          }}<input required v-model="amount"
        /></label>
        <div v-if="modal === 'Buchung'" class="grid">
          <label
            >Kategorie<select v-model="tx.group" @change="tx.cat = ''">
              <option value="">Offen</option>
              <option v-for="(_, k) in data.categories">{{ k }}</option>
            </select></label
          ><label
            >Unterkategorie<select v-model="tx.cat">
              <option value="">–</option>
              <option v-for="k in data.categories[tx.group]">{{ k }}</option>
            </select></label
          >
        </div>
        <label>Notiz<input v-model="tx.notes" /></label
      ></template>
      <p v-if="msg">{{ msg }}</p>
      <div class="line">
        <button type="button" @click="modal = ''">Abbrechen</button
        ><button class="primary">Speichern</button>
      </div>
    </form>
  </div>
</template>
