<script setup lang="ts">
defineProps<{ loading: boolean; error?: Error | null; empty?: string }>()
</script>
<template>
  <div v-if="loading" role="status" class="skeleton">Loading…</div>
  <div v-else-if="error" role="alert" class="warning">{{ error.message }}</div>
  <div v-else-if="empty" class="empty">{{ empty }}</div>
  <slot v-else />
</template>
