import { answerPick } from './pick';
import { computed, shallowReactive, ref, watch } from 'vue';
export type Row = Record<string, any>;
export const fleet = [
  'cars',
  'plates',
  'fuel',
  'service',
  'parts',
  'orders',
  'freight',
];
export const finance = ['accounts', 'tx', 'categories', 'matches', 'rules'];
export const records = shallowReactive<Record<string, Row[]>>(
  Object.fromEntries([...fleet, ...finance].map((k) => [k, []])),
);
export const label: Record<string, string> = {
  home: 'Übersicht',
  cars: 'Fahrzeuge',
  fuel: 'Tanken',
  service: 'Wartung',
  parts: 'Ersatzteile',
  orders: 'Bestellungen',
  plates: 'Kennzeichen',
  stats: 'Kosten',
  shop: 'Einkaufsliste',
  tx: 'Buchungen',
  accounts: 'Konten',
  categories: 'Kategorien',
  transfer: 'Umbuchung',
  matches: 'Abgleich',
  settings: 'Einstellungen',
};
export const singular: Record<string, string> = {
  cars: 'Fahrzeug',
  fuel: 'Tankung',
  service: 'Arbeit',
  parts: 'Ersatzteil',
  orders: 'Bestellung',
  plates: 'Kennzeichen',
  tx: 'Buchung',
  accounts: 'Konto',
  categories: 'Kategorie',
  transfer: 'Umbuchung',
};
export const today = () =>
  new Date(Date.now() - new Date().getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 10);
export const date = (v: string) => (v ? v.split('-').reverse().join('.') : '–');
export const fmt = (n: number) =>
  n.toLocaleString('de-AT', { maximumFractionDigits: 3 });
export const euro = (n: number) =>
  (n / 100).toLocaleString('de-AT', { style: 'currency', currency: 'EUR' });
export const amount = (x: any) => {
  const s = String(x ?? 0)
    .trim()
    .replace(/[\s€]/g, '')
    .replace(/\.(?=\d{3}(?:\.|,|$))/g, '')
    .replace(',', '.');
  if (!/^[+-]?\d+(\.\d{1,2})?$/.test(s))
    throw Error('Betrag prüfen, z. B. 1.234,56.');
  return Math.round(Number(s) * 100);
};
export const title = (k: string, x?: Row) =>
  !x
    ? 'Nicht zugeordnet'
    : k === 'parts'
      ? [x.oem || variantText(x) || 'Ohne OEM', x.name].join(' · ')
      : k === 'categories'
        ? [x.parent, x.name].filter(Boolean).join(' / ')
        : x.name || label[k];
export const find = (k: string, id: string) =>
  records[k]?.find((x) => x.id === id);
export const name = (k: string, id: string) => title(k, find(k, id));
export const sum = (xs: Row[], value: (x: Row) => number) =>
  xs.reduce((a, x) => a + value(x), 0);
export const cost = (x: Row) =>
  x.litres
    ? Math.round(x.litres * x.rate * 100)
    : sum(x.items || [], (i) => Math.round(i.price * i.qty)) +
      (x.cost || 0) +
      (x.shipping || 0) -
      (x.discount || 0);
export const net = (a: Row, day: string) =>
  sum(
    records.tx.filter(
      (t) => t.account === a.id && t.date >= a.start && t.date <= day,
    ),
    (t) => t.amount,
  );
export const paired = (t: Row) => t.bankId?.startsWith('pair:');
export const km = (c: Row) =>
  [...records.service, ...records.fuel].reduce(
    (n, t) => (t.car === c.id ? Math.max(n, t.km) : n),
    c.km,
  );
export const cleanSupplier = (s: string) => s.trim().replace(/\s+/g, ' ');
export const supplierKey = (s: string) =>
  cleanSupplier(s).toLowerCase().replace(/ß/g, 'ss');
