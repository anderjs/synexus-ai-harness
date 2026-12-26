import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { connectClickUp, updateSettings } from '../api'
export function useSettingsActions() {
  const client = useQueryClient()
  const integrate = useMutation({
    mutationFn: connectClickUp,
    onSuccess: (data) => {
      client.setQueryData(['integrations', 'clickup', 'status'], data)
      if (data.connected) client.invalidateQueries({ queryKey: ['tasks'] })
    },
  })
  const save = useMutation({
    mutationFn: updateSettings,
    onSuccess: (data) => {
      client.setQueryData(['settings'], data)
      client.invalidateQueries({
        predicate: (q) => ['dashboard', 'tasks', 'integrations'].includes(String(q.queryKey[0])),
      })
    },
  })
  return { integrate, save }
}
