import { defineStore } from 'pinia'
import { useStorage } from '@vueuse/core'
import { ref } from 'vue'
export const useUi = defineStore('ui', () => {
  const dark = useStorage('snx.dark', true),
    collapsed = useStorage('snx.collapsed', false),
    repository = useStorage('snx.repo', 'local'),
    palette = ref(false)
  function toggle() {
    dark.value = !dark.value
  }
  return { dark, collapsed, repository, palette, toggle }
})
