import { z } from 'zod'
export const executionSchema = z.object({
  execution_id: z.string(),
  task_title: z.string(),
  task_id: z.string(),
  status: z.string(),
  execution_mode: z.string(),
  duration_ms: z.number().nullable(),
  started_at: z.string(),
  finished_at: z.string().nullable(),
  agent_provider: z.string(),
  model: z.string().nullable(),
  branch: z.string(),
  repository_path: z.string(),
  error_message: z.string().nullable(),
  exit_code: z.number().nullable(),
  result_summary: z.object({ summary: z.string().optional(), validation: z.string().optional() }),
})
export type Execution = z.infer<typeof executionSchema>
export const startedSchema = z.object({ execution_id: z.string() })
