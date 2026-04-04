import type { CSSProperties } from 'react'
import { useAutoFollowLog } from './useAutoFollowLog.ts'
import { useLogStream } from './useLogStream.ts'

const styles = {
  shell: {
    minHeight: '100vh',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 'clamp(16px, 4vw, 32px)',
    boxSizing: 'border-box',
  },
  card: {
    width: 'min(42rem, 100%)',
    height: '50vh',
    maxHeight: '50vh',
    display: 'flex',
    flexDirection: 'column',
    minHeight: 0,
    overflow: 'hidden',
    boxSizing: 'border-box',
    border: '1px solid #d1d5db',
    borderRadius: 10,
    background: '#fafafa',
    boxShadow: '0 1px 3px rgb(0 0 0 / 0.08)',
  },
  header: {
    flexShrink: 0,
    padding: '12px 14px',
    borderBottom: '1px solid #e5e7eb',
    background: '#fff',
  },
  title: {
    margin: 0,
    fontSize: '1.125rem',
    fontWeight: 600,
  },
  subtitle: {
    margin: '6px 0 0',
    fontSize: 13,
  },
  logPane: {
    flex: 1,
    minHeight: 0,
    overflow: 'auto',
    overflowAnchor: 'none',
    padding: '10px 12px',
    fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace',
    fontSize: 13,
    lineHeight: 1.45,
    color: '#111827',
  },
  content: {
    overflowAnchor: 'none',
  },
  line: {
    whiteSpace: 'pre-wrap',
    wordBreak: 'break-word',
    boxSizing: 'border-box',
  },
} satisfies Record<string, CSSProperties>

export function LogViewerComponent() {
  const { lines, status, wsUrl } = useLogStream()
  const { endRef, isAutoFollowEnabled, toggleAutoFollow } = useAutoFollowLog(
    lines.length,
  )

  return (
    <div style={styles.shell}>
      <div style={styles.card}>
        <header style={styles.header}>
          <h1 style={styles.title}>Live logs</h1>
          <p style={styles.subtitle}>
            {status} — <span title={wsUrl}>{wsUrl}</span>{' '}
            <button type="button" onClick={toggleAutoFollow} aria-pressed={isAutoFollowEnabled}>
              Auto-follow: {isAutoFollowEnabled ? 'On' : 'Off'}
            </button>
          </p>
        </header>
        <div role="log" aria-live="polite" style={styles.logPane}>
          <div style={styles.content}>
            {lines.map((line: string, index: number) => (
              <div key={index} style={styles.line}>
                {line}
              </div>
            ))}
            <div ref={endRef} />
          </div>
        </div>
      </div>
    </div>
  )
}
