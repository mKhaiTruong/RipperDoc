import OrganCard from '../components/OrganCard'
import { ORGANS } from '../data/organs'

/** Show the grid of organs (no 3D here, so three.js is never loaded). */
function GalleryPage() {
  return (
    <main className="page">
      <header className="page__header">
        <h1 className="page__title">RipperDoc</h1>
      </header>
      <ul className="organ-grid">
        {ORGANS.map((organ) => (
          <li key={organ.id}>
            <OrganCard organ={organ} />
          </li>
        ))}
      </ul>
    </main>
  )
}

export default GalleryPage
