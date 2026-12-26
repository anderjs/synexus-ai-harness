<script setup lang="ts">
import { date, duration } from '@/shared/utils/time'
import State from '@/shared/components/State.vue'
import { useExecutions } from '@/modules/executions/composables/use-executions'
const { runs, search, rows } = useExecutions()
</script>
<template>
  <div class="heading">
    <h1>Executions</h1>
    <input v-model="search" aria-label="Search executions" placeholder="Search executions…" />
  </div>
  <section class="panel">
    <State
      :loading="runs.isPending.value"
      :error="runs.error.value"
      :empty="rows?.length ? '' : 'No matching executions'"
    >
      <div class="scroll">
        <table>
          <thead>
            <tr>
              <th
                v-for="label in [
                  'Execution ID',
                  'Task',
                  'Mode',
                  'Status',
                  'Duration',
                  'Started',
                  'Actions',
                ]"
                :key="label"
              >
                {{ label }}
              </th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in rows" :key="r.execution_id">
              <td>
                <code>{{ r.execution_id.slice(0, 8) }}</code>
              </td>
              <td>{{ r.task_title }}</td>
              <td>{{ r.execution_mode }}</td>
              <td>{{ r.status }}</td>
              <td>{{ duration(r.duration_ms) }}</td>
              <td>{{ date(r.started_at) }}</td>
              <td>
                <RouterLink :to="'/executions/' + r.execution_id">Inspect</RouterLink>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </State>
  </section>
</template>
