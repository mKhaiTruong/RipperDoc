import { Link } from 'react-router'

/** Show a friendly "not found" message with a link back to the gallery. */
function NotFound() {
  return (
    <main className="app">
      <section className="card not-found">
        <h1 className="card__title">Không tìm thấy</h1>
        <p className="card__subtitle">Bộ phận này chưa có trong phòng khám.</p>
        <Link to="/" className="back-link">
          ← Về Gallery
        </Link>
      </section>
    </main>
  )
}

export default NotFound
