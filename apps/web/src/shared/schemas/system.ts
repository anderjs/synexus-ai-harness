import { z } from 'zod'
export const integrationSchema = z.object({ connected: z.boolean(), detail: z.string() })
export const repoSchema = z.object({
  id: z.string(),
  name: z.string(),
  path: z.string(),
  branch: z.string().nullable(),
  expected_branch: z.string(),
  changes: z.array(z.string()),
  error: z.string().nullable(),
})
export type Repository = z.infer<typeof repoSchema>
export const healthSchema = z.object({ status: z.string() })
export const errorSchema = z.object({ error: z.string() })
