import { useTheme } from '../theme/themeContext'

/** Lamp pull-cord switch, fixed top-right: light ↔ neon night. */
function ThemeToggle() {
  const { theme, toggle } = useTheme()
  const dark = theme === 'dark'

  return (
    <button type="button" className="theme-toggle" aria-pressed={dark} onClick={toggle}>
      <span aria-hidden="true">{dark ? '🌙' : '💡'}</span> {dark ? 'Bật đèn' : 'Tắt đèn'}
    </button>
  )
}

export default ThemeToggle
