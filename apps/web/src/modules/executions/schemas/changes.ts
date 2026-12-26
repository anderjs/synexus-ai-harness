import { z } from 'zod'
export const changesSchema = z.object({
  observed: z.string().array(),
  existing: z.string().array(),
  diff_stats: z.record(z.string(), z.string()).optional(),
  status: z.record(z.string(), z.string()),
})
