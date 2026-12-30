import { Link } from 'react-router-dom'

const VARIANTS = {
  primary:
    'bg-[#166534] text-white hover:bg-[#052E16] dark:bg-[#16A34A] dark:text-[#052E16] dark:hover:bg-[#22c55e] shadow-sm',
  secondary:
    'border border-[#d4dfd0] bg-white text-[#172B20] hover:bg-[#f1f5ed] dark:border-[#1c3a29] dark:bg-[#0c1f15] dark:text-[#eef6f0] dark:hover:bg-[#11291c]',
  ghost:
    'text-[#172B20] hover:bg-[#dcfce7]/60 dark:text-[#eef6f0] dark:hover:bg-[#11291c]',
  danger:
    'border border-rose-200 bg-rose-50 text-rose-800 hover:bg-rose-100 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-200 dark:hover:bg-rose-950/70',
}

const SIZES = {
  sm: 'px-3 py-1.5 text-xs gap-1.5 rounded-lg',
  md: 'px-4 py-2.5 text-sm gap-2 rounded-xl',
  lg: 'px-6 py-3 text-base gap-2.5 rounded-xl',
}

export default function Button({
  children,
  variant = 'primary',
  size = 'md',
  to,
  href,
  className = '',
  disabled = false,
  type = 'button',
  ...props
}) {
  const baseClasses =
    'inline-flex items-center justify-center font-medium transition-all duration-150 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#16A34A] disabled:pointer-events-none disabled:opacity-50 cursor-pointer'
  const composed = `${baseClasses} ${VARIANTS[variant] || VARIANTS.primary} ${SIZES[size] || SIZES.md} ${className}`

  if (to) {
    return (
      <Link to={to} className={composed} {...props}>
        {children}
      </Link>
    )
  }

  if (href) {
    return (
      <a href={href} className={composed} {...props}>
        {children}
      </a>
    )
  }

  return (
    <button type={type} disabled={disabled} className={composed} {...props}>
      {children}
    </button>
  )
}
