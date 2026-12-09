import { useEffect, useMemo, useState, type ReactNode } from 'react'
import { parseTheme, serializeTheme, ThemeContext, type Theme } from '../theme/themeContext'

/** Same key as every older format, so saved choices migrate in place. */
const STORAGE_KEY = 'ripperdoc-theme'

/** Read the saved theme; default is light (OS preference is ignored on purpose). */
function loadTheme(): Theme {
  try {
    return parseTheme(localStorage.getItem(STORAGE_KEY))
  } catch {
    return 'light'
  }
}

/** Provide the theme, apply it as `data-theme` on <html> and remember it. */
function ThemeProvider({ children }: { children: ReactNode }) {
  const [theme, setTheme] = useState<Theme>(loadTheme)

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    try {
      localStorage.setItem(STORAGE_KEY, serializeTheme(theme))
    } catch {
      // Storage blocked (private mode): the choice just isn't remembered.
    }
  }, [theme])

  const value = useMemo(() => ({ theme, setTheme }), [theme])

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>
}

export default ThemeProvider
