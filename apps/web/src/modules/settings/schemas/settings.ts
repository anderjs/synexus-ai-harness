import { efforts } from '../constants/effort'
import { z } from 'zod'
export const settingsSchema = z.object({
  model: z.string().nullable(),
  reasoning_effort: z.enum(efforts).nullable(),
  timeout_seconds: z.number().positive(),
  max_parallel_readers: z.number().min(1).max(3),
  workspace_id: z.string().nullable(),
  list_ids: z.array(z.string()),
  eligible_status: z.string(),
  update_status: z.boolean(),
  publish_report: z.boolean(),
})
export type Settings = z.infer<typeof settingsSchema>
