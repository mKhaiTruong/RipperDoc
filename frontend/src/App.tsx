import { BrowserRouter, Route, Routes } from 'react-router'
import NotFound from './components/NotFound'
import ThemeProvider from './components/ThemeProvider'
import Switcher from './components/Switcher'
import GalleryPage from './pages/GalleryPage'
import OrganPage from './pages/OrganPage'

/** Define the app routes: gallery, organ detail, not found. */
function App() {
  return (
    <ThemeProvider>
      <Switcher />
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<GalleryPage />} />
          <Route path="/organs/:id" element={<OrganPage />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </BrowserRouter>
    </ThemeProvider>
  )
}

export default App
