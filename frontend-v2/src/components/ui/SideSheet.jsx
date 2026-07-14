import { useEffect } from 'react'

/**
 * Responsive sheet: bottom sheet on mobile, side drawer on lg+.
 */
function SideSheet({ isOpen, onClose, title, side = 'left', children }) {
  useEffect(() => {
    if (!isOpen) return

    const onKeyDown = (e) => {
      if (e.key === 'Escape') onClose()
    }
    document.addEventListener('keydown', onKeyDown)
    document.body.style.overflow = 'hidden'
    return () => {
      document.removeEventListener('keydown', onKeyDown)
      document.body.style.overflow = ''
    }
  }, [isOpen, onClose])

  if (!isOpen) return null

  const sideClasses =
    side === 'right'
      ? 'lg:right-0 lg:left-auto lg:border-l'
      : 'lg:left-0 lg:right-auto lg:border-r'

  return (
    <div className="fixed inset-0 z-[60]" role="dialog" aria-modal="true" aria-label={title}>
      <button
        type="button"
        className="absolute inset-0 bg-black/40"
        onClick={onClose}
        aria-label="Close panel"
      />

      <div
        className={`
          absolute bg-white shadow-2xl flex flex-col
          bottom-0 left-0 right-0 max-h-[85vh] rounded-t-2xl
          lg:top-0 lg:bottom-0 lg:max-h-none lg:w-[380px] lg:rounded-none lg:border-gray-200
          ${sideClasses}
          animate-sheet-in
        `}
      >
        <div className="flex items-center justify-between px-4 py-3 border-b border-gray-100 shrink-0">
          <h2 className="text-lg font-semibold text-gray-900">{title}</h2>
          <button
            type="button"
            onClick={onClose}
            className="w-9 h-9 rounded-full hover:bg-gray-100 text-gray-500 hover:text-gray-800 text-xl leading-none"
            aria-label="Close"
          >
            ×
          </button>
        </div>
        <div className="flex-1 overflow-y-auto overscroll-contain p-4">{children}</div>
      </div>
    </div>
  )
}

export default SideSheet
