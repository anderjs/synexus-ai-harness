import type { Execution } from '../schemas/executions'
export const active = (item: Execution) => !item.finished_at && item.status !== 'INTERRUPTED'
