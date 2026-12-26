import type { Execution } from '../schemas/executions'
import { duration } from '@/shared/utils/time'
export const describe = (id: string, row?: Execution) =>
  row
    ? {
        ID: id,
        Task: row.task_id,
        Provider: row.agent_provider,
        Model: row.model,
        Repository: row.repository_path,
        Branch: row.branch,
        Started: row.started_at,
        Finished: row.finished_at,
        Duration: duration(row.duration_ms),
        Status: row.status,
      }
    : {}
export function changeKind(status: string) {
  if (status.includes('D')) return 'Deleted'
  if (status === '??' || status.includes('A')) return 'Added'
  return 'Modified'
}