export const suppliers = computed(() => {
  const map = new Map<string, string>();
  for (const o of records.orders) {
    const key = supplierKey(o.name);
    if (key && !map.has(key)) map.set(key, cleanSupplier(o.name));
  }
  return [...map.values()].sort((a, b) => a.localeCompare(b, 'de'));
});
export function supplierName(s: string) {
  return (
    suppliers.value.find((x) => supplierKey(x) === supplierKey(s)) ||
    cleanSupplier(s)
  );
}
export type Offer = {
  dealer: string;
  price: number;
  date: string;
  maker: string;
  number: string;
};
export const partOffers = computed(() => {
  const offers = new Map<string, Map<string, Offer>>();
  for (const o of records.orders) {
    for (const x of o.items) {
      if (!x.part || x.price <= 0) continue;
      const bySupplier = offers.get(x.part) ?? new Map<string, Offer>();
      offers.set(x.part, bySupplier);
      const key = supplierKey(o.name);
      const old = bySupplier.get(key);
      if (
        !old ||
        x.price < old.price ||
        (x.price === old.price &&
          (o.date > old.date || (o.date === old.date && o.name < old.dealer)))
      ) {
        bySupplier.set(key, {
          dealer: o.name,
          date: o.date,
          price: x.price,
          maker: x.maker,
          number: x.number,
        });
      }
    }
  }
  return offers;
});
export const cheapest = computed(() => {
  const best = new Map<string, Offer>();
  for (const [id, bySupplier] of partOffers.value) {
    const sorted = [...bySupplier.values()].sort(
      (a, b) =>
        a.price - b.price ||
        b.date.localeCompare(a.date) ||
        a.dealer.localeCompare(b.dealer, 'de'),
    );
    best.set(id, sorted[0]);
  }
  return best;
});
export const shoppingChoices = shallowReactive(new Map<string, string>());
export const quotedPrices = shallowReactive(new Map<string, string>());
watch(
  () => records.parts,
  (parts) => {
    const pending = new Set(
      parts.filter((p) => p.stock < p.minimum).map((p) => p.id),
    );
    for (const id of shoppingChoices.keys())
      if (!pending.has(id)) shoppingChoices.delete(id);
    for (const key of quotedPrices.keys())
      if (!pending.has(key.split(':')[0])) quotedPrices.delete(key);
  },
);
export function recommendation(id: string) {
  const a = cheapest.value.get(id);
  return a
    ? 'Günstigster Einkauf: ' +
        a.dealer +
        ' · ' +
        euro(a.price) +
        ' am ' +
        date(a.date) +
        ((find('parts', id)?.alternatives?.length || 0) > 1 &&
        (a.maker || a.number)
          ? ' · ' + [a.maker, a.number].filter(Boolean).join(' ')
          : '')
    : 'Kein Einkaufspreis bekannt';
}
export function freightFor(name: string) {
  return records.freight.find((x) => supplierKey(x.name) === supplierKey(name));
}
export type Basket = {
  dealer: string;
  shipping: number;
  items: { part: string; qty: number; offer?: Offer }[];
};
export const lines = (part: string) =>
  records.orders
    .flatMap((o) =>
      o.items
        .filter((i: Row) => i.part === part)
        .map((i: Row) => ({
          ...i,
          date: o.date,
          dealer: o.name,
          orderId: o.id,
          invoice: o.invoice,
        })),
    )
    .sort((a, b) => b.date.localeCompare(a.date));
export const selected = ref('');
export const car = () => find('cars', selected.value);
export const section = ref('home'),
  unlocked = ref(false),
  logged = ref(false),
  message = ref(''),
  error = ref(''),
  busy = ref(false);
let toastTimer: ReturnType<typeof setTimeout>;
watch(message, (v) => {
  clearTimeout(toastTimer);
  if (v) toastTimer = setTimeout(() => (message.value = ''), 2400);
});
let token = '',
  epoch = 0;
