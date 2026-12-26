import { Layers3, CheckCircle2, CircleX, Activity, Clock3, ListTodo } from 'lucide-vue-next'
import type { Metrics } from '../schemas/metrics'
import { duration } from '@/shared/utils/time'
export function metricCards(s?: Metrics) {
  return [
    ['Executions', s?.total, Layers3, ''],
    ['Successful', s?.successful, CheckCircle2, 'good'],
    ['Failed', s?.failed, CircleX, 'bad'],
    ['Active', s?.active, Activity, 'purple'],
    ['Avg. duration', duration(s?.average_ms ?? null), Clock3, ''],
    ['Available tasks', s?.available, ListTodo, ''],
  ] as const
}
