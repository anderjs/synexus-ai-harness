import { previewTask, startTask } from '../api'
import { useUi } from '@/app/ui'
import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { useRouter } from 'vue-router'
export function useTaskActions() {
  const ui = useUi()
  const router = useRouter(),
    client = useQueryClient()
  const preview = useMutation({
    mutationFn: (id: string) => previewTask(id, ui.repository),
  })
  const start = useMutation({
    mutationFn: ({ id, mode }: { id: string; mode: 'plan' | 'run' }) =>
      startTask(id, mode, ui.repository),
    onSuccess: async (result) => {
      await client.invalidateQueries({ queryKey: ['executions'] })
      await router.push('/executions/' + result.execution_id)
    },
  })
  return { preview, start }
}