export function clear(all = false) {
  epoch++;
  answerPick(null);
  unlocked.value = false;
  for (const k of all ? [...fleet, ...finance] : finance) records[k] = [];
  if (all) {
    shoppingChoices.clear();
    quotedPrices.clear();
    token = '';
    logged.value = false;
    selected.value = '';
  }
  section.value = 'home';
  message.value = '';
  error.value = '';
}
export async function call(path: string, body: Row = {}) {
  const generation = epoch;
  const r = await fetch('api/' + path, {
    method: 'POST',
    headers: {
      Authorization: 'Bearer ' + token,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(body),
    cache: 'no-store',
  });
  if (generation !== epoch) throw Error('Ansicht geschlossen.');
  if (path === 'template' && r.ok) return r.blob();
  const data = await r.json();
  if (generation !== epoch) throw Error('Ansicht geschlossen.');
  if (!r.ok) {
    if (r.status === 401) clear(true);
    throw Error(data.error || 'Eingabe prüfen.');
  }
  if (data.token) token = data.token;
  return data;
}
export async function load(kinds: string[]) {
  const d = await call('list', { kinds });
  Object.assign(records, d);
  if ((selected.value || kinds.includes('cars')) && !car())
    selected.value = records.cars[0]?.id || '';
}
export async function run(fn: () => Promise<void>) {
  if (busy.value) return;
  busy.value = true;
  message.value = error.value = '';
  try {
    await fn();
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    busy.value = false;
  }
}
async function refreshParts(previous?: Row, current?: Row) {
  const ids = [
    ...new Set<string>(
      [...(previous?.items || []), ...(current?.items || [])]
        .map((x) => x.part)
        .filter(Boolean),
    ),
  ];
  if (!ids.length) return;
  const updates: Row[] = await call('parts', { ids });
  const byId = new Map(updates.map((x) => [x.id, x]));
  records.parts = records.parts.map((p) => byId.get(p.id) || p);
}
export async function save(kind: string, value: Row) {
  if (kind === 'transfer') {
    const pair = await call('transfer', { value });
    records.tx = [...pair, ...records.tx];
  } else {
    const saved = await call('save', { kind, value });
    const list = records[kind];
    records[kind] = value.id
      ? list.map((x) => (x.id === saved.id ? saved : x))
      : [saved, ...list];
    if (kind === 'tx' && paired(saved)) await load(['tx']);
    if (kind === 'cars') selected.value = saved.id;
    if (['service', 'orders'].includes(kind))
      await refreshParts(
        list.find((x) => x.id === value.id),
        saved,
      );
  }
  message.value = 'Gespeichert';
}
export async function remove(kind: string, x: Row) {
  if (
    !confirm(
      paired(x)
        ? 'Beide Seiten der Umbuchung löschen?'
        : 'Eintrag wirklich löschen?',
    )
  )
    return;
  await call('delete', { kind, value: { id: x.id, rev: x.rev } });
  records[kind] = records[kind].filter(
    (t) => t.id !== x.id && (!paired(x) || x.bankId !== 'pair:' + t.id),
  );
  if (['service', 'orders'].includes(kind)) await refreshParts(x);
  if (selected.value && !car()) selected.value = records.cars[0]?.id || '';
  message.value = 'Gelöscht';
}
export function download(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob),
    a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}
export const fileData = (file: File) =>
  new Promise<string>((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).split(',')[1]);
    reader.onerror = () => reject(Error('Lesefehler'));
    reader.readAsDataURL(file);
  });

export function variantText(p: Row) {
  return [
    p.variants,
    ...(p.alternatives || []).map((a: Row) =>
      [a.maker, a.number].join(' ').trim(),
    ),
  ]
    .filter(Boolean)
    .join(' / ');
}

export const catKey = (s: string) =>
  s.trim().replace(/\s+/g, ' ').toLowerCase();
export const activeCategories = computed(() =>
  records.categories
    .filter((c) => c.approved && c.parent?.trim() && c.name?.trim())
    .sort(
      (a, b) =>
        a.parent.localeCompare(b.parent, 'de') ||
        a.name.localeCompare(b.name, 'de'),
    ),
);
export const byCategory = computed(
  () => new Map(activeCategories.value.map((c) => [c.id, c])),
);
// Locked categories are refused for new bookings but still count in reports.
export const completeCategories = computed(
  () =>
    new Map(
      records.categories
        .filter((c) => c.parent?.trim() && c.name?.trim())
        .map((c) => [c.id, c]),
    ),
);

/** "HOFER DANKT → Haushalt / Lebensmittel (4)" for a confirmation. */
export const learnedText = (items: Row[]) =>
  items
    .slice(0, 8)
    .map((x) => '• ' + x.name + ' → ' + x.category + ' (' + fmt(x.count) + ')')
    .join('\n') + (items.length > 8 ? '\n… weitere ' + (items.length - 8) : '');
