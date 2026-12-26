import { computed, ref, watchEffect } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { onKeyStroke, useMediaQuery } from '@vueuse/core'
import { useUi } from '@/app/ui'
import { pages } from '@/app/constants/pages'
export function useNavigation() {
  const ui = useUi(),
    route = useRoute(),
    router = useRouter()
  const mobile = useMediaQuery('(max-width: 760px)'),
    drawer = ref(false)
  const term = ref('')
  watchEffect(() => document.documentElement.classList.toggle('dark', ui.dark))
  onKeyStroke('k', (e) => {
    if (e.metaKey || e.ctrlKey) {
      e.preventDefault()
      ui.palette = !ui.palette
    }
  })
  onKeyStroke('Escape', () => {
    drawer.value = false
  })
  function toggleNav() {
    if (mobile.value) drawer.value = !drawer.value
    else ui.collapsed = !ui.collapsed
  }
  function navigate(path: string) {
    ui.palette = false
    drawer.value = false
    router.push({ path, query: term.value ? { q: term.value } : {} })
    term.value = ''
  }
  const choices = computed(() =>
    pages.filter(
      (p) =>
        !term.value ||
        ['Tasks', 'Executions'].includes(p.name) ||
        p.name.toLowerCase().includes(term.value.toLowerCase()),
    ),
  )
  function commitAction() {
    ui.toggle()
    ui.palette = false
  }

  return { ui, route, mobile, drawer, term, toggleNav, navigate, choices, commitAction }
}
