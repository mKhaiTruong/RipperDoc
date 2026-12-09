import { createContext, useContext } from 'react'

/** 'light' = royal gold, 'vaporwave' = pastel sunset, 'dark' = neon city at night, 'toxic' = neon toxic green. */
export type Theme = 'light' | 'vaporwave' | 'dark' | 'toxic'

/** All themes, in Switcher order (left to right). */
export const THEMES: readonly Theme[] = ['light', 'vaporwave', 'dark', 'toxic']

/** Check that a value is one of the theme names. */
export function isTheme(value: unknown): value is Theme {
  return THEMES.some((t) => t === value)
}

/**
 * Parse the saved theme, migrating older formats.
 *
 * Args:
 *     raw: localStorage value: a plain theme name, or the round-4 JSON
 *         `{"lampOn": bool, "sunset": bool}`.
 *
 * Returns:
 *     The theme; anything unknown or malformed gives 'light'.
 *     e.g. 'dark' → 'dark', '{"lampOn":false,"sunset":true}' → 'dark',
 *     '{"lampOn":true,"sunset":true}' → 'vaporwave'.
 */
export function parseTheme(raw: string | null): Theme {
  if (isTheme(raw)) return raw
  if (raw === null) return 'light'
  try {
    const data: unknown = JSON.parse(raw)
    if (typeof data === 'object' && data !== null) {
      const { lampOn, sunset } = data as Record<string, unknown>
      if (lampOn === false) return 'dark'
      if (lampOn === true) return sunset === true ? 'vaporwave' : 'light'
    }
  } catch {
    // Not JSON: fall through to the default.
  }
  return 'light'
}

/** Serialize the theme for localStorage (plain name, read back by parseTheme). */
export function serializeTheme(theme: Theme): string {
  return theme
}

export interface ThemeContextValue {
  theme: Theme
  setTheme: (theme: Theme) => void
}

export const ThemeContext = createContext<ThemeContextValue>({ theme: 'light', setTheme: () => {} })

/** Read the current theme and its setter. */
export function useTheme(): ThemeContextValue {
  return useContext(ThemeContext)
}
