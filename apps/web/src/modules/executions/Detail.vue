<script setup lang="ts">
import { active } from '@/modules/executions/utils/active'
import Console from './Console.vue'
import State from '@/shared/components/State.vue'
import { tabs } from '@/modules/executions/constants/tabs'
import { useDetail } from '@/modules/executions/composables/use-detail'
const { id, run, row, tab, changes, cancel, details, kind } = useDetail()
</script>
<template>
  <State :loading="run.isPending.value" :error="run.error.value"
    ><template v-if="row">
      <div class="heading">
        <div>
          <h1>{{ row.task_title }}</h1>
          <p>{{ row.execution_mode }} · {{ row.status }}</p>
        </div>
        <button
          class="outline bad"
          v-if="active(row)"
          :disabled="cancel.isPending.value || cancel.isSuccess.value"
          @click="cancel.mutate()"
        >
          {{ cancel.isSuccess.value ? 'Cancellation requested' : 'Cancel execution' }}
        </button>
      </div>
      <p role="alert">{{ cancel.error.value?.message }}</p>
      <div class="filters">
        <button v-for="t in tabs" :key="t" :class="{ current: tab === t }" @click="tab = t">
          {{ t }}
        </button>
      </div>
      <section class="panel padded">
        <dl v-if="tab === 'Overview'">
          <template v-for="(value, key) in details" :key="key">
            <dt>{{ key }}</dt>
            <dd>{{ value ?? '—' }}</dd>
          </template>
        </dl>
        <Console v-if="tab === 'Console'" :key="id" :id="id" />
        <div v-if="tab === 'Changes'">
          <h3>Observed changes · attribution unknown</h3>
          <p v-if="!changes.data.value?.observed.length">No recorded changes</p>
          <pre v-for="file in changes.data.value?.observed" :key="file"
            >{{ kind(file) }} · {{ file }} {{ changes.data.value?.diff_stats?.[file] }}</pre>
          <h3>Pre-existing modifications</h3>
          <pre>{{ changes.data.value?.existing.join('\n') || 'None' }}</pre>
        </div>
        <div v-if="tab === 'Result'">
          <p>
            Exit code: {{ row.exit_code ?? '—' }} · Validation:
            {{ row.result_summary.validation ?? 'Not verified' }} · Human review required
          </p>
          <pre>{{ row.result_summary.summary || 'No summary recorded' }}</pre>
          <p class="bad">{{ row.error_message }}</p>
        </div>
      </section>
    </template></State
  >
</template>
