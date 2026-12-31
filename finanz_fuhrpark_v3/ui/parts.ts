import { computed, ref } from 'vue';
import { records, variantText, type Row } from './model';

export const filters: Record<string, string> = {
  oil: 'Ölfilter',
  air: 'Luftfilter',
  cabin: 'Innenraumfilter',
  fuel: 'Kraftstofffilter',
};
export const serviceKinds: Record<string, string> = {
  ...filters,
  engineOil: 'Motoröl',
  drain: 'Ölablassschraube',
  plugs: 'Zünd- und Glühkerzen',
  wipers: 'Scheibenwischer',
  brakeFluid: 'Bremsflüssigkeit',
  coolant: 'Kühlmittel',
  other: 'Sonstiges Serviceteil',
};
/** Things around a service part, such as the housing of an oil filter. */
const AROUND =
  /gehäuse|deckel|kasten|halter|schlüssel|sensor|leitung|schlauch|kühler|behälter|stecker|wischermotor|wischerarm|gestänge|relais|^dicht/;
const NAMES: [string, RegExp][] = [
  ['drain', /öl-?abla(ss|ß)/],
  ['cabin', /(innenraum|pollen|kabinen).*filter|filter.*innenraum/],
  ['oil', /ölfilter|filter,? öl|filterpatrone/],
  ['fuel', /(kraftstoff|diesel|benzin)-?filter|filter,? kraftstoff/],
  ['air', /luft-?filter|filter,? luft/],
  ['engineOil', /motor(en)?-?öl|(^|\s)\d{1,2}w-?\d{2}(?!\d)/],
  ['plugs', /(zünd|glüh)kerze/],
  ['wipers', /wischer|wischblatt/],
  ['brakeFluid', /bremsflüssigkeit/],
  ['coolant', /^(kühlmittel|kühlflüssigkeit|frostschutz)(?![\p{L}-])/u],
];
export function guessKind(name: string) {
  const s = name.toLowerCase();
  // A drain plug is often sold as "Dichtring, Ölablassschraube".
  if (NAMES[0][1].test(s)) return 'drain';
  if (AROUND.test(s) || /getriebe|hydraulik/.test(s)) return '';
  return NAMES.find(([, re]) => re.test(s))?.[0] || '';
}
/** Chosen in the part, otherwise told by its name. Empty: no service part. */
export const serviceKind = (p: Row) =>
  p.service === 'none' ? '' : p.service || guessKind(p.name);
/** All, or only one kind. */
export const isKind = (p: Row, kind: string) =>
  !kind ||
  (['set', 'screw'].includes(kind) && !!p.contents.length) ||
  (kind === 'all' ? !!serviceKind(p) : serviceKind(p) === kind);

/** "CUK 26 010", "cuk26010" and "CUK-26010" are one number. */
export const plain = (s: string) =>
  (s || '').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '');
type Pair = { maker: string; number: string };
/** Makers and numbers of a part, including those only named in an order. */
const sources = computed(() => {
  const map = new Map<string, Pair[]>();
  for (const p of records.parts)
    map.set(p.id, [
      ...(p.alternatives || []),
      ...(p.variants ? [{ maker: '', number: p.variants }] : []),
    ]);
  for (const o of records.orders)
    for (const x of o.items)
      if (x.part && (x.maker || x.number)) map.get(x.part)?.push(x);
  return map;
});
export const partMakers = computed(() => {
  const names = new Map<string, string>();
  for (const pairs of sources.value.values())
    for (const { maker } of pairs)
      if (maker.trim() && !names.has(plain(maker)))
        names.set(plain(maker), maker.trim());
  return [...names.values()].sort((a, b) => a.localeCompare(b, 'de'));
});
/** Maker and number have to belong together. */
export function hasSource(p: Row, maker: string, number: string) {
  const m = plain(maker),
    n = plain(number);
  if (!m && !n) return true;
  const pairs = sources.value.get(p.id) || [];
  return (
    pairs.some(
      (x) => plain(x.maker).includes(m) && plain(x.number).includes(n),
    ) ||
    (!!n &&
      [p.oem, p.aliases].some((x) => plain(x).includes(n)) &&
      pairs.some((x) => plain(x.maker).includes(m)))
  );
}
/** Does a screw fit all words, whatever way its size is written? */
function isScrew(x: Row, query: string) {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  // "M12 x 1,5" belongs together, and so does a number with spaces.
  const whole = plain(query);
  const text = [x.name, x.size, x.oem].join(' ').toLowerCase();
  const bare = [x.name, x.size, x.oem].map(plain);
  return (
    words.every(
      (w) =>
        text.includes(w) ||
        (plain(w).length > 1 && bare.some((b) => b.includes(plain(w)))),
    ) ||
    (whole.length > 2 && bare.some((b) => b.includes(whole)))
  );
}
export const setTitle = (p: Row) =>
  choices(p)
    .map((a) => [a.maker, a.number].filter(Boolean).join(' '))
    .join(' / ') ||
  p.oem ||
  p.name;
export type Screw = {
  key: string;
  title: string;
  oem: string;
  sets: { part: Row; qty: number }[];
};
/** One entry may carry two OEM numbers, separated by a slash. */
const oems = (x: Row): string[] =>
  x.oem.split(/\s*[/\n]\s*/).filter((n: string) => plain(n));