/** Why bookings stay open, as counted by assign_open() on the server. */
export const openReasons = (open: Record<string, number>) =>
  (
    [
      ['few', 'weniger als drei gleiche Zuordnungen'],
      ['mixed', 'bisher unterschiedlich zugeordnet'],
      ['excluded', 'Amazon, PayPal oder zu allgemeiner Text'],
      ['category', 'Kategorie gesperrt oder Sparen'],
      ['file', 'Kategorie aus der Datei ist unbekannt'],
    ] as const
  )
    .filter(([k]) => open[k])
    .map(([k, text]) => ' ' + open[k] + '× ' + text + '.')
    .join('');
/** Same rule as check_transfer() on the server. */
export function transferPartners(id: string) {
  const list = records.accounts;
  const saving = (a: Row) =>
    /sparkonto/i.test(a.name) || list.some((x) => x.savings === a.id);
  const allows = (s: Row, other: Row) => {
    if (!saving(s)) return true;
    const owners = list.filter((a) => a.savings === s.id);
    return owners.length
      ? owners.includes(other)
      : list.filter(saving).length === 1 && !other.savings;
  };
  const own = list.find((a) => a.id === id);
  return own
    ? list.filter((a) => a !== own && allows(own, a) && allows(a, own))
    : [];
}
/** Bookings on the other account that fit in amount and date. */
export const counterEntries = (t: Row, account: string) =>
  records.tx
    .filter(
      (x) =>
        x.account === account &&
        x.amount === -t.amount &&
        !paired(x) &&
        Math.abs(Date.parse(x.date) - Date.parse(t.date)) <= 7 * 86400000,
    )
    .sort(
      (a, b) =>
        Math.abs(Date.parse(a.date) - Date.parse(t.date)) -
        Math.abs(Date.parse(b.date) - Date.parse(t.date)),
    );

/** The category named by the imported file, once it exists. */
export const namedCategory = (t: Row) =>
  t.importMain && t.importSub
    ? activeCategories.value.find(
        (c) =>
          catKey(c.parent) === catKey(t.importMain) &&
          catKey(c.name) === catKey(t.importSub),
      )?.id
    : undefined;

/** Amazon order numbers help to look up what was bought. */
export const orderNumber = (t: Row) =>
  /\b[0-9D]\d{2}-\d{7}-\d{7}\b/.exec(t.name + ' ' + t.note)?.[0] || '';

/** Services due within 2,000 km or 30 days. A newer entry replaces the old one. */
export function dueServices(car: string, at: number) {
  const latest = new Map<string, Row>();
  for (const s of records.service)
    if (s.car === car) {
      const key = catKey(s.name),
        old = latest.get(key);
      if (!old || s.date > old.date) latest.set(key, s);
    }
  const soon = new Date(Date.now() + 30 * 86400000).toISOString().slice(0, 10);
  return [...latest.values()].flatMap((s) => {
    const parts = [];
    let overdue = false;
    if (s.nextKm && s.nextKm - at < 2000) {
      const rest = s.nextKm - at;
      overdue = rest <= 0;
      parts.push(
        rest > 0
          ? 'noch ' + fmt(rest) + ' km'
          : rest
            ? fmt(-rest) + ' km überzogen'
            : 'jetzt fällig',
      );
    }
    if (s.next && s.next <= soon) {
      overdue ||= s.next <= today();
      parts.push('Termin ' + date(s.next));
    }
    return parts.length
      ? [{ id: s.id, text: s.name + ' · ' + parts.join(' · '), overdue }]
      : [];
  });
}

/** Distance covered by each refuelling, preferably from the odometer. */
export function distance(car: string, year = '') {
  const all = records.fuel
    .filter((t) => t.car === car)
    .sort((a, b) => a.km - b.km);
  let total = 0,
    last = 0;
  for (const t of all) {
    const driven = last && t.km ? t.km - last : t.trip || 0;
    if (t.km) last = t.km;
    if (!year || t.date.startsWith(year)) total += driven;
  }
  return total;
}

/** A stored order in one line, to compare it with a new one. */
export const lookAlike = (o: Row) =>
  [o.name, o.number, date(o.date), euro(o.amount), o.parts]
    .filter(Boolean)
    .join(' · ');
