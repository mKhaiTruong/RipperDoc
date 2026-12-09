import { Suspense, useState } from 'react'
import { Link, useParams } from 'react-router'
import ModelCredit from '../components/ModelCredit'
import NotFound from '../components/NotFound'
import Tabs, { type TabItem } from '../components/Tabs'
import { findOrgan } from '../data/organs'
import { ORGAN_SCENES } from '../scenes/registry'

type TabId = 'view' | 'learn' | 'customize'

const TABS: TabItem<TabId>[] = [
  { id: 'view', label: 'Xem' },
  { id: 'learn', label: 'Học' },
  { id: 'customize', label: '🔒 Customize', disabled: true },
]

/** Show one organ: 3D viewer, learning placeholder, locked customize tab. */
function OrganPage() {
  const { id } = useParams()
  const [tab, setTab] = useState<TabId>('view')
  const organ = findOrgan(id)
  const Scene = organ ? ORGAN_SCENES[organ.id] : undefined

  if (!organ || !organ.available || !Scene) return <NotFound />

  return (
    <main className="page">
      <Link to="/" className="back-link">
        ← Gallery
      </Link>
      <section className="card organ-detail">
        <header>
          <h1 className="card__title">
            {organ.icon} {organ.name}
          </h1>
          <p className="card__subtitle">{organ.blurb}</p>
        </header>
        <Tabs items={TABS} active={tab} onChange={setTab} />
        {tab === 'view' && (
          <>
            <div className="viewer" aria-label={`Mô hình 3D ${organ.name}`}>
              <Suspense fallback={<p className="viewer__loading viewer__fallback">Đang tải mô hình…</p>}>
                <Scene />
              </Suspense>
            </div>
            {organ.credit && <ModelCredit credit={organ.credit} />}
          </>
        )}
        {tab === 'learn' && <p className="placeholder">📚 Nội dung học đang soạn.</p>}
      </section>
    </main>
  )
}

export default OrganPage
