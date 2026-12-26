<script setup lang="ts">
import {
  DialogRoot,
  DialogPortal,
  DialogContent,
  DialogTitle,
  DialogOverlay,
  DialogClose,
} from 'reka-ui'
import { X } from 'lucide-vue-next'
defineProps<{ title: string; sheet?: boolean }>()
const emit = defineEmits<{ openAutoFocus: [event: Event] }>()
const open = defineModel<boolean>({ required: true })
</script>
<template>
  <DialogRoot v-model:open="open">
    <DialogPortal>
      <DialogOverlay class="overlay" />
      <DialogContent
        @open-auto-focus="emit('openAutoFocus', $event)"
        class="modal"
        :class="{ sheet }"
        :aria-describedby="undefined"
      >
        <div class="row">
          <DialogTitle>{{ title }}</DialogTitle>
          <DialogClose aria-label="Close">
            <X />
          </DialogClose>
        </div>
        <slot />
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>
