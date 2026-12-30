import { useEffect, useState } from 'react'
import { useLocation } from 'react-router-dom'
import { ArrowUp } from 'lucide-react'

export default function ScrollToTop() {
  const { pathname } = useLocation()
  const [visible, setVisible] = useState(false)

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'auto' })
  }, [pathname])

  useEffect(() => {
    const onScroll = () => {
      setVisible(window.scrollY > 360)
    }
    window.addEventListener('scroll', onScroll, { passive: true })
    return () => window.removeEventListener('scroll', onScroll)
  }, [])

  if (!visible) return null

  return (
    <button
      type="button"
      onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}
      aria-label="Scroll to top"
      className="fixed bottom-5 left-5 z-40 inline-flex h-10 w-10 items-center justify-center rounded-full border border-[#d4dfd0] bg-white/95 text-[#166534] shadow-md backdrop-blur-xs transition-transform hover:-translate-y-0.5 hover:bg-[#f1f5ed] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#16A34A] dark:border-[#1c3a29] dark:bg-[#0c1f15]/95 dark:text-[#4ade80] dark:hover:bg-[#11291c] cursor-pointer"
    >
      <ArrowUp className="h-4 w-4" />
    </button>
  )
}
