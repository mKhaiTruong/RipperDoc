import { lazy, Suspense, useCallback, useState } from 'react'
import { useParams } from 'react-router'
import BackButton from '../components/BackButton'
import ModelCredit from '../components/ModelCredit'
import NotFound from '../components/NotFound'
import { findOrgan } from '../data/organs'
import type { RegionRule } from '../data/regions'

/** Lazy so three.js is only downloaded on organ pages, never in the gallery. */
const OrganScene = lazy(() => import('../scenes/OrganScene'))

/** Show one organ: 3D viewer with hover regions, region info column, credit, locked customize button. */
function OrganPage() {
  const { id } = useParams()
  const organ = findOrgan(id)
  const modelUrl = organ?.modelUrl

  // Last hovered region, tagged with its organ so it never leaks to another organ page ("sticky").
  const [hovered, setHovered] = useState<{ organId: string; rule: RegionRule } | null>(null)
  const onRegionHover = useCallback((rule: RegionRule) => setHovered({ organId: id ?? '', rule }), [id])

  if (!organ || !organ.available || !modelUrl) return <NotFound />
  const region = hovered?.organId === organ.id ? hovered.rule : null

  return (
    <main className="page page--organ">
      <BackButton />
      <div className="organ-layout">
        <section className="card organ-detail">
          <header className="organ-detail__header">
            <h1 className="card__title">
              {organ.icon} {organ.name}
            </h1>
            <button type="button" className="locked-pill" disabled>
              🔒 Customize (sắp có)
            </button>
          </header>
          <div className="viewer" aria-label={`3D model of ${organ.name}`}>
            <Suspense fallback={<p className="viewer__loading viewer__fallback">Đang tải mô hình…</p>}>
              <OrganScene key={organ.id} organ={{ ...organ, modelUrl }} onRegionHover={onRegionHover} />
            </Suspense>
          </div>
          {organ.credit && <ModelCredit credit={organ.credit} />}
        </section>
        <aside className="region-panel" aria-live="polite">
          {/* key re-mounts the content so each new region fades in */}
          <div className="region-panel__content" key={region?.id ?? 'intro'}>
            <h2 className="region-panel__name">{region ? region.name : organ.name}</h2>
            <p className="region-panel__text">{region ? region.info : 'Hover the model to explore its regions.'}</p>
          </div>
        </aside>
      </div>
    </main>
  )
}

export default OrganPage
