<script setup lang="ts">
import Modal from '@/shared/components/Modal.vue'
import State from '@/shared/components/State.vue'
import { Button } from '@/shared/components/ui/button'
import { useTaskSheet } from '@/modules/tasks/composables/use-task-sheet'
const props = defineProps<{ id: string }>()
const open = defineModel<boolean>({ required: true })
const { task, settings, confirm, target, previous, reason, busy, commitAction, preview, start } =
  useTaskSheet(() => props.id)
</script>
<template>
  <Modal v-model="open" title="Task details" sheet>
    <State :loading="task.isPending.value" :error="task.error.value">
      <template v-if="task.data.value"
        ><code>{{ id }} · {{ task.data.value.status }}</code>
        <h1>{{ task.data.value.title }}</h1>
        <p>
          {{ task.data.value.priority ?? 'No priority' }} ·
          {{ task.data.value.list_name ?? 'No list metadata' }}
        </p>
        <h3>Description & acceptance criteria</h3>
        <pre>{{ task.data.value.description || 'No description provided.' }}</pre>
        <div class="inline wrap">
          <button
            class="outline"
            :disabled="busy || !target || !!target.error"
            @click="start.mutate({ id, mode: 'plan' })"
          >
            Generate plan
          </button>
          <button class="outline" :disabled="busy" @click="preview.mutate(id)">Dry run</button>
          <Button :disabled="busy || !!reason" @click="confirm = true">Execute task</Button>
        </div>
        <p>{{ reason || 'Eligible for implementation' }}</p>
        <p v-if="preview.data.value">
          {{
            preview.data.value.blocked_by_dirty_tree
              ? 'Dirty repository — execution blocked'
              : 'Dry run passed. No changes made.'
          }}
        </p>
        <p role="alert" v-if="preview.error.value || start.error.value">
          {{ preview.error.value?.message ?? start.error.value?.message }}
        </p>
        <h3>Previous executions</h3>
        <p v-if="!previous?.length">No recent executions for this task.</p>
        <RouterLink v-for="r in previous" :key="r.execution_id" :to="'/executions/' + r.execution_id"
          >{{ r.execution_mode }} · {{ r.status }}</RouterLink
        >
      </template></State
    ></Modal
  >
  <Modal v-model="confirm" title="Confirm implementation"
    ><h3>{{ task.data.value?.title }}</h3>
    <p>{{ target?.path }} · {{ target?.branch }}</p>
    <p>
      {{ target?.changes.length }} existing modifications · Codex
      {{ settings.data.value?.model ?? 'default model' }} · {{ settings.data.value?.timeout_seconds }}s
    </p>
    <p>Workspace write access. No commit, push or automatic rollback. Human review required.</p>
    <p>{{ reason }}</p>
    <div class="row">
      <button class="outline" @click="confirm = false">Back</button
      ><Button :disabled="!!reason || busy" @click="commitAction">Confirm execution</Button>
    </div></Modal
  >
</template>
