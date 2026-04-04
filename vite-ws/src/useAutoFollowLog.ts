import { useEffect, useRef, useState, type RefObject } from 'react'

type UseAutoFollowLogResult = {
  endRef: RefObject<HTMLDivElement | null>
  isAutoFollowEnabled: boolean
  toggleAutoFollow: () => void
}

export function useAutoFollowLog(lineCount: number): UseAutoFollowLogResult {
  const endRef = useRef<HTMLDivElement>(null)
  const [isAutoFollowEnabled, setIsAutoFollowEnabled] = useState(true)

  useEffect(() => {
    if (!isAutoFollowEnabled) return
    if (lineCount === 0) return
    if (!endRef.current) return

    endRef.current.scrollIntoView({ block: 'end' })
  }, [isAutoFollowEnabled, lineCount])

  return {
    endRef,
    isAutoFollowEnabled,
    toggleAutoFollow: () => setIsAutoFollowEnabled((value) => !value),
  }
}
