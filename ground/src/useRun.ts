import { useEffect, useState } from 'react'
import { RUNS } from './address'
import { Reader, type Recording } from './reader'

/** Reads a run, and keeps asking for new lines until nothing more can come. */
export function useRun(name: string): { recording: Recording | null; trouble: boolean } {
  const [recording, setRecording] = useState<Recording | null>(null)
  const [trouble, setTrouble] = useState(false)

  useEffect(() => {
    let stopped = false
    let timer = 0
    const reader = new Reader(`${RUNS}/${name}`)

    async function ask() {
      let pause = 1000 // milliseconds
      try {
        const now = await reader.ask()
        if (stopped) return
        setRecording(now)
        setTrouble(false)
        if (now.run.closed) return
        if (!now.run.flying) pause = 5000 // before the start, or while the last pictures are searched
      } catch {
        if (stopped) return
        setTrouble(true)
      }
      timer = window.setTimeout(ask, pause)
    }

    void ask()
    return () => {
      stopped = true
      clearTimeout(timer)
    }
  }, [name])

  return { recording, trouble }
}
