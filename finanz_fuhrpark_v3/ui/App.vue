<script setup lang="ts">
import { ref, onMounted, watch } from 'vue';
import {
  CarFront,
  Wallet,
  Lock,
  ShieldCheck,
  ArrowRight,
  Database,
  ChevronDown,
} from '@lucide/vue';
import {
  clear,
  run,
  call,
  fleet,
  finance,
  logged,
  unlocked,
  message,
  error,
  busy,
  section,
  load,
  records,
  selected,
  label,
} from './model';
import Registry from './Registry.vue';
import Home from './Home.vue';
import Match from './Match.vue';
import Settings from './Settings.vue';
const initial = ref(false),
  ready = ref(false),
  pw = ref(''),
  again = ref(''),
  pin = ref(''),
  confirmPin = ref(''),
  mode = ref('empty'),
  file = ref<File>(),
  backupPW = ref(''),
  ask = ref(false);
const fleetTabs = [
  'home',
  'fuel',
  'service',
  'parts',
  'orders',
  'shop',
  'plates',
  'stats',
];
const financeTabs = ['home', 'accounts', 'categories', 'matches', 'settings'];
let active = Date.now();
function scrub() {
  pw.value = again.value = pin.value = confirmPin.value = backupPW.value = '';
  file.value = undefined;
  ask.value = false;
}
function lock() {
  void call('logout').catch(() => {});
  clear(true);
  scrub();
}
onMounted(async () => {
  for (const e of ['pointerdown', 'keydown', 'scroll'])
    window.addEventListener(
      e,
      () => {
        active = Date.now();
      },
      { passive: true, capture: true },
    );
  setInterval(() => {
    if (logged.value && Date.now() - active >= 295000) lock();
  }, 1000);
  window.addEventListener('pagehide', () => {
    if (logged.value) lock();
  });
  try {
    const r = await fetch('api/status');
    if (!r.ok) throw Error();
    initial.value = !(await r.json()).ready;
    ready.value = true;
  } catch {
    error.value = 'Verbindung fehlgeschlagen. Bitte App erneut öffnen.';
  }
});
function login() {
  run(async () => {
    if (
      initial.value &&
      (pw.value !== again.value || pin.value !== confirmPin.value)
    )
      throw Error(
        'Passwort oder PIN stimmt nicht mit der Wiederholung überein.',
      );
    const backup =
      initial.value && mode.value === 'restore'
        ? JSON.parse(await file.value!.text())
        : undefined;
    await call(initial.value ? 'setup' : 'login', {
      password: pw.value,
      pin: pin.value,
      backup,
      backupPassword: backupPW.value,
      demo: mode.value === 'demo',
    });
    initial.value = false;
    scrub();
    await load(fleet);
    logged.value = true;
    active = Date.now();
  });
}
function open() {
  run(async () => {
    const n = pin.value;
    pin.value = '';
    await call('unlock', { pin: n });
    try {
      await load(finance);
      ask.value = false;
      unlocked.value = true;
      section.value = 'home';
    } catch (e) {
      await call('lock');
      clear();
      throw e;
    }
  });
}
function garage() {
  if (busy.value || !unlocked.value) return;
  clear();
  run(async () => {
    try {
      await call('lock');
    } catch {
      lock();
    }
  });
}
const accountId = ref('');
function openAccount(id = '') {
  if (busy.value || !unlocked.value) return;
  accountId.value = id;
  go('tx');
}
watch(section, (k) => {
  if (k !== 'tx') accountId.value = '';
});
function go(k: string) {
  if (!busy.value) {
    section.value = k;
    message.value = error.value = '';
    window.scrollTo(0, 0);
  }
}
</script>
<template>
  <div
    v-if="error || message"
    class="toast"
    :class="{ bad: error }"
    role="alert"
    @click="error = message = ''"
  >
    {{ error || message }} ×
  </div>
  <div class="entry" v-if="!logged">
    <form class="sheet" @submit.prevent="login">
      <div class="brand">
        <CarFront /> Finanz &amp; Fuhrpark <small>3.1</small>
      </div>
      <h1>{{ initial ? 'Neu einrichten' : 'Anmelden' }}</h1>
      <template v-if="initial">
        <p>
          Eigener Datenbestand für 3.1. Vorhandene Installationen werden nicht
          eingelesen.
        </p>
        <label
          >Starten mit<select v-model="mode">
            <option value="demo">Erfundenen Testdaten</option>
            <option value="empty">Leerem Girokonto</option>
            <option value="restore">3.1-Sicherung</option>
          </select></label
        >
        <p v-if="mode === 'demo'" class="negative">
          Testdaten werden dauerhaft gespeichert. Für eigene Buchungen ein
          leeres Konto wählen.
        </p>
        <template v-if="mode === 'restore'"
          ><input
            required
            type="file"
            accept=".json"
            @change="
              file = ($event.target as HTMLInputElement).files?.[0]
            " /><label
            >Passwort der Sicherung<input
              v-model="backupPW"
              type="password"
              required /></label
        ></template>
      </template>
      <label
        >App-Passwort<input
          type="password"
          v-model="pw"
          minlength="8"
          required
          :autocomplete="initial ? 'new-password' : 'current-password'"
      /></label>
      <template v-if="initial"
        ><label
          >Passwort wiederholen<input
            type="password"
            minlength="8"
            required
            v-model="again"
        /></label>
        <div class="grid">
          <label
            >Finanz-PIN<input
              type="password"
              inputmode="numeric"
              pattern="[0-9]{4}"
              required
              v-model="pin"
              maxlength="4" /></label
          ><label
            >PIN wiederholen<input
              type="password"
              inputmode="numeric"
              pattern="[0-9]{4}"
              required
              v-model="confirmPin"
              maxlength="4"
          /></label>
        </div>
        <p>
          Passwort ab 8 Zeichen, PIN mit 4 Ziffern. Beide sicher aufbewahren.
          Ohne PIN ist der Finanzbereich nicht wiederherstellbar.
        </p></template
      >
      <button class="primary" :disabled="busy || !ready">
        {{ busy ? 'Bitte warten …' : initial ? 'Einrichten' : 'Öffnen' }}
        <ArrowRight />
      </button>
      <small>Für echte Daten Home Assistant über HTTPS öffnen.</small>
    </form>
  </div>
  <div v-else class="shell">
    <aside>
      <div class="brand">
        <CarFront /> Finanz &amp; Fuhrpark <small>3.1</small>
      </div>
      <div class="switch">
        <button :class="{ active: !unlocked }" @click="garage">
          <CarFront />Fuhrpark</button
        ><button
          :class="{ active: unlocked }"
          @click="!unlocked && (ask = true)"
        >
          <Wallet />Finanzen
        </button>
      </div>
      <nav>
        <button
          v-for="k in unlocked ? financeTabs : fleetTabs"
          :class="{
            current: section === k || (section === 'tx' && k === 'accounts'),
          }"
          @click="go(k)"
        >
          {{ label[k] }}
        </button>
      </nav>
      <button class="lock" @click="lock" :disabled="busy">
        <Lock />Sperren
      </button>
    </aside>
    <section class="content">
      <header>
        <small
          ><Database /> {{ unlocked ? 'FINANZEN' : 'WERKSTATT' }} · 3.1</small
        ><button v-if="unlocked" @click="garage">
          <ShieldCheck />Finanzen sperren
        </button>
        <select
          v-else-if="section !== 'home'"
          v-model="selected"
          aria-label="Fahrzeug auswählen"
        >
          <option value="">Alle Fahrzeuge</option>
          <option v-for="c in records.cars" :value="c.id">{{ c.name }}</option>
        </select>
      </header>
      <Home
        @open-account="openAccount"
        v-if="['home', 'stats', 'shop'].includes(section)"
        :key="String(unlocked) + section"
      />
      <Match v-else-if="section === 'matches'" /><Settings
        v-else-if="section === 'settings'"
      />
      <Registry
        v-else
        :key="section + accountId"
        :kind="section"
        :account-id="accountId"
        @open-account="openAccount"
        @back="go('accounts')"
      />
    </section>
  </div>
  <div class="overlay" v-if="ask">
    <form class="sheet" @submit.prevent="open">
      <h2>Finanzen entsperren</h2>
      <label
        >Vierstellige Finanz-PIN<input
          autofocus
          type="password"
          inputmode="numeric"
          pattern="[0-9]{4}"
          maxlength="4"
          required
          v-model="pin"
      /></label>
      <div class="line">
        <button
          type="button"
          @click="
            ask = false;
            pin = '';
            error = '';
          "
          :disabled="busy"
        >
          Abbrechen</button
        ><button class="primary" :disabled="busy">Entsperren</button>
      </div>
    </form>
  </div>
</template>
