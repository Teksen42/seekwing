// Where the flights are. The demo has no server that can answer questions, only files, so the two addresses that are also
// the name of a folder end in .json there. vision/flights/demo.py writes the files.
const demo = import.meta.env.MODE === 'demo'

export const RUNS = demo ? 'api/runs' : '/api/runs'
export const LIST = demo ? `${RUNS}.json` : RUNS
export const about = (address: string) => (demo ? `${address}/run.json` : address)
