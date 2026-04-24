/**
 * WebSocket client for real-time game communication.
 */

type MessageHandler = (data: any) => void

interface WSMessage {
  type: string
  data: any
}

class GameWebSocket {
  private ws: WebSocket | null = null
  private url: string
  private reconnectUrl: string | null = null
  private handlers: Map<string, Set<MessageHandler>> = new Map()
  private reconnectAttempts = 0
  private maxReconnectAttempts = 5
  private reconnectDelay = 1000
  private shouldReconnect = false

  constructor() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    this.url = `${protocol}//${window.location.host}`
  }

  /**
   * Connect to a room's WebSocket.
   */
  connect(roomId: number, token?: string): Promise<void> {
    const wsUrl = token
      ? `${this.url}/ws/rooms/${roomId}?token=${token}`
      : `${this.url}/ws/rooms/${roomId}`

    if (this.ws && this.reconnectUrl === wsUrl && this.ws.readyState === WebSocket.OPEN) {
      return Promise.resolve()
    }

    this.disconnect()
    this.reconnectUrl = wsUrl
    this.shouldReconnect = true
    this.reconnectAttempts = 0

    return new Promise((resolve, reject) => {
      this.openSocket(wsUrl, resolve, reject)
    })
  }

  /**
   * Connect to the user-level WebSocket for global notifications.
   */
  connectUser(token?: string): Promise<void> {
    if (!token) {
      return Promise.reject(new Error('Missing token'))
    }

    const wsUrl = `${this.url}/ws/user?token=${token}`

    if (this.ws && this.reconnectUrl === wsUrl && this.ws.readyState === WebSocket.OPEN) {
      return Promise.resolve()
    }

    this.disconnect()
    this.reconnectUrl = wsUrl
    this.shouldReconnect = true
    this.reconnectAttempts = 0

    return new Promise((resolve, reject) => {
      this.openSocket(wsUrl, resolve, reject)
    })
  }

  /**
   * Disconnect from the WebSocket.
   */
  disconnect(): void {
    this.shouldReconnect = false
    this.reconnectUrl = null
    if (this.ws) {
      this.ws.close()
      this.ws = null
    }
  }

  /**
   * Send a message to the server.
   */
  send(type: string, data: any): void {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({ type, data }))
    } else {
      console.warn('[WS] Cannot send - not connected')
    }
  }

  /**
   * Subscribe to a message type.
   */
  on(type: string, handler: MessageHandler): void {
    if (!this.handlers.has(type)) {
      this.handlers.set(type, new Set())
    }
    this.handlers.get(type)!.add(handler)
  }

  /**
   * Unsubscribe from a message type.
   */
  off(type: string, handler: MessageHandler): void {
    this.handlers.get(type)?.delete(handler)
  }

  /**
   * Dispatch message to appropriate handlers.
   */
  private dispatch(type: string, data: any): void {
    const handlers = this.handlers.get(type)
    if (handlers) {
      handlers.forEach((handler) => handler(data))
    }

    // Also call 'message' handlers for all messages
    const allHandlers = this.handlers.get('message')
    if (allHandlers) {
      allHandlers.forEach((handler) => handler({ type, data }))
    }
  }

  /**
   * Handle WebSocket close - attempt reconnect.
   */
  private handleClose(): void {
    if (this.shouldReconnect && this.reconnectAttempts < this.maxReconnectAttempts) {
      this.reconnectAttempts++
      console.log(`[WS] Reconnecting in ${this.reconnectDelay}ms (${this.reconnectAttempts}/${this.maxReconnectAttempts})`)
      setTimeout(() => {
        if (this.shouldReconnect && this.reconnectUrl) {
          this.openSocket(this.reconnectUrl)
        }
      }, this.reconnectDelay)
    }
  }

  private openSocket(wsUrl: string, resolve?: () => void, reject?: (reason?: any) => void): void {
    const socket = new WebSocket(wsUrl)
    this.ws = socket

    socket.onopen = () => {
      if (this.ws !== socket) return
      console.log('[WS] Connected', wsUrl)
      this.reconnectAttempts = 0
      resolve?.()
    }

    socket.onmessage = (event) => {
      if (this.ws !== socket) return
      try {
        const msg: WSMessage = JSON.parse(event.data)
        this.dispatch(msg.type, msg.data)
      } catch (e) {
        console.error('[WS] Failed to parse message:', e)
      }
    }

    socket.onerror = (error) => {
      if (this.ws !== socket) return
      console.error('[WS] Error:', error)
      reject?.(error)
    }

    socket.onclose = (event) => {
      if (this.ws !== socket) return
      console.log('[WS] Closed:', event.code, event.reason)
      this.ws = null
      this.handleClose()
    }
  }

  /**
   * Check if connected.
   */
  get isConnected(): boolean {
    return this.ws !== null && this.ws.readyState === WebSocket.OPEN
  }
}

// Export singleton instance
const ws = new GameWebSocket()
export default ws

// Export class for multiple connections (e.g., multiple rooms)
export { GameWebSocket }
