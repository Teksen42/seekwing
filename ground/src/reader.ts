import {
  addLines,
  parse,
  type Answer,
  type Find,
  type Flight,
  type Frame,
  type Person,
  type Run,
  type Seen,
  type Thing,
} from './flight'

export type Recording = {
  run: Run
  flight: Flight
  frames: Frame[]
  finds: Find[]
  answers: Answer[]
  seen: Seen[]
  persons: Person[]
  left: Thing[]
}

/** Reads the files of a run, and only the new lines the next time it is asked. */
export class Reader {
  private bytes = { flight: 0, frames: 0, finds: 0, answers: 0, seen: 0 }
  private asked = false // for the right answer
  private read: Omit<Recording, 'run'> = {
    flight: { moments: [], armed: null, lookingAgain: null, searchingAgain: null, landed: null, failed: null },
    frames: [],
    finds: [],
    answers: [],
    seen: [],
    persons: [],
    left: [],
  }

  constructor(
    private address: string,
    private get: (address: string) => Promise<Response> = (address) => fetch(address),
  ) {}

  /** Throws if anything goes wrong. Then nothing is counted as read, and the next question asks for all of it again. */
  async ask(): Promise<Recording> {
    const answer = await this.get(this.address)
    if (!answer.ok) throw new Error(`${answer.status}`)
    const run: Run = await answer.json()
    const files = ['flight', 'frames', 'finds', 'answers', 'seen'] as const
    const [flight, frames, finds, answers, seen] = await Promise.all(
      files.map(async (file) => {
        const lines = await this.get(`${this.address}/files/${file}.jsonl?from=${this.bytes[file]}`)
        if (!lines.ok) throw new Error(`${lines.status}`)
        return lines.arrayBuffer()
      }),
    )
    const text = (bytes: ArrayBuffer) => new TextDecoder().decode(bytes)
    const next = {
      flight: flight!.byteLength ? addLines(this.read.flight, parse(text(flight!))) : this.read.flight,
      frames: frames!.byteLength ? [...this.read.frames, ...parse<Frame>(text(frames!))] : this.read.frames,
      finds: finds!.byteLength ? [...this.read.finds, ...parse<Find>(text(finds!))] : this.read.finds,
      answers: answers!.byteLength ? [...this.read.answers, ...parse<Answer>(text(answers!))] : this.read.answers,
      seen: seen!.byteLength ? [...this.read.seen, ...parse<Seen>(text(seen!))] : this.read.seen,
      persons: this.read.persons,
      left: this.read.left,
    }
    // Where the people and the things they left really are. It is written before the drone takes off, and the page only
    // shows it when it is asked to.
    if (!this.asked) {
      const truth = await this.get(`${this.address}/files/truth.json`)
      if (truth.ok) {
        const { persons = [], left = [] } = await truth.json()
        next.persons = persons
        next.left = left
      }
      this.asked = truth.ok || run.closed
    }
    this.read = next
    this.bytes = {
      flight: this.bytes.flight + flight!.byteLength,
      frames: this.bytes.frames + frames!.byteLength,
      finds: this.bytes.finds + finds!.byteLength,
      answers: this.bytes.answers + answers!.byteLength,
      seen: this.bytes.seen + seen!.byteLength,
    }
    return { run, ...next }
  }
}
