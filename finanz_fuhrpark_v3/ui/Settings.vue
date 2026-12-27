<script setup lang="ts">
import { onBack } from './back';
import Catalog from './Catalog.vue';
import Rules from './Rules.vue';
import { ref } from 'vue';
import { clear, call, run, download, today, busy, message } from './model';
const pane = ref('');
const confirmation = ref('');
const replace = ref(false);
const info = ref<{ created: number | null; counts: Record<string, number> }>();
function openReset() {
  run(async () => {
    info.value = await call('reset-info');
    pane.value = 'empty';
  });
}
function downloadPrevious() {
  run(async () => {
    if (!pw.value) throw Error('Bitte aktuelles App-Passwort eingeben.');
    const backup = await call('reset-backup', { password: pw.value });
    download(
      new Blob([JSON.stringify(backup)], { type: 'application/json' }),
      'Fuhrpark-vor-Wechsel-' + info.value!.created + '.json',
    );
    message.value = 'Download angefordert. Bitte Sicherungsdatei prüfen.';
  });
}
function startEmpty() {
  run(async () => {
    if (!info.value || confirmation.value !== 'LEER') return;
    if (
      !confirm(
        'Alle Finanz- und Fuhrparkdaten einschließlich eigener Einträge sichern und aus dem aktiven Bestand entfernen? Alle Geräte werden abgemeldet.',
      )
    )
      return;
    await call('start-empty', {
      password: pw.value,
      confirmation: confirmation.value,
      counts: info.value.counts,
      replace: replace.value,
    });
    reset();
    clear(true);
    message.value = 'Der Bestand ist leer. Bitte erneut anmelden.';
  });
}
const file = ref<File>();
function leave() {
  if (!pane.value) return false;
  if (
    (confirmation.value ||
      pw.value ||
      next.value ||
      repeat.value ||
      file.value) &&
    !confirm('Ungespeicherte Eingaben verwerfen?')
  )
    return true;
  reset();
  pane.value = '';
  return true;
}
onBack(leave);
const mode = ref('backup'),
  pw = ref(''),
  next = ref(''),
  repeat = ref('');
