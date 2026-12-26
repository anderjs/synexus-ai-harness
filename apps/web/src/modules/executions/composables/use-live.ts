import { ref, onScopeDispose } from 'vue'
import { event, type Entry } from '../schemas/event'
import { entryLimit, reconnectDelay } from '../constants/console'
export function useLive(id: string) {
  const entries = ref<Entry[]>([]),
    connected = ref(false)
  let sequence = 0,
    stopped = false,
    socket: WebSocket,
    timer: number
  function connect() {
    const url = new URL('/api/v1/ws/executions/' + encodeURIComponent(id), location.href)
    url.protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
    url.searchParams.set('after', String(sequence))
    socket = new WebSocket(url)
    socket.onopen = () => {
      connected.value = true
    }
    socket.onmessage = ({ data }) => {
      const next = event.parse(JSON.parse(data))
      if (next.sequence <= sequence) return
      sequence = next.sequence
      entries.value = [...entries.value, next].slice(-entryLimit)
    }
    socket.onclose = () => {
      connected.value = false
      if (!stopped) timer = window.setTimeout(connect, reconnectDelay)
    }
  }
  connect()
  onScopeDispose(() => {
    stopped = true
    clearTimeout(timer)
    socket.close()
  })
  return {
    entries,
    connected,
    clear: () => {
      entries.value = []
    },
  }
}
