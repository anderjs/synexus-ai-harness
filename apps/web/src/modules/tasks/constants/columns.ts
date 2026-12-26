import { createColumnHelper } from '@tanstack/vue-table'
import { date } from '@/shared/utils/time'
import type { Task } from '../schemas/tasks'
const col = createColumnHelper<Task>()
export const columns = [
  col.accessor('title', { header: 'Task', enableHiding: false }),
  col.accessor('status', { header: 'Status' }),
  col.accessor('priority', { header: 'Priority' }),
  col.accessor('list_name', { header: 'List' }),
  col.accessor('updated', { header: 'Updated', cell: (ctx) => date(ctx.getValue() ?? '') }),
  col.display({ id: 'actions', header: 'Actions', enableHiding: false }),
]
