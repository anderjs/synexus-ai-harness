<script setup lang="ts">
import { efforts } from './constants/effort'
import { Button } from '@/shared/components/ui/button'
import State from '@/shared/components/State.vue'
import { input } from '@/modules/settings/utils/input'
import { useSettings } from '@/modules/settings/composables/use-settings'
const { ui, cfg, agent, clickup, draft, values, target, edit, selectEffort, submit, integrate, save } =
  useSettings()
</script>
<template>
  <div class="heading">
    <h1>Settings</h1>
    <Button :disabled="!draft || save.isPending.value" @click="submit">Save changes</Button>
  </div>
  <p role="status">{{ save.isSuccess.value ? 'Settings saved' : save.error.value?.message }}</p>
  <div class="settings">
    <section class="panel padded">
      <h2>General</h2>
      <label><input type="checkbox" v-model="ui.dark" />Dark mode</label
      ><label><input type="checkbox" v-model="ui.collapsed" />Collapse sidebar</label>
    </section>
    <section class="panel padded" id="repository">
      <h2>Repository</h2>
      <code>{{ target?.path }}</code>
      <p>Branch: {{ target?.branch ?? '—' }} · Expected: {{ target?.expected_branch }}</p>
      <p>{{ target?.error ?? 'Protected checkout' }}</p>
      <pre>{{ target?.changes.join('\n') || 'No recorded modifications' }}</pre>
    </section>
    <State :loading="cfg.isPending.value" :error="cfg.error.value"
      ><template v-if="values">
        <section class="panel padded">
          <h2>Codex CLI</h2>
          <p>
            {{ agent.data.value?.connected ? 'Authenticated · ' : '' }}{{ agent.data.value?.detail }}
          </p>
          <label
            >Model<input
              :value="values.model"
              placeholder="CLI default"
              @input="edit('model', input($event) || null)"
          /></label>
          <label
            >Reasoning<select :value="values.reasoning_effort ?? ''" @change="selectEffort">
              <option value="">Default</option>
              <option v-for="effort in efforts" :key="effort">{{ effort }}</option>
            </select></label
          >
        </section>
        <section id="clickup" class="panel padded">
          <h2>ClickUp MCP</h2>
          <p>{{ clickup.data.value?.detail }}</p>
          <div class="inline">
            <button
              class="outline"
              :disabled="integrate.isPending.value"
              @click="integrate.mutate('connect')"
            >
              Connect ClickUp</button
            ><button
              class="outline"
              :disabled="integrate.isPending.value"
              @click="integrate.mutate('test')"
            >
              Test connection
            </button>
          </div>
          <p>{{ integrate.error.value?.message }}</p>
          <label
            >Workspace ID<input
              :value="values.workspace_id"
              @input="edit('workspace_id', input($event) || null)"
          /></label>
          <label
            >List IDs<input
              :value="values.list_ids.join(',')"
              @change="
                edit(
                  'list_ids',
                  input($event)
                    .split(',')
                    .map((s) => s.trim())
                    .filter(Boolean),
                )
              "
          /></label>
          <label
            >Eligible status<input
              :value="values.eligible_status"
              @input="edit('eligible_status', input($event))"
          /></label>
          <label
            ><input
              type="checkbox"
              :checked="values.update_status"
              @change="edit('update_status', !values.update_status)"
            />Synchronize status</label
          >
          <label
            ><input
              type="checkbox"
              :checked="values.publish_report"
              @change="edit('publish_report', !values.publish_report)"
            />Publish reports</label
          >
        </section>
        <section class="panel padded">
          <h2>Execution</h2>
          <p>One writer · Dirty checkouts protected</p>
          <label
            >Timeout (seconds)<input
              type="number"
              min="1"
              :value="values.timeout_seconds"
              @input="edit('timeout_seconds', Number(input($event)))" /></label
          ><label
            >Readers<input
              type="number"
              min="1"
              max="3"
              :value="values.max_parallel_readers"
              @input="edit('max_parallel_readers', Number(input($event)))"
          /></label>
        </section> </template
    ></State>
  </div>
</template>
