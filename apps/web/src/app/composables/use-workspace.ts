import { computed } from 'vue'
import { useQuery } from '@tanstack/vue-query'
import { health, repositories } from '@/shared/system'
import { executions } from '@/modules/executions/queries'
import { active } from '@/modules/executions/utils/active'
export function useWorkspace() {
  const api = useQuery(health()),
    repos = useQuery(repositories()),
    runs = useQuery(executions())
  const count = computed(() => runs.data.value?.filter(active).length)
  return { api, repos, count }
}
