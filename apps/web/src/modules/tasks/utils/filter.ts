import type { Task } from '../schemas/tasks'
export const matchesTask = (t: Task, priority: string, search: string) =>
  (!priority || priority === t.priority) &&
  (t.title + ' ' + t.id).toLowerCase().includes(search.toLowerCase())
