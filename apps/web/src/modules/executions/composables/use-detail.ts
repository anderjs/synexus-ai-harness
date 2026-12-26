import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import { useQuery, useMutation } from '@tanstack/vue-query'
import { cancelExecution } from '../api'
import { execution, executionChanges } from '../queries'
import { changeKind, describe } from '@/modules/executions/utils/details'
export function useDetail() {
  const route = useRoute(),
    id = computed(() => String(route.params.id))
  const run = useQuery(computed(() => execution(id.value))),
    row = run.data
  const tab = ref('Overview')
  const changes = useQuery(computed(() => executionChanges(id.value)))
  const cancel = useMutation({
    mutationFn: () => cancelExecution(id.value),
    onSuccess: () => run.refetch(),
  })
  const details = computed(() => describe(id.value, row.value))
  const kind = (file: string) => changeKind(changes.data.value?.status[file] ?? '')

  return { id, run, row, tab, changes, cancel, details, kind }
}
