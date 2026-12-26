<script setup lang="ts">
import { useConsole } from '@/modules/executions/composables/use-console'
const props = defineProps<{ id: string }>()
const { auto, expanded, output, connected, clear, copy, copied } = useConsole(props.id)
</script>
<template>
  <section class="terminal" :class="{ expanded }">
    <div class="inline wrap">
      <span>{{ connected ? 'Live' : 'Reconnecting…' }}</span><label
        ><input type="checkbox" v-model="auto" />Auto-scroll</label
      ><button @click="copy(output)">{{ copied ? 'Copied' : 'Copy' }}</button
      ><button @click="clear">Clear</button
      ><button @click="expanded = !expanded">{{ expanded ? 'Collapse' : 'Expand' }}</button>
    </div>
    <pre ref="log" role="log">{{ output || 'Waiting for events…' }}</pre>
  </section>
</template>
