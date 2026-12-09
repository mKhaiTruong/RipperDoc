import { useTheme, type Theme } from '../theme/themeContext'

/** One data card per theme, left to right (card colors live in tokens.css). */
const CARDS: { theme: Theme; name: string }[] = [
  { theme: 'light', name: 'Vàng hoàng gia' },
  { theme: 'vaporwave', name: 'Hoàng hôn' },
  { theme: 'dark', name: 'Đêm neon' },
  { theme: 'toxic', name: 'Độc tố neon' },
]

/**
 * Theme "Switcher", fixed top-right: a metal box with one card slot per theme.
 * The selected card slides down into its slot and the LED under it lights up.
 * No visible text: native radios (visually hidden) carry the names for screen readers,
 * voice control and keyboard (arrow keys); `title` gives mouse users a tooltip.
 */
function Switcher() {
  const { theme, setTheme } = useTheme()

  return (
    <fieldset className="switcher">
      <legend className="visually-hidden">Giao diện</legend>
      <div className="switcher__bays">
        {CARDS.map((c) => (
          <label key={c.theme} className={`switcher__bay switcher__bay--${c.theme}`} title={c.name}>
            <input
              type="radio"
              name="theme"
              className="switcher__input visually-hidden"
              value={c.theme}
              checked={theme === c.theme}
              onChange={() => setTheme(c.theme)}
            />
            <span className="visually-hidden">{c.name}</span>
            <span className="switcher__card" aria-hidden="true">
              <span className="switcher__face" />
            </span>
            <span className="switcher__slot" aria-hidden="true" />
            <span className="switcher__led" aria-hidden="true" />
          </label>
        ))}
      </div>
      <span className="switcher__housing" aria-hidden="true" />
    </fieldset>
  )
}

export default Switcher
