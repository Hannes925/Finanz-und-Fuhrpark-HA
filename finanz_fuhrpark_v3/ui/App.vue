<script setup lang="ts">
import { localBack } from './back';
import { answerPick, question } from './pick';
import PickList from './PickList.vue';
import { ref, onMounted, watch } from 'vue';
import {
  CarFront,
  Wallet,
  Lock,
  ShieldCheck,
  ArrowRight,
  ArrowLeft,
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
const financeTabs = ['home', 'accounts', 'matches', 'settings'];
let active = Date.now(),
  pinged = 0;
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
  for (const e of ['pointerdown', 'keydown', 'input', 'scroll'])
    window.addEventListener(
      e,
      () => {
        active = Date.now();
      },
      { passive: true, capture: true },
    );
  setInterval(() => {
    if (!logged.value) return;
    if (Date.now() - active >= 295000) lock();
    // Typing alone sends nothing. Keep the server session as long as the user is active.
    else if (active > pinged && Date.now() - pinged >= 60000) {
      pinged = Date.now();
      void call('ping').catch(() => {});
    }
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
const exitPrompt = ref(false);
type View = { section: string; account?: string };
const trail: View[] = [];
let returning = false,
  leaving = false;
function guard() {
  if (logged.value && !leaving && !history.state?.ffGuard)
    history.pushState({ ffGuard: true }, '');
}
watch(logged, (v) => {
  exitPrompt.value = false;
  trail.length = 0;
  if (v) guard();
});
watch(unlocked, () => {
  trail.length = 0;
  exitPrompt.value = false;
});
watch(
  section,
  (current, prev) => {
    if (returning || current === 'home' || !logged.value) {
      if (current === 'home') trail.length = 0;
      return;
    }
    if (current === 'accounts' && prev === 'tx') {
      if (trail.at(-1)?.section === 'accounts') trail.pop();
      return;
    }
    if (current === 'tx' && prev !== 'accounts')
      trail.push({ section: 'home' }, { section: 'accounts' });
    else if (trail.at(-1)?.section === current) trail.pop();
    else
      trail.push({
        section: prev,
        account: prev === 'tx' ? accountId.value : undefined,
      });
    if (trail.length > 50) trail.shift();
  },
  { flush: 'sync' },
);
function back() {
  // An open list waits for the user while the action behind it is busy.
  if (question.value) return answerPick(null);
  if (!logged.value || busy.value) return;
  if (exitPrompt.value) {
    exitPrompt.value = false;
    return;
  }
  if (ask.value) {
    ask.value = false;
    pin.value = '';
    error.value = '';
    return;
  }
  if (localBack()) return;
  if (section.value !== 'home') {
    returning = true;
    const view = trail.pop();
    accountId.value = view?.account || '';
    go(view?.section || 'home');
    returning = false;
  } else if (unlocked.value) garage();
  else exitPrompt.value = true;
}
function exitApp() {
  const steps = history.state?.ffGuard ? 2 : 1;
  leaving = true;
  lock();
  history.go(-steps);
  setTimeout(() => {
    leaving = false;
    guard();
  }, 700);
}
onMounted(() => {
  window.addEventListener('popstate', () => {
    if (!logged.value || leaving || history.state?.ffGuard) return;
    guard();
    back();
  });
  window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && logged.value) {
      e.preventDefault();
      back();
    }
  });
});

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
        <CarFront /> Finanz &amp; Fuhrpark <small>3.6.1</small>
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
        <CarFront /> Finanz &amp; Fuhrpark <small>3.6.1</small>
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
        <button type="button" aria-label="Zurück" @click="back">
          <ArrowLeft />
        </button>
        <small
          ><Database /> {{ unlocked ? 'FINANZEN' : 'WERKSTATT' }} · 3.6.1</small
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
  <PickList v-if="question" />
  <div
    class="overlay"
    v-if="exitPrompt"
    role="dialog"
    aria-modal="true"
    aria-label="App verlassen"
  >
    <div class="sheet">
      <h2>Finanz und Fuhrpark verlassen?</h2>
      <p>Die App wird gesperrt.</p>
      <div class="line">
        <button @click="exitPrompt = false">Abbrechen</button
        ><button class="primary" @click="exitApp">Verlassen</button>
      </div>
    </div>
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
