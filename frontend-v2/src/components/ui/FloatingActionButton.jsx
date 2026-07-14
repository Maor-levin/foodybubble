function FloatingActionButton({
  onClick,
  position = 'left',
  label,
  active = false,
  badge = false,
  children,
}) {
  const positionClasses =
    position === 'right'
      ? 'right-4'
      : 'left-4'

  return (
    <button
      type="button"
      onClick={onClick}
      aria-label={label}
      title={label}
      className={`
        fixed z-40 flex items-center gap-2
        top-[calc(4rem+0.75rem+env(safe-area-inset-top,0px))]
        ${positionClasses}
        px-3 py-2.5 rounded-full shadow-lg border
        transition-all duration-200 hover:scale-105 active:scale-95
        ${active
          ? 'bg-purple-600 text-white border-purple-700'
          : 'bg-white text-gray-800 border-gray-200 hover:border-purple-300'
        }
      `}
    >
      <span className="text-lg leading-none">{children}</span>
      <span className="text-xs font-semibold hidden sm:inline">{label}</span>
      {badge && (
        <span className="absolute -top-1 -right-1 w-3 h-3 bg-purple-500 rounded-full border-2 border-white" />
      )}
    </button>
  )
}

export default FloatingActionButton
