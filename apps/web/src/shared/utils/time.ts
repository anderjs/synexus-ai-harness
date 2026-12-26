export const duration = (ms: number | null) =>
  ms === null ? '—' : ms < 1000 ? ms + ' ms' : (ms / 1000).toFixed(1) + ' s'
export const date = (value: string) =>
  new Date(/^\d+$/.test(value) ? Number(value) : value).toLocaleString('en', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
