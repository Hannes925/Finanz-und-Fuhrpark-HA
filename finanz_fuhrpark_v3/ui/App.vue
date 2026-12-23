<script setup lang="ts">
import { ref, computed, shallowRef, onMounted, nextTick } from 'vue'
import {
  CarFront,
  Wallet,
  Settings,
  LockKeyhole,
  ArrowLeft,
  ShieldCheck,
  HardDrive,
  ChevronRight,
} from '@lucide/vue'
import type { State, Workspace } from './domain'
import Garage from './Garage.vue'
import Finance from './Finance.vue'
const frame = ref<HTMLIFrameElement>(),
  ready = ref(false),
  exists = ref(false),
  loaded = ref(false)
const data = shallowRef<State>(),
  tab = ref(0),
  mode = ref('empty'),
  password = ref(''),
  again = ref(''),
  file = ref<File>()
const pin = ref(''),
  fallback = ref(false),
  pending = ref(-1),
  busy = ref(false),
  error = ref(''),
  editor = ref(false),
  picked = ref('')
const nav = [
  { name: 'Fuhrpark', icon: CarFront },
  { name: 'Finanzen', icon: Wallet },
  { name: 'Verwaltung', icon: Settings },
]
const api = computed(
  () =>
    (frame.value!.contentWindow as Window & { workspace: Workspace }).workspace,
)
onMounted(async () => {
  try {
    const r = await fetch('api/revision', { cache: 'no-store' })
    if (!r.ok) throw Error('Verbindung fehlgeschlagen.')
    exists.value = !!(await r.json()).revision
    loaded.value = true
  } catch (e) {
    error.value = String(e)
  }
  for (const event of ['pointerdown', 'keydown', 'scroll', 'touchstart'])
    window.addEventListener(
      event,
      () => {
        if (data.value) api.value.touch()
      },
      { capture: true, passive: true },
    )
})
function frameReady() {
  ready.value = !!api.value
  if (!ready.value) error.value = 'Werkzeuge konnten nicht geladen werden.'
}
async function run(fn: () => Promise<void>) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    await fn()
  } catch (e) {
    error.value = (e as Error).message || String(e)
  } finally {
    busy.value = false
  }
}
function start() {
  run(async () => {
    if (
      !exists.value &&
      mode.value !== 'restore' &&
      (password.value.length < 8 || password.value !== again.value)
    )
      throw Error(
        'Mindestens acht Zeichen und eine identische Wiederholung eingeben.',
      )
    if (!exists.value && mode.value === 'restore' && !file.value)
      throw Error('Bitte eine Sicherung auswählen.')
    data.value = await api.value.start(
      password.value,
      exists.value ? 'open' : mode.value,
      (await file.value?.text()) || '',
    )
    password.value = again.value = ''
    file.value = undefined
  })
}
function go(i: number) {
  error.value = ''
  pin.value = ''
  pending.value = -1
  fallback.value = false
  if (i === 0) api.value.relock()
  if (tab.value === 0 && i !== 0 && data.value?.financePin) {
    pending.value = i
    return
  }
  tab.value = i
  window.scrollTo(0, 0)
}
function verify() {
  run(async () => {
    const value = pin.value
    pin.value = ''
    await api.value.verify(value, fallback.value)
    tab.value = pending.value
    pending.value = -1
  })
}
function tools(section: string, id?: string, action?: string, target?: string) {
  run(async () => {
    editor.value = true
    await nextTick()
    api.value.show(section, id, action, target)
  })
}
function finish() {
  run(async () => {
    data.value = await api.value.finish()
    editor.value = false
    go(0)
  })
}
function save(next: State, done: () => void) {
  run(async () => {
    data.value = await api.value.commit(next)
    done()
  })
}
function lock() {
  if (!busy.value) location.reload()
}
</script>
<template>
  <div v-show="editor" class="editor">
    <header>
      <button @click="finish"><ArrowLeft /> Zurück zu V3</button
      ><small>Werkzeuge</small>
    </header>
    <iframe
      ref="frame"
      title="Bearbeitungswerkzeuge"
      src="editor"
      @load="frameReady"
    />
  </div>
  <aside v-if="error" class="error" role="alert" @click="error = ''">
    {{ error }} ×
  </aside>
  <main v-if="!data" class="entry">
    <form class="sheet" @submit.prevent="start">
      <div class="brand">
        <i><CarFront /></i> Finanz &amp; Fuhrpark
      </div>
      <small>VERSION 3.0 · BETA 1</small>
      <h1>
        {{ exists ? 'Willkommen zurück' : 'Eigene Datenbank einrichten' }}
      </h1>
      <p v-if="!exists">
        Version 2 bleibt unverändert. Sicherungen werden als unabhängige Kopie
        übernommen.
      </p>
      <label v-if="!exists"
        >Starten mit<select v-model="mode">
          <option value="empty">Leerem Girokonto</option>
          <option value="demo">Erfundenen Testdaten</option>
          <option value="restore">V2- oder V3-Sicherung</option>
        </select></label
      >
      <label v-if="!exists && mode === 'restore'"
        >Verschlüsselte Sicherung<input
          required
          type="file"
          accept=".json"
          @change="file = ($event.target as HTMLInputElement).files?.[0]"
      /></label>
      <label
        >{{ mode === 'restore' ? 'Passwort der Sicherung' : 'App-Passwort'
        }}<input
          required
          type="password"
          v-model="password"
          :autocomplete="exists ? 'current-password' : 'new-password'"
      /></label>
      <label v-if="!exists && mode !== 'restore'"
        >Passwort wiederholen<input
          required
          type="password"
          v-model="again"
          autocomplete="new-password"
      /></label>
      <button class="primary" :disabled="busy || !loaded || !ready">
        {{
          busy
            ? 'Bitte warten …'
            : exists
              ? 'Entsperren'
              : mode === 'restore'
                ? 'Kopie übernehmen'
                : 'Einrichten'
        }}<ChevronRight />
      </button>
      <small
        ><ShieldCheck /> Für echte Daten Home Assistant über HTTPS öffnen.
        Passwort sicher aufbewahren.</small
      >
    </form>
  </main>
  <div v-else-if="!editor" class="shell">
    <nav>
      <div class="brand">
        <i><CarFront /></i>Finanz &amp; Fuhrpark
      </div>
      <small>3.0 · BETA 1</small>
      <button
        v-for="(n, i) in nav"
        :key="i"
        :class="{ active: i === tab }"
        @click="go(i)"
      >
        <component :is="n.icon" />{{ n.name }}
      </button>
      <button @click="lock"><LockKeyhole /> Sperren</button>
    </nav>
    <main class="content">
      <header>
        <small
          ><HardDrive /> {{ data.demo ? 'TESTDATEN' : 'LOKAL' }} · V3 BETA
          1</small
        ><span v-if="busy">Bitte warten …</span
        ><button v-if="tab" @click="go(0)">Werkstattmodus</button>
      </header>
      <Garage
        v-if="tab === 0"
        :data="data"
        :api="api"
        v-model="picked"
        @tools="tools"
        @save="save"
      />
      <Finance v-else-if="tab === 1" :data="data" @tools="tools" @save="save" />
      <section v-else>
        <h1>Verwaltung</h1>
        <p>
          Diese Datenbank ist von Version 2 getrennt. Es gibt keine automatische
          Synchronisierung.
        </p>
        <div class="tiles">
          <button class="card" @click="run(() => api.backup())">
            Verschlüsselte Sicherung herunterladen <HardDrive />
          </button>
          <button
            v-for="s in [
              'Übersicht',
              'Import',
              'Kategorien',
              'Datensicherung',
              'Finanz-PIN',
              'Buchungsabgleich',
            ]"
            class="card"
            @click="tools(s)"
          >
            {{ s }} <ChevronRight />
          </button>
        </div>
        <p>
          Für die Übernahme aus Version 2 eine verschlüsselte JSON-Sicherung
          verwenden. Vor dem Ersetzen vorhandener Daten eine eigene Sicherung
          herunterladen.
        </p>
      </section>
    </main>
  </div>
  <div class="overlay" v-if="pending !== -1">
    <form class="sheet" @submit.prevent="verify">
      <h2>Finanzen entsperren</h2>
      <label
        >{{ fallback ? 'App-Passwort' : 'Vierstellige PIN'
        }}<input
          autofocus
          required
          type="password"
          :inputmode="fallback ? 'text' : 'numeric'"
          v-model="pin"
      /></label>
      <button class="primary">Entsperren</button
      ><button
        type="button"
        @click="
          fallback = !fallback;
          pin = ''
        "
      >
        {{ fallback ? 'PIN verwenden' : 'App-Passwort verwenden' }}</button
      ><button type="button" @click="go(0)">Abbrechen</button>
    </form>
  </div>
</template>
