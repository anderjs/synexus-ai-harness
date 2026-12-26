import type { Repository } from '@/shared/schemas/system'
import type { Execution } from '@/modules/executions/schemas/executions'
import { active } from '@/modules/executions/utils/active'
export function blockedReason(
  target: Repository | undefined,
  eligible: string | undefined,
  runs: Execution[] | undefined,
  status: string | undefined,
) {
  if (!target || eligible === undefined || !runs)
    return 'Waiting for repository, settings and execution state.'
  if (target.error) return target.error
  if (runs.some(active)) return 'Wait for active executions to finish.'
  if (target.changes.length) return 'Local modifications detected. Implementation is blocked.'
  if (status?.toLowerCase() !== eligible.toLowerCase()) return 'Task is not eligible.'
  return ''
}
