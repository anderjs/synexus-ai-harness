import { query } from '@/shared/query'
import { taskSchema } from '@/modules/tasks/schemas/tasks'
export const tasks = (status = '') =>
  query('tasks' + (status ? '?status=' + encodeURIComponent(status) : ''), taskSchema.array())
export const detail = (id: string) => query('tasks/' + encodeURIComponent(id), taskSchema)
