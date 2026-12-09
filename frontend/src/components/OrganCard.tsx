import { Link } from 'react-router'
import type { Organ } from '../data/organs'

interface OrganCardProps {
  organ: Organ
}

/** Render one gallery card; available organs link to their detail page. */
function OrganCard({ organ }: OrganCardProps) {
  const body = (
    <>
      <span className="organ-card__icon" aria-hidden="true">
        {organ.icon}
      </span>
      <h2 className="organ-card__name">{organ.name}</h2>
      <p className="organ-card__blurb">{organ.blurb}</p>
      {!organ.available && <span className="badge">🔒 Sắp có</span>}
    </>
  )

  if (!organ.available) {
    return (
      <div className="card organ-card organ-card--locked" aria-disabled="true">
        {body}
      </div>
    )
  }

  return (
    <Link to={`/organs/${organ.id}`} className="card organ-card organ-card--link">
      {body}
    </Link>
  )
}

export default OrganCard
