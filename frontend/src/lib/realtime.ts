import { useEffect, useRef, useState } from 'react'
import { API, refreshAccessToken } from './api'

type Message = { type: string; order_id?: number; notification?: unknown; detail?: string; [key: string]: unknown }
type Listener = { orderId: number | null; notifications: boolean; callback: (message: Message) => void }
const listeners = new Map<number, Listener>()
let socket: WebSocket | null = null
let reconnectTimer: ReturnType<typeof setTimeout> | undefined
let idleTimer: ReturnType<typeof setTimeout> | undefined
let retry = 0
let nextId = 0
let epoch = 0
let authenticated = false
let refreshing = false
let refreshAttempted = false
let denied = false
const subscribed = new Set<number>()
let notificationsSubscribed = false

function publish(message: Message) {
  for (const listener of listeners.values()) {
    if (message.type.startsWith('connection.') || message.type === 'error' ||
      (listener.orderId !== null && message.order_id === listener.orderId) ||
      (listener.notifications && message.type === 'notification.new')) listener.callback(message)
  }
}
function cancelRetry() { if (reconnectTimer !== undefined) clearTimeout(reconnectTimer); reconnectTimer = undefined }
function stop() {
  epoch++
  cancelRetry()
  refreshing = false
  const previous = socket
  socket = null
  authenticated = false
  subscribed.clear()
  notificationsSubscribed = false
  // A delayed close from this socket must never clear its replacement.
  if (previous) { previous.onclose = null; previous.onmessage = null; previous.onerror = null; previous.onopen = null; previous.close() }
}
function syncTopics() {
  if (!socket || socket.readyState !== WebSocket.OPEN || !authenticated) return
  const wanted = new Set([...listeners.values()].flatMap(x => x.orderId === null ? [] : [x.orderId]))
  for (const id of subscribed) if (!wanted.has(id)) {
    socket.send(JSON.stringify({ type: 'unsubscribe.order', order_id: id })); subscribed.delete(id)
  }
  for (const id of wanted) if (!subscribed.has(id)) {
    socket.send(JSON.stringify({ type: 'subscribe.order', order_id: id })); subscribed.add(id)
  }
  if (!notificationsSubscribed && [...listeners.values()].some(x => x.notifications)) {
    socket.send(JSON.stringify({ type: 'subscribe.notifications' })); notificationsSubscribed = true
  }
}
function scheduleReconnect() {
  if (reconnectTimer !== undefined || !listeners.size || denied || !sessionStorage.getItem('foodrush.access')) return
  const delay = Math.min(30000, 800 * 2 ** Math.min(retry++, 6))
  reconnectTimer = setTimeout(() => { reconnectTimer = undefined; ensureSocket() }, delay)
}
function ensureSocket() {
  if (socket || refreshing || denied || reconnectTimer !== undefined || !listeners.size) return
  const token = sessionStorage.getItem('foodrush.access')
  if (!token) return
  const base = new URL(API, window.location.href)
  base.protocol = base.protocol === 'https:' ? 'wss:' : 'ws:'
  base.pathname = '/ws/orders/'; base.search = ''; base.hash = ''
  const current = new WebSocket(base)
  socket = current
  current.onopen = () => {
    if (socket === current) current.send(JSON.stringify({ type: 'authenticate', token }))
  }
  current.onmessage = event => {
    if (socket !== current) return
    let message: Message
    try { message = JSON.parse(event.data) as Message } catch { return }
    if (typeof message.type !== 'string') return
    if (message.type === 'connection.authenticated') {
      authenticated = true; retry = 0; refreshAttempted = false; syncTopics()
    }
    publish(message)
  }
  current.onerror = () => { if (socket === current) publish({ type: 'connection.error' }) }
  current.onclose = event => {
    if (socket !== current) return
    socket = null; authenticated = false; subscribed.clear(); notificationsSubscribed = false
    publish({ type: 'connection.closed' })
    if (!listeners.size) return
    if (event.code === 4403) { denied = true; return }
    if (event.code === 4401) {
      if (refreshAttempted) { denied = true; return }
      refreshAttempted = true; refreshing = true
      const started = epoch
      void refreshAccessToken().then(token => {
        if (started !== epoch) return
        refreshing = false
        if (token) scheduleReconnect()
        else if (sessionStorage.getItem('foodrush.access')) {
          // Refresh can fail during an outage while the session is still valid.
          refreshAttempted = false; scheduleReconnect()
        } else { denied = true; publish({ type: 'connection.error', detail: 'Sign in again to restore live updates.' }) }
      }).catch(() => { if (started === epoch) { refreshing = false; refreshAttempted = false; scheduleReconnect() } })
      return
    }
    scheduleReconnect()
  }
}
export function registerRealtime(topic: Listener) {
  const id = ++nextId
  listeners.set(id, topic)
  if (idleTimer !== undefined) { clearTimeout(idleTimer); idleTimer = undefined }
  ensureSocket()
  if (authenticated) { syncTopics(); topic.callback({ type: 'connection.authenticated' }) }
  return () => {
    listeners.delete(id)
    syncTopics()
    if (!listeners.size) {
      cancelRetry()
      // Allow StrictMode replay / route transitions to reuse the same socket.
      idleTimer = setTimeout(() => { idleTimer = undefined; if (!listeners.size) { stop(); denied = false; refreshAttempted = false } }, 150)
    }
  }
}
window.addEventListener('foodrush-auth', () => {
  stop(); denied = false; refreshAttempted = false; retry = 0
  publish({ type: 'connection.closed' }); ensureSocket()
})
export function useRealtime(orderId: number | null, notifications: boolean, onMessage: (message: Message) => void) {
  const [connected, setConnected] = useState(false)
  const callback = useRef(onMessage)
  useEffect(() => { callback.current = onMessage }, [onMessage])
  useEffect(() => registerRealtime({ orderId, notifications, callback: message => {
    if (message.type === 'connection.authenticated') setConnected(true)
    if (message.type === 'connection.closed' || message.type === 'connection.error') setConnected(false)
    callback.current(message)
  } }), [orderId, notifications])
  return connected
}
