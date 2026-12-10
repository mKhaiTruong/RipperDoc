import { useState } from 'react'
import { Link } from 'react-router'
import { thumbUrl, type Organ } from '../data/organs'
import { useTheme } from '../theme/themeContext'

/** Displayed thumbnail size in px (files are 512px, so it stays sharp on 2x screens). */
const THUMB_DISPLAY_PX = 160

interface OrganCardProps {
  organ: Organ
}

/** Render one gallery card; available organs show their thumbnail for the current theme and link to their page. */
function OrganCard({ organ }: OrganCardProps) {
  const { theme } = useTheme()
  const src = thumbUrl(organ.id, theme)
  // Remember which URL failed, so switching theme retries with the new thumbnail.
  const [failedSrc, setFailedSrc] = useState<string | null>(null)
  const showThumb = organ.available && failedSrc !== src

  const body = (
    <>
      {showThumb ? (
        <img
          className="organ-card__thumb"
          src={src}
          alt="" // the name is right below
          width={THUMB_DISPLAY_PX}
          height={THUMB_DISPLAY_PX}
          loading="lazy"
          decoding="async"
          onError={() => setFailedSrc(src)}
        />
      ) : (
        <span className="organ-card__icon" aria-hidden="true">
          {organ.icon}
        </span>
      )}
      <h2 className="organ-card__name">{organ.name}</h2>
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
