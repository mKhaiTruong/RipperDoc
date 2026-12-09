import { lazy, Suspense } from 'react'
import { Link, useParams } from 'react-router'
import ModelCredit from '../components/ModelCredit'
import NotFound from '../components/NotFound'
import { findOrgan } from '../data/organs'

/** Lazy so three.js is only downloaded on organ pages, never in the gallery. */
const OrganScene = lazy(() => import('../scenes/OrganScene'))

/** Show one organ: 3D viewer with hover regions, credit, locked customize button. */
function OrganPage() {
  const { id } = useParams()
  const organ = findOrgan(id)
  const modelUrl = organ?.modelUrl

  if (!organ || !organ.available || !modelUrl) return <NotFound />

  return (
    <main className="page">
      <Link to="/" className="back-link">
        ← Gallery
      </Link>
      <section className="card organ-detail">
        <header className="organ-detail__header">
          <div>
            <h1 className="card__title">
              {organ.icon} {organ.name}
            </h1>
            <p className="card__subtitle">{organ.blurb}</p>
          </div>
          <button type="button" className="locked-pill" disabled>
            🔒 Customize (sắp có)
          </button>
        </header>
        <div className="viewer" aria-label={`Mô hình 3D ${organ.name}`}>
          <Suspense fallback={<p className="viewer__loading viewer__fallback">Đang tải mô hình…</p>}>
            <OrganScene key={organ.id} organ={{ ...organ, modelUrl }} />
          </Suspense>
        </div>
        <p className="viewer__hint">Rê chuột (hoặc chạm) lên mô hình để xem tên từng vùng.</p>
        {organ.credit && <ModelCredit credit={organ.credit} />}
      </section>
    </main>
  )
}

export default OrganPage
