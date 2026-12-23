export type Account = {
  id: string
  name: string
  start: number
  startDate: string
}
export type Tx = {
  id: string
  account: string
  date: string
  payee: string
  group: string
  cat: string
  amount: number
  notes: string
  transfer?: string
}
export type Car = {
  id: string
  name: string
  km: number
  baseKm: number
  buildYear?: number
  plate?: string
  picker?: string
  archived?: boolean
  costFlags?: Record<string, boolean>
}
export type Fuel = {
  id: string
  car: string
  date: string
  km: number
  litres: number
  price: number
  full: boolean
  trip: number | null
  note: string
}
export type Service = {
  id: string
  car: string
  date: string
  km: number
  name: string
  cost: number
  kind?: string
  note: string
}
export type Part = {
  id: string
  name: string
  number: string
  category: string
  cars: string[]
  unit: string
  stock: number
  minStock: number
  oemAliases: string[]
  variants: {
    id: string
    maker?: string
    name?: string
    brand?: string
    number: string
  }[]
}
export type Order = {
  id: string
  date: string
  dealer: string
  number: string
  shipping?: number
  discount?: number
  items: {
    qty: number
    name?: string
    price: number
    car?: string
    part: string
    variant?: string
    use?: string
    description?: string
    recipient?: string
  }[]
  total: number
}
export type State = {
  demo: boolean
  financePin?: object
  accounts: Account[]
  categories: Record<string, string[]>
  tx: Tx[]
  fleet: {
    orders: unknown[]
    cars: Car[]
    parts: Part[]
    fuel: Fuel[]
    service: Service[]
    plans: {
      car: string
      name: string
      lastKm: number
      interval: number
      due: string
    }[]
    plates: { id: string; name: string }[]
    links: { tx: string; txIds?: string[] }[]
  }
}
export type Summary = {
  rows: [string, number][]
  total: number
  km: number
  value: number | null
}
export interface Workspace {
  start(password: string, mode: string, backup: string): Promise<State>
  verify(value: string, pass: boolean): Promise<void>
  touch(): void
  relock(): void
  commit(next: State): Promise<State>
  backup(): Promise<void>
  overview(id: string, year: string, mode: string): Summary | null
  orders(): Order[]
  show(tab: string, id?: string, action?: string, target?: string): void
  finish(): Promise<State>
}
export const today = () =>
  new Date(Date.now() - new Date().getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 10)
export const uid = () =>
  Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) =>
    b.toString(16).padStart(2, '0'),
  ).join('')
export const date = (s?: string) => (s ? s.split('-').reverse().join('.') : '–')
const euro = new Intl.NumberFormat('de-AT', {
  style: 'currency',
  currency: 'EUR',
})
export const money = (c: number) => euro.format(c / 100)
export const number = (n: number) =>
  n.toLocaleString('de-AT', { maximumFractionDigits: 3 })
export const sum = (rows: Tx[]) => rows.reduce((v, t) => v + t.amount, 0)
export function cents(v: string) {
  const s = v
    .trim()
    .replace(/[\s€]/g, '')
    .replace(/\.(?=\d{3}(?:\.|,|$))/g, '')
    .replace(',', '.')
  if (
    !/^[+-]?\d+(\.\d{1,2})?$/.test(s) ||
    !Number.isSafeInteger(Math.round(Number(s) * 100))
  )
    throw Error('Bitte einen Betrag wie 1.234,56 eingeben.')
  return Math.round(Number(s) * 100)
}
export const match = (query: string, ...fields: unknown[]) =>
  !query.trim() ||
  fields.join(' ').toLowerCase().includes(query.trim().toLowerCase())
export function balance(a: Account, tx: Tx[], end: string) {
  return a.startDate > end
    ? 0
    : a.start +
        sum(
          tx.filter(
            (t) => t.account === a.id && t.date >= a.startDate && t.date <= end,
          ),
        )
}
export function opening(a: Account, tx: Tx[], end: string, close: number) {
  if (!a.startDate || !end || end < a.startDate)
    throw Error('Der Stichtag darf nicht vor dem Startdatum liegen.')
  return close - balance({ ...a, start: 0 }, tx, end)
}
export const newest = <T extends { date: string }>(xs: T[]) =>
  xs.slice().sort((a, b) => b.date.localeCompare(a.date))
