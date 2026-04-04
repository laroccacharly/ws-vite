import { useEffect, useState } from 'react'

export type LogViewerStatus = 'connecting' | 'open' | 'closed' | 'error'

const DEFAULT_WS_URL = 'ws://localhost:8000/logs'

type UseLogStreamResult = {
  lines: string[]
  status: LogViewerStatus
  wsUrl: string
}

export function useLogStream(): UseLogStreamResult {
  const wsUrl = import.meta.env.VITE_WS_URL ?? DEFAULT_WS_URL
  const [lines, setLines] = useState<string[]>([])
  const [status, setStatus] = useState<LogViewerStatus>('connecting')

  useEffect(() => {
    let isCurrentConnection = true
    const ws = new WebSocket(wsUrl)

    ws.onopen = () => {
      if (!isCurrentConnection) return

      setLines([])
      setStatus('open')
    }

    ws.onerror = () => {
      if (!isCurrentConnection) return

      setStatus('error')
    }

    ws.onclose = () => {
      if (!isCurrentConnection) return

      setStatus('closed')
    }

    ws.onmessage = (event: MessageEvent) => {
      if (!isCurrentConnection) return
      if (typeof event.data !== 'string') return

      setLines((previousLines) => [...previousLines, event.data])
    }

    return () => {
      isCurrentConnection = false
      ws.close()
    }
  }, [wsUrl])

  return {
    lines,
    status,
    wsUrl,
  }
}
