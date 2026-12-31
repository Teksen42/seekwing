import react from '@vitejs/plugin-react'
import { homedir } from 'node:os'
import { defineConfig } from 'vite'

// The built page goes beside the other build output, where vision/flights/serve.py looks for it.
export default defineConfig({
  plugins: [react()],
  build: { outDir: `${homedir()}/drone-build/ground`, emptyOutDir: true },
  server: { proxy: { '/api': 'http://localhost:8130' } },
})
