import { query } from '@/shared/query'
import { healthSchema, repoSchema, integrationSchema } from './schemas/system'
import { polling } from '@/shared/constants/timing'
export const health = () => query('health', healthSchema, polling.health)
export const repositories = () => query('repositories', repoSchema.array(), polling.repositories)
export const integration = (name: 'codex' | 'clickup') =>
  query('integrations/' + name + '/status', integrationSchema)
