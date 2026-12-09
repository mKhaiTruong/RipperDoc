import BackButton from './BackButton'

/** Show a friendly "not found" message with the floating back-to-gallery button. */
function NotFound() {
  return (
    <main className="app">
      <BackButton />
      <section className="card not-found">
        <h1 className="card__title">Không tìm thấy</h1>
        <p className="card__subtitle">Bộ phận này chưa có trong phòng khám.</p>
      </section>
    </main>
  )
}

export default NotFound
