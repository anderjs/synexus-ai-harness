import { query } from '@/shared/query'
import { settingsSchema } from '@/modules/settings/schemas/settings'
export const preferences = () => query('settings', settingsSchema)
