import { errorSchema } from '@/shared/schemas/system'
import { z } from 'zod'
export async function request<T>(
  path: string,
  schema: z.ZodType<T>,
  options: RequestInit = {},
): Promise<T> {
  const response = await fetch('/api/v1/' + path, {
    ...options,
    headers: { 'X-SNX-Client': 'web', 'Content-Type': 'application/json', ...options.headers },
  })
  const body: unknown = await response.json().catch(() => null)
  if (!response.ok) {
    const err = errorSchema.safeParse(body)
    throw new Error(err.success ? err.data.error : 'Local API unavailable. Check snx serve.')
  }
  return schema.parse(body)
}
export const post = <T>(path: string, schema: z.ZodType<T>) =>
  request(path, schema, { method: 'POST', headers: { 'Idempotency-Key': crypto.randomUUID() } })
