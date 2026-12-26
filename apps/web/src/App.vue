<script setup lang="ts">
import {
  PanelLeft,
  Search,
  Sun,
  Moon,
  FolderGit2,
  Activity,
  ChevronRight,
  ChevronsUpDown,
  Cpu,
} from 'lucide-vue-next'
import { pages } from '@/app/constants/pages'
import { useTemplateRef } from 'vue'
import Modal from '@/shared/components/Modal.vue'
import { useWorkspace } from '@/app/composables/use-workspace'
import { useNavigation } from '@/app/composables/use-navigation'
const searchInput = useTemplateRef<HTMLInputElement>('searchInput')
function focusSearch(event: Event) {
  if (searchInput.value) {
    event.preventDefault()
    searchInput.value.focus()
  }
}
const { api, repos, count } = useWorkspace()
const { ui, route, mobile, drawer, term, toggleNav, navigate, choices, commitAction } = useNavigation()
</script>
<template>
  <div class="shell" :class="{ collapsed: ui.collapsed && !mobile, drawer }">
    <button v-if="drawer && mobile" class="overlay" aria-label="Close navigation" @click="drawer = false" />
    <aside>
      <div class="brand">
        <svg viewBox="0 0 32 32" width="30" height="30" aria-hidden="true">
          <path fill="currentColor" d="M1 11 15 3h7L8 11l14 8-7 4L1 15zm30 10L17 29h-7l14-8-14-8 7-4 14 8z" />
        </svg><strong>SNX <span>Harness AI</span></strong>
      </div>
      <div class="picker">
        <FolderGit2 /><select aria-label="Repository" v-model="ui.repository">
          <option v-if="!repos.data.value?.length" value="local">Local repository</option>
          <option v-for="r in repos.data.value" :key="r.id" :value="r.id">{{ r.name }}</option>
        </select>
        <ChevronsUpDown />
      </div>
      <nav>
        <small>Workspace</small>
        <RouterLink v-for="page in pages" :key="page.path" :to="page.path" :aria-label="page.name" :class="{
          current:
            route.path === page.path || (page.path === '/executions' && route.name === 'Execution'),
        }" @click="drawer = false">
          <component :is="page.icon" /><span>{{ page.name }}</span>
        </RouterLink>
      </nav>
      <footer>
        <Cpu />
        <div>
          <b>Local environment</b>
          <div class="inline">
            <i :class="{ online: api.isSuccess.value }" />{{
              api.isSuccess.value ? 'API connected' : 'API offline'
            }}
          </div>
        </div>
      </footer>
    </aside>
    <div class="body">
      <header>
        <button aria-label="Toggle navigation" @click="toggleNav">
          <PanelLeft />
        </button><span class="crumb">Workspace
          <ChevronRight />
        </span><b>{{ route.name }}</b>
        <div class="spacer" />
        <button class="command" aria-label="Command palette" @click="ui.palette = true">
          <Search /><span>Search…</span><kbd>⌘ K</kbd>
        </button>
        <RouterLink to="/executions" class="active-count" aria-label="Active executions">
          <Activity />{{ count ?? '—' }} <span>active</span>
        </RouterLink><button aria-label="Toggle theme" @click="ui.toggle">
          <Sun v-if="ui.dark" />
          <Moon v-else />
        </button>
      </header>
      <main>
        <RouterView />
      </main>
    </div>
    <Modal @open-auto-focus="focusSearch" v-model="ui.palette" title="Command palette"><input ref="searchInput"
        v-model="term" placeholder="Search tasks and executions…" aria-label="Search commands"
        @keyup.enter="navigate(choices[0]?.path ?? '/tasks')" /><button class="choice" v-for="p in choices"
        :key="p.path" @click="navigate(p.path)">
        <component :is="p.icon" />{{ p.name }} {{ term ? ' · ' + term : '' }}
      </button><button class="choice" @click="commitAction">
        <Sun />Switch theme
      </button></Modal>
  </div>
</template>
