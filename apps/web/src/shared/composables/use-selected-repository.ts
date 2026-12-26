import { useUi } from '@/app/ui'
import { computed } from 'vue'
import { useQuery } from '@tanstack/vue-query'
import { repositories } from '../system'
export function useSelectedRepository() {
  const ui = useUi()
  const repos = useQuery(repositories())
  return computed(() => repos.data.value?.find((r) => r.id === ui.repository))
}
