import type { Entry } from '../schemas/event'
export const formatOutput = (entries: readonly Entry[]) =>
  entries
    .map((e) =>
      [
        e.timestamp,
        /failed|blocked|timed_out/.test(e.type) ? 'ERROR' : 'INFO',
        e.type,
        e.payload.message,
      ].join('  '),
    )
    .join('\n')
