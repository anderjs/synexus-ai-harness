import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useQuery } from '@tanstack/vue-query'
import { executions } from '@/modules/executions/queries'
export function useExecutions() {
  const route = useRoute(),
    router = useRouter(),
    runs = useQuery(executions())
  const search = computed({
    get: () => String(route.query.q ?? ''),
    set: (q: string) => router.replace({ query: { q } }),
  })
  const rows = computed(() =>
    runs.data.value?.filter((r) =>
      [r.execution_id, r.task_title, r.status, r.task_id]
        .join(' ')
        .toLowerCase()
        .includes(search.value.toLowerCase()),
    ),
  )

  return { runs, search, rows }
}
