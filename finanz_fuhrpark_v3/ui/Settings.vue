<script setup lang="ts">
import { onBack } from './back';
import Registry from './Registry.vue';
import { ref } from 'vue';
import { clear, call, run, download, today, busy, message } from './model';
const pane = ref('');
const file = ref<File>();
function leave() {
  if (!pane.value) return false;
  if (
    (pw.value || next.value || repeat.value || file.value) &&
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
    <button
      @click="
        pane = 'security';
        mode = 'backup';
      "
    >
      Sicherung und Sicherheit
    </button>
  </template>
  <button v-else @click="leave">Zurück zu Einstellungen</button>
  <Registry v-if="pane === 'categories'" kind="categories" />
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
