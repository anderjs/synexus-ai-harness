import { z } from 'zod'
export const metricsSchema = z.object({
  total: z.number(),
  successful: z.number(),
  failed: z.number(),
  active: z.number(),
  average_ms: z.number().nullable(),
  available: z.number().nullable(),
})
export type Metrics = z.infer<typeof metricsSchema>
