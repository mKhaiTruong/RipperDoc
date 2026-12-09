import { createContext, useContext } from 'react'

/** 'light' = default natural theme, 'dark' = neon city at night. */
export type Theme = 'light' | 'dark'

export interface ThemeContextValue {
  theme: Theme
  toggle: () => void
}

export const ThemeContext = createContext<ThemeContextValue>({ theme: 'light', toggle: () => {} })

/** Read the current theme and the toggle function. */
export function useTheme(): ThemeContextValue {
  return useContext(ThemeContext)
}
