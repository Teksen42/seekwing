import { expect, test } from 'vitest'
import { Reader } from './reader'

const Q = [1, 0, 0, 0]
const line = (value: object) => JSON.stringify(value) + '\n'

/** A server with these files. It answers like vision/flights/serve.py. */
function server(files: Record<string, string>, closed = false) {
  return async (address: string) => {
    const [path, query] = address.split('?from=')
    if (path === '/run') return Response.json({ name: 'run', flying: !closed, closed })
    const file = files[path!.split('/').at(-1)!]
    if (file === undefined) return path!.endsWith('.jsonl') ? new Response('') : new Response('', { status: 404 })
    return new Response(file.slice(+(query ?? 0)))
  }
}

test('the next question only brings the new lines', async () => {
  const files: Record<string, string> = { 'flight.jsonl': line({ time: 1, north: 0, east: 0, altitude: 9, q: Q }) }
  const reader = new Reader('/run', server(files))
  expect((await reader.ask()).flight.moments).toHaveLength(1)
  files['flight.jsonl'] += line({ time: 2, north: 4, east: 0, altitude: 9, q: Q })
  files['finds.jsonl'] = line({ time: 2, north: 4, east: 0 })
  files['answers.jsonl'] = line({ time: 2, find: 0, person: true })
  files['seen.jsonl'] = line({ time: 1, file: 'frames/000001.jpg', boxes: [[0.5, 0.25, 0.1, 0.1, 0.94]] })
  const recording = await reader.ask()
  expect(recording.flight.moments.map((moment) => moment.time)).toEqual([1, 2])
  expect(recording.finds).toHaveLength(1)
  expect((await reader.ask()).answers).toHaveLength(1)
  expect((await reader.ask()).seen[0]!.boxes).toEqual([[0.5, 0.25, 0.1, 0.1, 0.94]])
})

test('a question that fails loses nothing', async () => {
  const files = {
    'flight.jsonl': line({ time: 1, north: 0, east: 0, altitude: 9, q: Q }),
    'finds.jsonl': line({ time: 1 }),
  }
  const good = server(files)
  let broken = true
  const reader = new Reader('/run', async (address) => {
    if (broken && address.includes('finds')) throw new Error('the server was stopped')
    return good(address)
  })
  await expect(reader.ask()).rejects.toThrow()
  broken = false
  const recording = await reader.ask()
  expect([recording.flight.moments.length, recording.finds.length]).toEqual([1, 1])
})

test('where the person is can be read while the drone flies, and a run without that file still opens', async () => {
  const truth = (value: object) => ({ 'truth.json': JSON.stringify(value) })
  const files = truth({ persons: [{ north: 1, east: 2 }], left: [{ kind: 'bag', north: 3, east: 4 }] })
  for (const closed of [false, true]) {
    const recording = await new Reader('/run', server(files, closed)).ask()
    expect([recording.persons, recording.left]).toEqual([[{ north: 1, east: 2 }], [{ kind: 'bag', north: 3, east: 4 }]])
  }
  // The first flights had nothing left behind, and their file does not say so.
  expect((await new Reader('/run', server(truth({ persons: [] }), true)).ask()).left).toEqual([])
  const without = await new Reader('/run', server({}, true)).ask()
  expect([without.persons, without.left]).toEqual([[], []])
})
