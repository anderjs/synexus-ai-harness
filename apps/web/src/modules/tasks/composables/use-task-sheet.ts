import { computed, ref } from 'vue'
import { useQuery } from '@tanstack/vue-query'
import { preferences } from '@/modules/settings/queries'
import { executions } from '@/modules/executions/queries'
import { detail } from '../queries'
import { useTaskActions } from './use-actions'
import { useSelectedRepository } from '@/shared/composables/use-selected-repository'
import { blockedReason } from '@/modules/tasks/utils/eligibility'
export function useTaskSheet(id: () => string) {
  const task = useQuery(computed(() => detail(id()))),
    settings = useQuery(preferences()),
    runs = useQuery(executions())
  const { preview, start } = useTaskActions()
  const confirm = ref(false)

  const target = useSelectedRepository()
  const previous = computed(() => runs.data.value?.filter((r) => r.task_id === id()))
  const reason = computed(() =>
    blockedReason(
      target.value,
      settings.data.value?.eligible_status,
      runs.data.value,
      task.data.value?.status,
    ),
  )
  const busy = computed(() => preview.isPending.value || start.isPending.value)
  function commitAction() {
    confirm.value = false
    start.mutate({ id: id(), mode: 'run' })
  }

  return { task, settings, confirm, target, previous, reason, busy, commitAction, preview, start }
}
