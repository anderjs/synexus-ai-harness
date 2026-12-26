import { z } from 'zod'
export const event = z.object({
  sequence: z.number(),
  timestamp: z.string(),
  type: z.string(),
  payload: z.object({ message: z.string() }),
})
export type Entry = z.infer<typeof event>