export const screwKeys = (x: Row) =>
  oems(x).length ? oems(x).map(plain) : [plain(x.name + x.size)];
/** Each screw once, with all sets that contain it. */
export function screwsIn(sets: Row[], query: string, number: string): Screw[] {
  const found = new Map<string, Screw>();
  for (const part of sets)
    for (const x of part.contents) {
      if (!isScrew(x, query)) continue;
      const names = oems(x);
      const keys = screwKeys(x);
      const asked = plain(query);
      const exact = asked && keys.some((key) => key.includes(asked));
      keys.forEach((key, i) => {
        if (exact && !key.includes(asked)) return;
        if (number && !(names.length && key.includes(plain(number)))) return;
        const screw = found.get(key) || {
          key,
          title: [x.name, x.size].filter(Boolean).join(' '),
          oem: names[i] || '',
          sets: [],
        };
        found.set(key, screw);
        const same = screw.sets.find((s) => s.part === part);
        if (same) same.qty += x.qty;
        else screw.sets.push({ part, qty: x.qty });
      });
    }
  const collator = new Intl.Collator('de', { numeric: true });
  const size = (s: Screw) => /\bM\d.*$/i.exec(s.title)?.[0] || 'Z';
  return [...found.values()].sort(
    (a, b) =>
      collator.compare(size(a), size(b)) || collator.compare(a.title, b.title),
  );
}
/** Every word has to occur, numbers in any spelling. */
export function partMatches(p: Row, query: string) {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  if (!words.length) return true;
  const pairs = sources.value.get(p.id) || [];
  const text = [
    p.name,
    p.oem,
    p.aliases,
    p.info,
    serviceKinds[serviceKind(p)] || '',
    variantText(p),
    ...(p.alternatives || []).map((a: Row) => a.note || ''),
    ...pairs.map((x) => x.maker + ' ' + x.number),
  ]
    .join(' ')
    .toLowerCase();
  if (words.every((w) => text.includes(w))) return true;
  const whole = plain(query);
  return (
    whole.length > 2 &&
    [
      p.oem,
      p.aliases,
      ...pairs.flatMap((x) => [x.number, x.maker + x.number]),
    ].some((x) => plain(x).includes(whole))
  );
}
export const choices = (p?: Row): Row[] =>
  (p?.alternatives || []).filter((a: Row) => a.maker || a.number);
export const choiceText = (a: Row) =>
  [a.maker, a.number].filter(Boolean).join(' ') +
  (a.note ? ' (' + a.note + ')' : '');

/** Makers and remarks, unless the title of the part says it all. */
export const choicesLine = (p: Row) =>
  p.oem || choices(p).some((a) => a.note)
    ? choices(p).map(choiceText).join(' oder ')
    : '';

/** Set before opening the parts list, taken over there once. */
export const partsPreset = ref<{ kind: string; car: boolean }>();

export type Installed = {
  kind: string;
  title: string;
  text: string;
  date: string;
  km: number;
  source: 'service' | 'order' | 'fits' | '';
};
/** Which filter is in the car: from its latest service, else from an old order. */
export function installedFilters(car: string): Installed[] {
  const byId = new Map(records.parts.map((p) => [p.id, p]));
  const found = new Map<string, Installed>();
  const add = (
    source: 'service' | 'order',
    r: Row,
    x: Row,
    p: Row,
    kind: string,
  ) => {
    const old = found.get(kind);
    if (
      old &&
      (old.date > r.date || (old.date === r.date && old.source === 'service'))
    )
      return;
    const all = choices(p);
    const own = all.find(
      (a) =>
        plain(a.maker) === plain(x.maker) &&
        plain(a.number) === plain(x.number),
    );
    found.set(kind, {
      kind,
      source,
      date: r.date,
      km: r.km || 0,
      title:
        x.maker || x.number
          ? choiceText({ ...x, note: own?.note })
          : all.map(choiceText).join(' oder ') || p.variants || p.oem || p.name,
      text: p.name,
    });
  };
  for (const s of records.service)
    if (s.car === car)
      for (const x of s.items) {
        const p = byId.get(x.part);
        const kind = p && serviceKind(p);
        if (p && kind && filters[kind]) add('service', s, x, p, kind);
      }
  for (const o of records.orders)
    if (o.used)
      for (const x of o.items) {
        const p = byId.get(x.part);
        const kind = p && serviceKind(p);
        if (
          p &&
          kind &&
          filters[kind] &&
          (x.car ? x.car === car : p.cars.includes(car))
        )
          add('order', o, x, p, kind);
      }
  return Object.keys(filters).map((kind) => {
    const hit = found.get(kind);
    if (hit) return hit;
    const fits = records.parts.filter(
      (p) => p.cars.includes(car) && serviceKind(p) === kind,
    );
    return {
      kind,
      date: '',
      km: 0,
      source: fits.length ? 'fits' : '',
      title: fits
        .map(
          (p) =>
            choices(p).map(choiceText).join(' oder ') ||
            p.variants ||
            p.oem ||
            p.name,
        )
        .join(' oder '),
      text: fits.map((p) => p.name).join(', '),
    };
  });
}
