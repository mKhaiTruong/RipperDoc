import { useCallback, useState } from 'react'
import { ORGANS } from '../data/organs'
import { THEMES } from '../theme/themeContext'
import CaptureScene from './CaptureScene'

/** Every available organ x every theme, captured one at a time (only one canvas alive). */
const JOBS = ORGANS.flatMap((organ) =>
  organ.available && organ.modelUrl
    ? THEMES.map((theme) => ({ organ: { ...organ, modelUrl: organ.modelUrl ?? '' }, theme, name: `${organ.id}-${theme}.webp` }))
    : [],
)

/** POST one snapshot to the dev-only save endpoint (vite.config.ts); returns an error text or null. */
async function saveThumb(name: string, dataUrl: string): Promise<string | null> {
  try {
    const res = await fetch('/__thumbs/save', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, dataUrl }),
    })
    return res.ok ? null : await res.text()
  } catch (err) {
    return (err as Error).message
  }
}

/**
 * DEV ONLY page (/dev/thumbs): render each organ x theme, snapshot it, save to public/thumbs/.
 * Needs a browser that encodes WebP from canvas (Chrome / Edge / Firefox; not Safari).
 */
function ThumbCapture() {
  const [index, setIndex] = useState(-1) // -1 = idle
  const [results, setResults] = useState<Record<string, string>>({}) // name -> 'ok' or error text
  const job = index >= 0 && index < JOBS.length ? JOBS[index] : undefined

  const handleShot = useCallback(
    async (dataUrl: string) => {
      if (!job) return
      const error = await saveThumb(job.name, dataUrl)
      setResults((r) => ({ ...r, [job.name]: error ?? 'ok' }))
      setIndex((i) => i + 1)
    },
    [job],
  )

  const start = () => {
    setResults({})
    setIndex(0)
  }

  return (
    <main style={{ padding: 32, display: 'flex', flexDirection: 'column', gap: 16, alignItems: 'flex-start' }}>
      <h1 style={{ margin: 0 }}>Thumbnail capture (dev)</h1>
      <p style={{ margin: 0 }}>
        {JOBS.length} files → <code>frontend/public/thumbs/</code>. Keep this tab visible until it finishes.
      </p>
      <button type="button" onClick={start} disabled={!!job}>
        {job ? `Capturing ${index + 1} / ${JOBS.length}…` : 'Capture all'}
      </button>
      <ul style={{ margin: 0, paddingLeft: 20 }}>
        {JOBS.map((j) => {
          const r = results[j.name]
          return (
            <li key={j.name}>
              {r === undefined ? '⏳' : r === 'ok' ? '✅' : '❌'} {j.name}
              {r && r !== 'ok' ? ` (${r})` : ''}
            </li>
          )
        })}
      </ul>
      {job && <CaptureScene key={job.name} organ={job.organ} theme={job.theme} onShot={handleShot} />}
    </main>
  )
}

export default ThumbCapture
