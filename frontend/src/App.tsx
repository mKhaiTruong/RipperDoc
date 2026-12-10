import { lazy, Suspense } from 'react'
import { BrowserRouter, Route, Routes } from 'react-router'
import NotFound from './components/NotFound'
import ThemeProvider from './components/ThemeProvider'
import Switcher from './components/Switcher'
import GalleryPage from './pages/GalleryPage'
import OrganPage from './pages/OrganPage'

/** Dev-only thumbnail capture page; `import.meta.env.DEV` is false in builds, so it is not bundled. */
const ThumbCapture = import.meta.env.DEV ? lazy(() => import('./dev/ThumbCapture')) : null

/** Define the app routes: gallery, organ detail, not found (+ /dev/thumbs in dev). */
function App() {
  return (
    <ThemeProvider>
      <Switcher />
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<GalleryPage />} />
          <Route path="/organs/:id" element={<OrganPage />} />
          {ThumbCapture && (
            <Route
              path="/dev/thumbs"
              element={
                <Suspense fallback={null}>
                  <ThumbCapture />
                </Suspense>
              }
            />
          )}
          <Route path="*" element={<NotFound />} />
        </Routes>
      </BrowserRouter>
    </ThemeProvider>
  )
}

export default App
