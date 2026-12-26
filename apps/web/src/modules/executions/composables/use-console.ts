import { useTemplateRef, ref, watch, computed } from 'vue'
import { useClipboard } from '@vueuse/core'
import { useLive } from './use-live'
import { formatOutput } from '@/modules/executions/utils/output'
export function useConsole(id: string) {
  const { entries, connected, clear } = useLive(id)
  const auto = ref(true),
    expanded = ref(false),
    log = useTemplateRef<HTMLElement>('log')
  const output = computed(() => formatOutput(entries.value))
  const { copy, copied } = useClipboard()
  watch(
    output,
    () => {
      if (auto.value && log.value) log.value.scrollTop = log.value.scrollHeight
    },
    { flush: 'post' },
  )

  return { auto, expanded, output, connected, clear, copy, copied }
}
