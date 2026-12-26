// @vitest-environment jsdom
import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { effectScope } from 'vue'
import { useUi } from '@/app/ui'
import { duration } from '@/shared/utils/time'
import { tasks } from '@/modules/tasks/queries'
import { taskSchema } from '@/modules/tasks/schemas/tasks'
import { request } from '@/shared/http'
import { useLive } from '@/modules/executions/composables/use-live'
import State from '@/shared/components/State.vue'

describe('web boundaries', () => {
  it('formats duration without inventing evidence', () => {
    expect(duration(null)).toBe('—')
    expect(duration(1300)).toBe('1.3 s')
  })
  it('scopes task queries by status', () => {
    expect(tasks('Ready').queryKey).not.toEqual(tasks('Closed').queryKey)
  })
  it('rejects invalid HTTP payloads', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('{}')))
    await expect(request('tasks/a', taskSchema)).rejects.toThrow()
    vi.unstubAllGlobals()
  })
  it('keeps preferences in the client store', () => {
    setActivePinia(createPinia())
    const ui = useUi()
    const previous = ui.dark
    ui.toggle()
    expect(ui.dark).toBe(!previous)
  })
  it('distinguishes loading, failure and empty', async () => {
    const state = mount(State, { props: { loading: true, empty: 'No tasks' } })
    expect(state.text()).toContain('Loading')
    await state.setProps({ loading: false })
    expect(state.text()).toBe('No tasks')
    await state.setProps({ error: new Error('Offline') })
    expect(state.text()).toBe('Offline')
  })
  it('resumes without duplicate events', () => {
    vi.useFakeTimers()
    const sockets: Socket[] = []
    class Socket {
      onmessage?: (e: { data: string }) => void
      onclose?: () => void
      constructor(public url: URL) {
        sockets.push(this)
      }
      close() {
        this.onclose?.()
      }
    }
    vi.stubGlobal('WebSocket', Socket)
    const scope = effectScope()
    const live = scope.run(() => useLive('run'))
    const event = {
      data: JSON.stringify({
        sequence: 7,
        timestamp: 'now',
        type: 'progress',
        payload: { message: 'working' },
      }),
    }
    sockets[0].onmessage?.(event)
    sockets[0].close()
    vi.advanceTimersByTime(1600)
    expect(sockets[1].url.searchParams.get('after')).toBe('7')
    sockets[1].onmessage?.(event)
    expect(live?.entries.value).toHaveLength(1)
    scope.stop()
    vi.unstubAllGlobals()
    vi.useRealTimers()
  })
})
