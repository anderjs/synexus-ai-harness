import { post } from '@/shared/http'
import { endpoint } from './utils/endpoint'
import { previewSchema } from './schemas/tasks'
import { startedSchema } from '@/modules/executions/schemas/executions'

export const previewTask = (id: string, repository: string) =>
  post(endpoint(id, 'dry-run', repository), previewSchema)
export const startTask = (id: string, mode: 'plan' | 'run', repository: string) =>
  post(endpoint(id, mode, repository), startedSchema)
