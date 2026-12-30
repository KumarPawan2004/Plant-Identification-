import { Suspense, lazy } from 'react'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { MotionConfig } from 'framer-motion'
import { ToastProvider } from './context/ToastContext'
import { useBackendHealth } from './hooks/useBackendHealth'
import Navbar from './components/layout/Navbar'
import Footer from './components/layout/Footer'
import Loader from './components/common/Loader'
import ScrollToTop from './components/common/ScrollToTop'

const Home = lazy(() => import('./pages/Home'))
const Identify = lazy(() => import('./pages/Identify'))
const Encyclopedia = lazy(() => import('./pages/Encyclopedia'))
const PlantDetails = lazy(() => import('./pages/PlantDetails'))
const ModelPerformance = lazy(() => import('./pages/ModelPerformance'))
const About = lazy(() => import('./pages/About'))
const NotFound = lazy(() => import('./pages/NotFound'))

function AppShell() {
  const health = useBackendHealth()

  return (
    <div className="flex min-h-screen flex-col bg-[#f8faf5] text-[#172B20] dark:bg-[#07140d] dark:text-[#eef6f0]">
      <Navbar health={health} />
      <main className="flex-1">
        <Suspense fallback={<Loader label="Loading page..." className="py-24" />}>
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/identify" element={<Identify />} />
            <Route path="/plants" element={<Encyclopedia />} />
            <Route path="/plants/:className" element={<PlantDetails />} />
            <Route path="/model-performance" element={<ModelPerformance />} />
            <Route path="/about" element={<About />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </Suspense>
      </main>
      <Footer />
      <ScrollToTop />
    </div>
  )
}

export default function App() {
  return (
    <MotionConfig reducedMotion="user">
      <ToastProvider>
        <BrowserRouter>
          <AppShell />
        </BrowserRouter>
      </ToastProvider>
    </MotionConfig>
  )
}
