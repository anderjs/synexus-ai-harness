import { computed } from 'vue'
import { useQuery, useQueryClient } from '@tanstack/vue-query'
import { Server, CodeXml, ChevronsUp } from 'lucide-vue-next'
import { query } from '@/shared/query'
import { health, integration } from '@/shared/system'
import { executions } from '@/modules/executions/queries'
import { tasks } from '@/modules/tasks/queries'
import { preferences } from '@/modules/settings/queries'
import { useSelectedRepository } from '@/shared/composables/use-selected-repository'
import { polling } from '@/shared/constants/timing'
import { metricsSchema } from '@/modules/dashboard/schemas/metrics'
import { metricCards } from '@/modules/dashboard/utils/cards'
export function useDashboard() {
  const client = useQueryClient()
  const stats = useQuery(query('dashboard', metricsSchema, polling.dashboard))
  const runs = useQuery(executions()),
    queue = useQuery(tasks()),
    settings = useQuery(preferences())
  const codex = useQuery(integration('codex')),
    clickup = useQuery(integration('clickup')),
    api = useQuery(health())

  const repo = useSelectedRepository()
  const metrics = computed(() => metricCards(stats.data.value))
  const services = computed(
    () =>
      [
        ['Local API', Server, api.isSuccess.value],
        ['Codex CLI', CodeXml, codex.data.value?.connected],
        ['ClickUp MCP', ChevronsUp, clickup.data.value?.connected],
      ] as const,
  )
  const refresh = () => client.refetchQueries({ type: 'active' })

  return { stats, refresh, runs, queue, settings, clickup, repo, metrics, services }
}
