import { useEffect, useRef } from 'react'

export function useLiveFeed(onEvent) {
  const wsRef = useRef(null)
  const timerRef = useRef(null)

  useEffect(() => {
    let closedByUnmount = false

    const connect = () => {
      const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws'
      const ws = new WebSocket(`${protocol}://${window.location.host}/api/ws/live-feed`)
      wsRef.current = ws

      ws.onopen = () => {
        ws.send('ping')
        timerRef.current = setInterval(() => {
          if (ws.readyState === WebSocket.OPEN) ws.send('ping')
        }, 15000)
      }

      ws.onmessage = (event) => {
        try {
          const payload = JSON.parse(event.data)
          onEvent?.(payload)
        } catch {
          onEvent?.({ event_type: 'info', message: event.data, payload: {} })
        }
      }

      ws.onclose = () => {
        if (timerRef.current) clearInterval(timerRef.current)
        if (!closedByUnmount) {
          setTimeout(connect, 1500)
        }
      }

      ws.onerror = () => {
        ws.close()
      }
    }

    connect()

    return () => {
      closedByUnmount = true
      if (timerRef.current) clearInterval(timerRef.current)
      wsRef.current?.close()
    }
  }, [onEvent])
}