function reset() {
  confirmation.value = '';
  replace.value = false;
  file.value = undefined;
  pw.value = next.value = repeat.value = '';
}
function submit() {
  run(async () => {
    if (mode.value === 'restore') {
      if (!file.value) throw Error('Sicherung auswählen.');
      const backup = JSON.parse(await file.value.text());
      if (
        !confirm(
          'Alle aktuellen Finanz- und Fuhrparkdaten durch die Sicherung ersetzen? Bitte zuerst eine aktuelle Sicherung herunterladen.',
        )
      )
        return;
      await call('restore', {
        password: pw.value,
        backup,
        backupPassword: next.value,
      });
      clear(true);
      message.value = 'Wiederhergestellt. Bitte erneut anmelden.';
      return;
    }
    if (next.value !== repeat.value)
      throw Error('Wiederholung stimmt nicht überein.');
    if (mode.value === 'backup') {
      const blob = await call('backup', { password: next.value });
      download(
        new Blob([JSON.stringify(blob)], { type: 'application/json' }),
        'Fuhrpark-31-' + today() + '.json',
      );
      message.value = 'Sicherung erstellt';
    } else {
      await call(mode.value, { password: pw.value, new: next.value });
      message.value = 'Gespeichert';
    }
    reset();
  });
}
</script>
<template>
  <h1>Einstellungen</h1>
  <template v-if="!pane">
    <button @click="pane = 'categories'">Kategorien</button>
    <button @click="pane = 'rules'">Zuordnungsregeln</button>
    <button
      @click="
        pane = 'security';
        mode = 'backup';
      "
    >
      Sicherung und Sicherheit
    </button>
    <button @click="openReset" :disabled="busy">
      Mit leerem Bestand starten
    </button>
  </template>
  <button v-else :disabled="busy" @click="leave">
    Zurück zu Einstellungen
  </button>
  <form
    v-if="pane === 'empty' && info"
    class="card stack"
    @submit.prevent="startEmpty"
  >
    <h2>Mit leerem Bestand starten</h2>
    <p>
      Der Wechsel entfernt alle Testdaten und alle eigenen Einträge aus Finanzen
      und Fuhrpark. App-Passwort und Finanz-PIN bleiben erhalten.
    </p>
    <div class="sub">
      <strong
        >{{ Object.values(info.counts).reduce((a, b) => a + b, 0) }} Einträge
        insgesamt</strong
      >
      <p>
        {{ info.counts.accounts || 0 }} Konten ·
        {{ info.counts.tx || 0 }} Buchungen ·
        {{ info.counts.cars || 0 }} Fahrzeuge ·
        {{ info.counts.parts || 0 }} Ersatzteile ·
        {{ info.counts.orders || 0 }} Bestellungen
      </p>
    </div>
    <p>
      Vor dem Wechsel speichert die App den gesamten bisherigen Bestand
      verschlüsselt im App-Speicher von Home Assistant. Das Sicherungspasswort
      ist das App-Passwort zum Zeitpunkt des Wechsels.
    </p>
    <label v-if="info.created || Object.keys(info.counts).length"
      >Aktuelles App-Passwort<input
        type="password"
        required
        autocomplete="current-password"
        v-model="pw"
    /></label>
    <div v-if="info.created" class="sub stack">
      <strong
        >Letzte Wechsel-Sicherung vom
        {{ new Date(info.created * 1000).toLocaleString('de-AT') }}</strong
      >
      <button type="button" @click="downloadPrevious" :disabled="busy">
        Wechsel-Sicherung herunterladen
      </button>
      <small
        >Unter „Sicherung und Sicherheit“ kannst du die Datei wiederherstellen.
        Eine Wiederherstellung ersetzt den aktuellen Bestand.</small
      >
      <label v-if="Object.keys(info.counts).length" class="check"
        ><input type="checkbox" required v-model="replace" />Die bisherige
        Wechsel-Sicherung darf überschrieben werden.</label
      >
    </div>
    <template v-if="Object.keys(info.counts).length">
      <label
        >Zur Bestätigung LEER eingeben<input
          v-model="confirmation"
          required
          autocomplete="off"
          autocapitalize="characters"
          pattern="LEER"
      /></label>
      <button
        class="primary"
        :disabled="
          busy || !pw || confirmation !== 'LEER' || (!!info.created && !replace)
        "
      >
        Sichern und leeren
      </button>
    </template>
    <p v-else>Der Bestand ist bereits leer.</p>
  </form>
  <Catalog v-if="pane === 'categories'" />
  <Rules v-if="pane === 'rules'" />
  <template v-if="pane === 'security'">
    <form class="card stack" @submit.prevent="submit">
      <label
        >Aktion<select v-model="mode" @change="reset">
          <option value="backup">Verschlüsselte Sicherung</option>
          <option value="restore">Sicherung wiederherstellen</option>
          <option value="pin">Finanz-PIN ändern</option>
          <option value="password">App-Passwort ändern</option>
        </select></label
      >
      <p v-if="mode === 'backup'">
        Die Sicherung enthält alle Konten und Fahrzeuge. Du kannst sie hier oder
        beim Einrichten von 3.1 wiederherstellen. Ein eigenes Sicherungspasswort
        schützt die Datei.
      </p>
      <label v-else
        >Aktuelles App-Passwort<input required type="password" v-model="pw"
      /></label>
      <label v-if="mode === 'restore'"
        >Sicherungsdatei (3.1)<input
          required
          type="file"
          accept=".json"
          @change="file = ($event.target as HTMLInputElement).files?.[0]"
        />Die Wiederherstellung ersetzt alle Daten und meldet alle Geräte ab.
        Passwort und PIN bleiben erhalten.</label
      >
      <label
        >{{
          mode === 'pin'
            ? 'Neue PIN'
            : ['backup', 'restore'].includes(mode)
              ? 'Sicherungspasswort'
              : 'Neues Passwort'
        }}<input
          required
          type="password"
          :minlength="mode === 'pin' ? 4 : 8"
          :maxlength="mode === 'pin' ? 4 : 512"
          autocomplete="new-password"
          v-model="next"
      /></label>
      <label v-if="mode !== 'restore'"
        >Wiederholen<input type="password" required v-model="repeat"
      /></label>
      <button class="primary" :disabled="busy">
        {{
          mode === 'backup'
            ? 'Sicherung herunterladen'
            : mode === 'restore'
              ? 'Sicherung wiederherstellen'
              : 'Speichern'
        }}
      </button>
    </form></template
  >
</template>
