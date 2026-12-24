<script setup lang="ts">
import { computed, ref, reactive } from 'vue';
import Editor from './Editor.vue';
import {
  type Row,
  type Basket,
  type Offer,
  amount,
  cheapest,
  partOffers,
  suppliers,
  shoppingChoices,
  quotedPrices,
  supplierKey,
  supplierName,
  freightFor,
  fmt,
  euro,
  date,
  title,
  run,
  save,
  busy,
} from './model';
const props = defineProps<{ parts: Row[] }>();
type Entry = { part: Row; qty: number; offer?: Offer };
type Group = { key: string; dealer: string; items: Entry[]; subtotal: number };
const inputs = reactive(new Map<string, string>());
const draft = ref<Basket>();
const manual = ref(false);
function shipping(g: Group) {
  if (!g.key) return 0;
  const input = inputs.get(g.key);
  if (input === undefined) return freightFor(g.key)?.shipping ?? 0;
  try {
    const cents = amount(input);
    if (cents >= 0 && cents <= 1e12) return cents;
  } catch {}
  return null;
}
function remember(g: Group) {
  const cents = shipping(g);
  if (cents === null) return;
  run(async () => {
    await save('freight', {
      ...freightFor(g.key),
      name: g.key,
      shipping: cents,
    });
    inputs.delete(g.key);
  });
}
function order(g: Group) {
  const cents = shipping(g);
  if (cents === null) return;
  draft.value = {
    dealer: g.dealer,
    shipping: cents,
    items: g.items.map((x) => ({
      part: x.part.id,
      qty: x.qty,
      offer: x.offer,
    })),
  };
}
function options(id: string) {
  const known = partOffers.value.get(id);
  return suppliers.value
    .map((name) => ({
      name,
      key: supplierKey(name),
      offer: known?.get(supplierKey(name)),
    }))
    .sort(
      (a, b) => (a.offer?.price ?? Infinity) - (b.offer?.price ?? Infinity),
    );
}
function selectSupplier(id: string, event: Event) {
  const key = (event.target as HTMLSelectElement).value;
  if (key) shoppingChoices.set(id, key);
  else shoppingChoices.delete(id);
}
function unitPrice(id: string, key: string) {
  const history = partOffers.value.get(id)?.get(key);
  if (history) return history;
  try {
    const price = amount(quotedPrices.get(id + ':' + key));
    if (price > 0 && price <= 1e12)
      return {
        dealer: supplierName(key),
        price,
        date: '',
        maker: '',
        number: '',
      };
  } catch {}
  return undefined;
}
const groups = computed(() => {
  const map = new Map<string, Group>();
  for (const part of props.parts) {
    const best = cheapest.value.get(part.id);
    const choice = shoppingChoices.get(part.id);
    const key =
      choice && suppliers.value.some((s) => supplierKey(s) === choice)
        ? choice
        : best
          ? supplierKey(best.dealer)
          : '';
    const offer = key ? unitPrice(part.id, key) : undefined;
    let g = map.get(key);
    if (!g) {
      g = {
        key,
        dealer: key ? supplierName(key) : '',
        items: [],
        subtotal: 0,
      };
      map.set(key, g);
    }
    const qty = Number((part.minimum - part.stock).toFixed(8));
    g.items.push({ part, qty, offer });
    if (offer) g.subtotal += Math.round(offer.price * qty);
  }
  return [...map.values()].sort((a, b) =>
    a.key && b.key ? a.dealer.localeCompare(b.dealer, 'de') : a.key ? -1 : 1,
  );
});
const total = computed(() => {
  let sum = 0;
  for (const g of groups.value) {
    if (g.key && g.items.some((x) => !x.offer)) return null;
    const fee = shipping(g);
    if (fee === null) return null;
    sum += g.subtotal + fee;
  }
  return sum;
});
</script>
<template>
  <h1>Einkaufsliste</h1>
  <p>
    Der günstigste bisherige Stückpreis ist vorausgewählt. Du kannst den
    Lieferanten je Teil ändern. Versand zählt einmal je Lieferant.
  </p>
  <div v-if="groups.some((g) => g.key)" class="hero">
    <small>{{
      groups.some((g) => !g.key)
        ? 'Bekannte Kosten inkl. Versand · weitere Preise offen'
        : 'Geschätzte Gesamtkosten inkl. Versand'
    }}</small>
    <strong>{{
      total === null ? 'Preise und Versand prüfen' : euro(total)
    }}</strong>
  </div>
  <section v-for="g in groups" :key="g.key" class="card stack shopping">
    <h2>{{ g.dealer || 'Ohne bekannten Einkaufspreis' }}</h2>
    <div class="list">
      <div class="shop-item" v-for="x in g.items" :key="x.part.id">
        <div class="row">
          <span
            ><strong>{{ title('parts', x.part) }}</strong>
            <small
              >{{ fmt(x.qty) }} {{ x.part.unit }}
              {{ x.offer ? ' × ' + euro(x.offer.price) : '' }}</small
            >
            <small v-if="x.offer?.date"
              >{{ x.offer.maker }} {{ x.offer.number }} ·
              {{ date(x.offer.date) }}</small
            ></span
          >
          <b v-if="x.offer">{{ euro(Math.round(x.qty * x.offer.price)) }}</b>
        </div>
        <label v-if="suppliers.length"
          >Lieferant
          <select
            :aria-label="'Lieferant für ' + title('parts', x.part)"
            :value="shoppingChoices.get(x.part.id) || ''"
            @change="selectSupplier(x.part.id, $event)"
          >
            <option value="">
              {{
                cheapest.has(x.part.id)
                  ? 'Automatisch · ' +
                    cheapest.get(x.part.id)?.dealer +
                    ' · ' +
                    euro(cheapest.get(x.part.id)!.price)
                  : 'Noch offen'
              }}
            </option>
            <option v-for="o in options(x.part.id)" :key="o.key" :value="o.key">
              {{ o.name }} ·
              {{ o.offer ? euro(o.offer.price) : 'Preis eingeben' }}
            </option>
          </select>
        </label>
        <label v-if="g.key && !x.offer?.date"
          >Stückpreis (€)
          <input
            inputmode="decimal"
            placeholder="Preis eingeben"
            :value="quotedPrices.get(x.part.id + ':' + g.key) || ''"
            @input="
              quotedPrices.set(
                x.part.id + ':' + g.key,
                ($event.target as HTMLInputElement).value,
              )
            "
          />
        </label>
        <small
          v-if="
            x.offer &&
            cheapest.has(x.part.id) &&
            x.offer.price > cheapest.get(x.part.id)!.price
          "
          >+ {{ euro(x.offer.price - cheapest.get(x.part.id)!.price) }} je
          Einheit gegenüber dem günstigsten Einkauf</small
        >
      </div>
    </div>
    <template v-if="g.key">
      <div class="line">
        <span>Warenwert</span
        ><b>{{
          g.items.some((x) => !x.offer) ? 'Preis offen' : euro(g.subtotal)
        }}</b>
      </div>
      <label
        >Versandkosten (€) · {{ g.dealer }}
        <input
          inputmode="decimal"
          :value="
            inputs.get(g.key) ??
            ((freightFor(g.key)?.shipping ?? 0) / 100)
              .toFixed(2)
              .replace('.', ',')
          "
          @input="inputs.set(g.key, ($event.target as HTMLInputElement).value)"
          :aria-invalid="shipping(g) === null"
      /></label>
      <small v-if="shipping(g) === null" class="negative"
        >Positiven Betrag oder 0 eingeben, z. B. 5,90.</small
      >
      <button
        :disabled="busy || shipping(g) === null || !inputs.has(g.key)"
        @click="remember(g)"
      >
        Versandkosten speichern
      </button>
      <div
        class="line"
        v-if="shipping(g) !== null && g.items.every((x) => x.offer)"
      >
        <b>Mit Versand</b
        ><strong>{{ euro(g.subtotal + (shipping(g) ?? 0)) }}</strong>
      </div>
    </template>
    <p v-else>
      Lieferant und Preise in der Bestellung prüfen. Diese Teile fehlen in der
      Gesamtsumme.
    </p>
    <button
      class="primary"
      :disabled="
        busy ||
        shipping(g) === null ||
        (!!g.key && g.items.some((x) => !x.offer)) ||
        g.items.length > 500
      "
      @click="order(g)"
    >
      Bestellung vorbereiten
    </button>
    <small v-if="g.items.length > 500"
      >Maximal 500 Positionen pro Bestellung. Bitte auf mehrere Bestellungen
      aufteilen.</small
    >
  </section>
  <p v-if="!groups.length" class="card">Alle Mindestbestände sind gedeckt.</p>
  <button @click="manual = true">Bestellung anlegen</button>
  <Editor
    v-if="draft || manual"
    kind="orders"
    :basket="draft"
    @close="
      draft = undefined;
      manual = false;
    "
  />
</template>
