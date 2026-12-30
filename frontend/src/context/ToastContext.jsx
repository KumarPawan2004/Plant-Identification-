import { createContext, useCallback, useContext, useState } from 'react'
import { AlertCircle, CheckCircle2, Info, X } from 'lucide-react'

const ToastContext = createContext(null)

let nextToastId = 1

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([])

  const removeToast = useCallback((id) => {
    setToasts((prev) => prev.filter((toast) => toast.id !== id))
  }, [])

  const addToast = useCallback(
    ({ title, message, type = 'info', duration = 4000 }) => {
      const id = nextToastId++
      setToasts((prev) => [...prev.slice(-3), { id, title, message, type }])
      if (duration > 0) {
        setTimeout(() => {
          removeToast(id)
        }, duration)
      }
      return id
    },
    [removeToast]
  )

  return (
    <ToastContext.Provider value={{ addToast, removeToast }}>
      {children}
      <div
        aria-live="polite"
        aria-label="Notifications"
        className="pointer-events-none fixed right-4 bottom-4 z-50 flex w-full max-w-sm flex-col gap-2.5 px-4 sm:px-0"
      >
        {toasts.map((toast) => {
          const Icon =
            toast.type === 'success'
              ? CheckCircle2
              : toast.type === 'error'
                ? AlertCircle
                : Info

          const palette =
            toast.type === 'success'
              ? 'border-emerald-200 bg-white text-ink-900 dark:border-emerald-800 dark:bg-[#0c1f15] dark:text-[#eef6f0]'
              : toast.type === 'error'
                ? 'border-rose-200 bg-white text-ink-900 dark:border-rose-900 dark:bg-[#1f0f12] dark:text-[#fde8ea]'
                : 'border-[#e2e8de] bg-white text-ink-900 dark:border-[#1c3a29] dark:bg-[#0c1f15] dark:text-[#eef6f0]'

          const iconColor =
            toast.type === 'success'
              ? 'text-emerald-600 dark:text-emerald-400'
              : toast.type === 'error'
                ? 'text-rose-600 dark:text-rose-400'
                : 'text-forest-800 dark:text-emerald-400'

          return (
            <div
              key={toast.id}
              role="status"
              className={`pointer-events-auto flex items-start gap-3 rounded-xl border p-3.5 shadow-lg transition-all ${palette}`}
            >
              <Icon className={`mt-0.5 h-5 w-5 shrink-0 ${iconColor}`} />
              <div className="min-w-0 flex-1 text-sm">
                {toast.title && (
                  <p className="font-semibold leading-snug">{toast.title}</p>
                )}
                {toast.message && (
                  <p className="mt-0.5 text-xs text-slate-500 dark:text-[#94a99c]">
                    {toast.message}
                  </p>
                )}
              </div>
              <button
                type="button"
                onClick={() => removeToast(toast.id)}
                aria-label="Dismiss notification"
                className="rounded-md p-1 text-slate-400 transition-colors hover:bg-black/5 hover:text-ink-900 dark:hover:bg-white/10 dark:hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          )
        })}
      </div>
    </ToastContext.Provider>
  )
}

export function useToast() {
  const ctx = useContext(ToastContext)
  if (!ctx) {
    throw new Error('useToast must be used within a ToastProvider')
  }
  return ctx
}
