import { computed, ref } from 'vue'
import { useQuery } from '@tanstack/vue-query'
import { useUi } from '@/app/ui'
import { preferences } from '@/modules/settings/queries'
import { integration } from '@/shared/system'
import { type Settings, settingsSchema } from '@/modules/settings/schemas/settings'
import { useSettingsActions } from './use-actions'
import { useSelectedRepository } from '@/shared/composables/use-selected-repository'
export function useSettings() {
  const ui = useUi(),
    cfg = useQuery(preferences()),
    agent = useQuery(integration('codex')),
    clickup = useQuery(integration('clickup'))
  const { integrate, save } = useSettingsActions()
  const draft = ref<Settings | null>(null)
  const values = computed(() => draft.value ?? cfg.data.value)
  function edit<K extends keyof Settings>(key: K, value: Settings[K]) {
    if (values.value) draft.value = { ...values.value, [key]: value }
    save.reset()
  }
  const target = useSelectedRepository()
  function selectEffort(e: Event) {
    if (e.target instanceof HTMLSelectElement) {
      const v = e.target.value
      edit('reasoning_effort', settingsSchema.shape.reasoning_effort.safeParse(v).data ?? null)
    }
  }
  function submit() {
    if (draft.value)
      save.mutate(draft.value, {
        onSuccess: () => {
          draft.value = null
        },
      })
  }

  return { ui, cfg, agent, clickup, draft, values, target, edit, selectEffort, submit, integrate, save }
}
