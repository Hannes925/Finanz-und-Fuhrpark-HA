import { shallowRef } from 'vue';

export type PickRow = {
  id: string;
  date?: string;
  name: string;
  amount?: number;
  note?: string;
  /** Show the whole note, not just two lines. */
  long?: boolean;
  /** Unticked at first, because it was unticked last time. */
  off?: boolean;
};
export type PickGroup = { title: string; rows: PickRow[] };
type Question = {
  title: string;
  /** Verb on the button, as in "3 zuordnen". */
  action: string;
  hint?: string;
  groups: PickGroup[];
};

export const question = shallowRef<
  (Question & { answer: (ids: Set<string> | null) => void }) | null
>(null);

/** Shows a list with ticks. Resolves to the ticked ids, or null on cancel. */
export const pick = (q: Question) =>
  new Promise<Set<string> | null>((answer) => {
    question.value = { ...q, answer };
  });

export function answerPick(ids: Set<string> | null) {
  const open = question.value;
  question.value = null;
  open?.answer(ids);
}

/** One group per title, in order of appearance. */
export function grouped<T>(
  items: T[],
  title: (x: T) => string,
  row: (x: T) => PickRow,
) {
  const groups = new Map<string, PickRow[]>();
  for (const x of items) {
    const key = title(x);
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key)!.push(row(x));
  }
  return [...groups].map(([title, rows]) => ({ title, rows }));
}
