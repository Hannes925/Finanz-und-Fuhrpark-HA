import { onScopeDispose } from 'vue';
const handlers: Array<() => boolean> = [];
export function onBack(fn: () => boolean) {
  handlers.push(fn);
  onScopeDispose(() => handlers.splice(handlers.indexOf(fn), 1));
}
export function localBack() {
  return [...handlers].reverse().some((fn) => fn());
}
