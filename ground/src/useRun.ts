import { useEffect, useState } from 'react'
import { addLines, parse, type Find, type Flight, type Frame, type Person, type Run } from './flight'

export type Recording = { run: Run; flight: Flight; frames: Frame[]; finds: Find[]; persons: Person[] }

const PAUSE = 1000 // milliseconds between two questions to the server

/** Reads a run, and keeps asking for new lines for as long as it flies. */
export function useRun(name: string | null): Recording | null {
  const [recording, setRecording] = useState<Recording | null>(null)

  useEffect(() => {
    setRecording(null)
    if (!name) return
    let stopped = false
    let timer = 0
    const address = `/api/runs/${name}`
    const read = { flight: 0, frames: 0, finds: 0 } // bytes
    let now: Recording = {
      run: null!, flight: { moments: [], armed: null, landed: null }, frames: [], finds: [], persons: [],
    }

    async function newLines(file: keyof typeof read): Promise<string> {
      const answer = await fetch(`${address}/files/${file}.jsonl?from=${read[file]}`)
      const bytes = await answer.arrayBuffer()
      read[file] += bytes.byteLength
      return new TextDecoder().decode(bytes)
    }

    async function ask() {
      try {
        const run: Run = await (await fetch(address)).json()
        const [flight, frames, finds] = await Promise.all([newLines('flight'), newLines('frames'), newLines('finds')])
        if (stopped) return
        now = {
          ...now,
          run,
          flight: flight ? addLines(now.flight, parse(flight)) : now.flight,
          frames: frames ? [...now.frames, ...parse<Frame>(frames)] : now.frames,
          finds: finds ? [...now.finds, ...parse<Find>(finds)] : now.finds,
        }
        // The right answer is not shown before the flight is over.
        if (!run.flying && now.persons.length === 0) {
          const truth = await (await fetch(`${address}/files/truth.json`)).json()
          now.persons = truth.persons ?? []
        }
        if (stopped) return
        setRecording(now)
        if (run.flying) timer = window.setTimeout(ask, PAUSE)
      } catch {
        if (!stopped) timer = window.setTimeout(ask, PAUSE) // the server was restarted
      }
    }

    void ask()
    return () => {
      stopped = true
      clearTimeout(timer)
    }
  }, [name])

  return recording
}
