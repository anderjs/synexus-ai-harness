import { post } from '@/shared/http'
import { startedSchema } from './schemas/executions'

export const executionPath = (id: string) => 'executions/' + encodeURIComponent(id)
export const cancelExecution = (id: string) => post(executionPath(id) + '/cancel', startedSchema)
