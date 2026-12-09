import { Link } from 'react-router'

/**
 * Floating metal "X" button, fixed top-left (mirror of the Switcher): goes back to the gallery.
 * Same housing look as the Switcher; the X is CSS-drawn and hidden from screen readers.
 */
function BackButton() {
  return (
    <Link to="/" className="back-button" aria-label="Back to gallery" title="Back to gallery">
      <span className="back-button__x" aria-hidden="true" />
    </Link>
  )
}

export default BackButton
