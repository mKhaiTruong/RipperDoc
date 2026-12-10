import { mkdir, writeFile } from 'node:fs/promises'
import type { IncomingMessage, ServerResponse } from 'node:http'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import react from '@vitejs/plugin-react'
import { defineConfig, type Plugin } from 'vite'

/* ---- Dev-only thumbnail saver (used once by the /dev/thumbs capture page) ---- */
/** Only names like "brain-toxic.webp": no dots, slashes or other characters, so no path tricks. */
const THUMB_NAME = /^[a-z-]+-(light|vaporwave|dark|toxic)\.webp$/
const DATA_URL_PREFIX = 'data:image/webp;base64,'
/** Max request body (base64 JSON); a 512px WebP is ~20-80 KB. */
const MAX_BODY_BYTES = 1_000_000
const THUMBS_DIR = fileURLToPath(new URL('./public/thumbs/', import.meta.url))

/** Read the request body as text, failing once it grows past the size cap. */
function readBody(req: IncomingMessage): Promise<string> {
  return new Promise((resolve, reject) => {
    let size = 0
    const chunks: Buffer[] = []
    req.on('data', (chunk: Buffer) => {
      size += chunk.length
      if (size > MAX_BODY_BYTES) {
        reject(new Error('body too large'))
        req.destroy()
        return
      }
      chunks.push(chunk)
    })
    req.on('end', () => resolve(Buffer.concat(chunks).toString('utf8')))
    req.on('error', reject)
  })
}

/** Validate a save request; return the file name + bytes, or an error message. */
function parseSave(body: string): { name: string; bytes: Buffer } | string {
  let data: unknown
  try {
    data = JSON.parse(body)
  } catch {
    return 'invalid JSON'
  }
  const { name, dataUrl } = (data ?? {}) as Record<string, unknown>
  if (typeof name !== 'string' || !THUMB_NAME.test(name)) return 'invalid name'
  if (typeof dataUrl !== 'string' || !dataUrl.startsWith(DATA_URL_PREFIX)) return 'not a WebP data URL'
  const bytes = Buffer.from(dataUrl.slice(DATA_URL_PREFIX.length), 'base64')
  // WebP magic bytes: "RIFF" .... "WEBP"
  if (bytes.toString('ascii', 0, 4) !== 'RIFF' || bytes.toString('ascii', 8, 12) !== 'WEBP') return 'not a WebP file'
  return { name, bytes }
}

/**
 * Serve POST /__thumbs/save {name, dataUrl} and write public/thumbs/<name>.
 * `apply: 'serve'`: exists only in `npm run dev`, never in a production build.
 */
function thumbSaver(): Plugin {
  return {
    name: 'ripperdoc-thumb-saver',
    apply: 'serve',
    configureServer(server) {
      server.middlewares.use('/__thumbs/save', (req: IncomingMessage, res: ServerResponse) => {
        const fail = (msg: string) => {
          res.statusCode = 400
          res.end(msg)
        }
        if (req.method !== 'POST') return fail('POST only')
        if (!req.headers['content-type']?.startsWith('application/json')) return fail('JSON only')
        // Same-origin only: another site open in the browser must not write files here.
        const origin = req.headers.origin
        if (origin && new URL(origin).host !== req.headers.host) return fail('cross-origin')

        readBody(req)
          .then(async (body) => {
            const parsed = parseSave(body)
            if (typeof parsed === 'string') return fail(parsed)
            await mkdir(THUMBS_DIR, { recursive: true })
            await writeFile(join(THUMBS_DIR, parsed.name), parsed.bytes)
            res.statusCode = 200
            res.end('saved')
          })
          .catch((err: Error) => fail(err.message))
      })
    },
  }
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), thumbSaver()],
})
