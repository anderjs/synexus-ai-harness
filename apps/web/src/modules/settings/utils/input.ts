export function input(e: Event) {
  return e.target instanceof HTMLInputElement ? e.target.value : ''
}
