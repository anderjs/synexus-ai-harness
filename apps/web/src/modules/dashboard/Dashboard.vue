<script setup lang="ts">
import { recentExecutions, recentTasks } from './constants/limits'
import {
  Activity,
  ArrowUpRight,
  ListTodo,
  RefreshCw,
  GitBranch,
  FolderGit2,
  Terminal,
  Plug,
  ChevronRight,
  SquareTerminal,
} from 'lucide-vue-next'
import { duration, date } from '@/shared/utils/time'
import { Button } from '@/shared/components/ui/button'
import State from '@/shared/components/State.vue'
import { useDashboard } from '@/modules/dashboard/composables/use-dashboard'
const { stats, refresh, runs, queue, settings, clickup, repo, metrics, services } = useDashboard()
</script>
<template>
  <div class="heading">
    <div>
      <h1>Dashboard</h1>
      <p>Execution activity and workspace health</p>
    </div>
    <div class="inline">
      <button class="outline" aria-label="Refresh dashboard" @click="refresh">
        <RefreshCw :class="{ spin: stats.isFetching.value }" /></button
      ><Button as-child>
        <RouterLink to="/tasks"> <ListTodo />View tasks </RouterLink>
      </Button>
    </div>
  </div>
  <div class="metrics panel">
    <div v-for="[label, value, icon, color] in metrics" :key="label">
      <div class="inline"><component :is="icon" :class="color" />{{ label }}</div>
      <strong>{{ value ?? '—' }}</strong>
    </div>
  </div>
  <div class="dashboard">
    <section class="panel">
      <div class="panel-head">
        <h2><SquareTerminal />Recent executions</h2>
        <RouterLink to="/executions"
          >View all
          <ArrowUpRight />
        </RouterLink>
      </div>
      <State :loading="runs.isPending.value" :error="runs.error.value">
        <div class="scroll">
          <table>
            <thead>
              <tr>
                <th>Task</th>
                <th>Status</th>
                <th>Duration</th>
                <th>Started</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="run in runs.data.value?.slice(0, recentExecutions)" :key="run.execution_id">
                <td>
                  <RouterLink :to="'/executions/' + run.execution_id">{{ run.task_title }}</RouterLink>
                </td>
                <td>{{ run.status }}</td>
                <td>{{ duration(run.duration_ms) }}</td>
                <td>{{ date(run.started_at) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div v-if="!runs.data.value?.length" class="empty">
          <div class="trace">
            <Terminal />
          </div>
          <h3>No executions yet</h3>
          <p>Plan or run a task to see its progress here.</p>
          <RouterLink to="/tasks"
            >Browse tasks
            <ChevronRight />
          </RouterLink>
        </div>
      </State>
    </section>
    <section class="panel">
      <div class="panel-head">
        <h2><Activity />System health</h2>
        <RouterLink to="/settings" aria-label="Integration settings">
          <ArrowUpRight />
        </RouterLink>
      </div>
      <div class="health">
        <div v-for="[label, icon, connected] in services" :key="label" class="row">
          <span class="inline"> <component :is="icon" />{{ label }} </span
          ><span class="inline muted"
            ><i :class="{ online: connected }" />{{
              connected === undefined ? 'Checking' : connected ? 'Connected' : 'Disconnected'
            }}</span
          >
        </div>
      </div>
    </section>
    <section class="panel">
      <div class="panel-head">
        <h2><ListTodo />{{ settings.data.value?.eligible_status ?? 'Ready for AI' }}</h2>
        <RouterLink to="/tasks"
          >View all
          <ArrowUpRight />
        </RouterLink>
      </div>
      <div v-if="clickup.data.value?.connected === false" class="connect">
        <div class="plug">
          <Plug />
        </div>
        <div>
          <h3>Connect ClickUp</h3>
          <p>Link your workspace to load eligible tasks.</p>
        </div>
        <RouterLink class="outline" to="/settings#clickup"
          >Set up
          <ArrowUpRight />
        </RouterLink>
      </div>
      <State
        v-else
        :loading="queue.isPending.value"
        :error="queue.error.value"
        :empty="queue.data.value?.length ? '' : 'No eligible tasks'"
      >
        <RouterLink
          v-for="task in queue.data.value?.slice(0, recentTasks)"
          :key="task.id"
          :to="{ path: '/tasks', query: { task: task.id } }"
          class="list-row"
          >{{ task.title }}
          <ChevronRight />
        </RouterLink>
      </State>
    </section>
    <section class="panel">
      <div class="panel-head">
        <h2><FolderGit2 />Repository</h2>
        <RouterLink to="/settings#repository" aria-label="Repository settings">
          <ArrowUpRight />
        </RouterLink>
      </div>
      <div class="repo">
        <b>{{ repo?.name ?? 'Not configured' }}</b><code class="inline"
          ><GitBranch />{{ repo?.branch ?? repo?.expected_branch ?? '—' }}</code
        >
        <p :class="{ warning: repo?.error }">
          {{ repo?.error ?? (repo ? repo.changes.length + ' local changes' : 'Waiting for API') }}
        </p>
      </div>
    </section>
  </div>
</template>
