import { post, request } from '@/shared/http'
import { integrationSchema } from '@/shared/schemas/system'
import { settingsSchema, type Settings } from './schemas/settings'

export const connectClickUp = (action: 'connect' | 'test') =>
  post('integrations/clickup/' + action, integrationSchema)
export const updateSettings = (data: Settings) =>
  request('settings', settingsSchema, {
    method: 'PATCH',
    body: JSON.stringify(settingsSchema.parse(data)),
  })
