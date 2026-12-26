import { z } from 'zod'
export const taskSchema = z.object({
  id: z.string(),
  title: z.string(),
  description: z.string(),
  status: z.string(),
  priority: z.string().nullish(),
  list_name: z.string().nullish(),
  updated: z.string().nullish(),
})
export type Task = z.infer<typeof taskSchema>
export const previewSchema = z.object({ eligible: z.boolean(), blocked_by_dirty_tree: z.boolean() })
