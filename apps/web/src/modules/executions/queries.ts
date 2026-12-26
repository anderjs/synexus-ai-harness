import { query } from '@/shared/query'
import { executionPath } from './api'
import { executionSchema } from './schemas/executions'
import { changesSchema } from './schemas/changes'
import { polling } from '@/shared/constants/timing'

export const executions = () => query('executions', executionSchema.array(), polling.executions)
export const execution = (id: string) => query(executionPath(id), executionSchema, polling.detail)
export const executionChanges = (id: string) =>
  query(executionPath(id) + '/changes', changesSchema, polling.executions)
