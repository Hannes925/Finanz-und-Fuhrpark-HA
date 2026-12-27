import {
  records,
  call,
  load,
  name,
  date,
  cost,
  paired,
  type Row,
} from './model';
import { grouped, pick } from './pick';

const DAY = 86400000;

/** Payments with the fuel, orders and service entries that fit them. */
export function findMatches(days: number) {
  const linked = new Map(records.matches.map((m) => [m.tx, m]));
  const used = new Set(records.matches.map((m) => m.target));
  const byAmount = new Map<number, Row[]>();
  for (const kind of ['fuel', 'orders', 'service'])
    for (const x of records[kind]) {
      if (used.has(x.id)) continue;
      // Litres are rounded on the receipt, so fuel may be off by one cent.
      for (const off of kind === 'fuel' ? [-1, 0, 1] : [0]) {
        const value = cost(x) + off;
        if (!byAmount.has(value)) byAmount.set(value, []);
        byAmount.get(value)!.push({ id: x.id, date: x.date, kind });
      }
    }
  const counts = new Map<string, number>();
  return records.tx
    .filter((t) => t.amount < 0 && !paired(t))
    .map((t) => {
      const m = linked.get(t.id);
      const matches = m
        ? []
        : (byAmount.get(-t.amount) || []).filter(
            (y) =>
              Math.abs(Date.parse(y.date) - Date.parse(t.date)) <= days * DAY,
          );
      for (const x of matches) counts.set(x.id, (counts.get(x.id) || 0) + 1);
      return { t, m, matches };
    })
    .map((x) => ({
      ...x,
      // Unique in both directions only.
      candidate:
        x.matches.length === 1 && counts.get(x.matches[0].id) === 1
          ? x.matches[0]
          : null,
    }));
}

/** Lets the user tick insurance payments and matching entries, then links them. */
export async function offerLinks(
  found: ReturnType<typeof findMatches>,
  insured: Row[],
) {
  const tx = new Map(records.tx.map((t) => [t.id, t]));
  const row = (id: string, off: boolean, extra = '') => {
    const { date, name, amount, note } = tx.get(id)!;
    return { id, date, name, amount, off, note: extra || note };
  };
  const kinds: Row = {
    fuel: 'Tankung',
    orders: 'Bestellung',
    service: 'Wartung',
  };
  const chosen = await pick({
    title: 'Mit dem Fuhrpark verbinden',
    action: 'verbinden',
    groups: [
      ...grouped(
        insured,
        (x) => 'Versicherung → ' + x.plate,
        (x) => row(x.id, x.off),
      ),
      ...grouped(
        found,
        ({ candidate: c }) => {
          const target = entry(c!);
          return (
            kinds[c!.kind] +
            (target.car ? ' → ' + name('cars', target.car) : '')
          );
        },
        ({ t, candidate: c }) =>
          row(
            t.id,
            t.released,
            [entry(c!).name, kinds[c!.kind], 'vom', date(c!.date)]
              .filter(Boolean)
              .join(' '),
          ),
      ),
    ],
  });
  if (!chosen) return null;
  const pairs = found.filter((x) => chosen.has(x.t.id));
  if (insured.length)
    await call('insurance', {
      only: insured.filter((x) => chosen.has(x.id)).map((x) => x.id),
    });
  await call('match', {
    pairs: pairs.map((x) => ({ tx: x.t.id, target: x.candidate!.id })),
    release: found
      .filter((x) => !chosen.has(x.t.id) && !x.t.released)
      .map((x) => x.t.id),
  });
  await load(['matches', 'tx']);
  return chosen.size;
}
const entry = (c: Row) => records[c.kind].find((x) => x.id === c.id)!;
