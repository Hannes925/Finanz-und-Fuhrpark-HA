<script setup lang="ts">
import { ref } from 'vue';
import { call, run, download, today, busy, message } from './model';
const mode = ref('backup'),
  pw = ref(''),
  next = ref(''),
  repeat = ref('');
function reset() {
  pw.value = next.value = repeat.value = '';
}
function submit() {
  run(async () => {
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
  <h1>Sicherheit</h1>
  <form class="card stack" @submit.prevent="submit">
    <label
      >Aktion<select v-model="mode" @change="reset">
        <option value="backup">Verschlüsselte Sicherung</option>
        <option value="pin">Finanz-PIN ändern</option>
        <option value="password">App-Passwort ändern</option>
      </select></label
    >
    <p v-if="mode === 'backup'">
      Die Sicherung enthält alle Konten und Fahrzeuge und lässt sich beim
      Einrichten von 3.1 wiederherstellen. Ein eigenes Sicherungspasswort
      schützt die Datei.
    </p>
    <label v-else
      >Aktuelles App-Passwort<input required type="password" v-model="pw"
    /></label>
    <label
      >{{
        mode === 'pin'
          ? 'Neue PIN'
          : mode === 'backup'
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
    <label
      >Wiederholen<input type="password" required v-model="repeat"
    /></label>
    <button class="primary" :disabled="busy">
      {{ mode === 'backup' ? 'Sicherung herunterladen' : 'Speichern' }}
    </button>
  </form>
</template>
