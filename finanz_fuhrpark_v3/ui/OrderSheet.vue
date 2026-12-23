<script setup lang="ts">
import { type Order, type State, money, date, number } from './domain'
const props = defineProps<{ order: Order; data: State }>()
defineEmits<{ close: []; edit: [] }>()
const part = (id: string) => props.data.fleet.parts.find((p) => p.id === id)
const car = (id?: string) =>
  props.data.fleet.cars.find((c) => c.id === id)?.name
</script>
<template>
  <div class="overlay">
    <div class="sheet">
      <div class="line">
        <h2>{{ order.dealer }}</h2>
        <button @click="$emit('close')">Schließen</button>
      </div>
      <small
        >{{ order.number }} · {{ date(order.date) }} ·
        {{ order.items.length }} Positionen</small
      >
      <div class="line">
        <b>{{ money(order.total) }}</b
        ><button @click="$emit('edit')">Bestellung bearbeiten</button>
      </div>
      <div class="line" v-for="line in order.items">
        <span
          ><b>{{
            line.description || part(line.part)?.name || line.name || 'Position'
          }}</b>
          <small
            >{{ part(line.part)?.number }}
            {{
              part(line.part)?.variants?.find((v) => v.id === line.variant)
                ?.maker
            }}</small
          >
          <small
            >{{
              car(line.car) ||
              line.recipient ||
              (line.use === 'foreign' ? 'Fremdbestellung' : 'Ohne Fahrzeug')
            }}
            · {{ number(line.qty) }} × {{ money(line.price) }}</small
          ></span
        >
        <b>{{ money(Math.round(line.qty * line.price)) }}</b>
      </div>
      <small
        >Versand {{ money(order.shipping || 0) }} · Rabatt
        {{ money(order.discount || 0) }}</small
      >
    </div>
  </div>
</template>
