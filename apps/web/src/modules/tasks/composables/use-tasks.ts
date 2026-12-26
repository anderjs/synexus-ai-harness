import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useQuery } from '@tanstack/vue-query'
import {
  useVueTable,
  getCoreRowModel,
  getSortedRowModel,
  getPaginationRowModel,
} from '@tanstack/vue-table'
import { tasks } from '@/modules/tasks/queries'
import { columns } from '@/modules/tasks/constants/columns'
import { matchesTask } from '@/modules/tasks/utils/filter'
export function useTasks() {
  const route = useRoute(),
    router = useRouter()
  function set(key: string, value: string) {
    router.replace({ query: { ...route.query, [key]: value || undefined } })
    table.setPageIndex(0)
  }
  const filter = (key: string) =>
    computed({ get: () => String(route.query[key] ?? ''), set: (v: string) => set(key, v) })
  const search = filter('q'),
    status = filter('status'),
    priority = filter('priority'),
    selected = filter('task')
  const open = computed({
    get: () => !!selected.value,
    set: (value: boolean) => {
      if (!value) selected.value = ''
    },
  })
  const draft = ref(status.value)
  const result = useQuery(computed(() => tasks(status.value)))
  const priorities = computed(() =>
    Array.from(new Set(result.data.value?.map((t) => t.priority).filter(Boolean))),
  )
  const rows = computed(() =>
    (result.data.value ?? []).filter((t) => matchesTask(t, priority.value, search.value)),
  )
  const table = useVueTable({
    data: rows,
    columns,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
  })

  return { search, status, priority, selected, open, draft, result, priorities, rows, table }
}
