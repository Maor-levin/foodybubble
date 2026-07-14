function ServingsControl({ baseServings = 4, multiplier, onChange }) {
  const servings = Math.max(1, Math.round(baseServings * multiplier))

  const setServings = (next) => {
    const safe = Math.max(1, next)
    onChange(safe / baseServings)
  }

  return (
    <div className="bg-white rounded-lg shadow-md px-4 py-3 flex flex-wrap items-center justify-between gap-3">
      <div>
        <p className="text-sm font-semibold text-gray-800">Servings</p>
        <p className="text-xs text-gray-500">Adjust quantities automatically</p>
      </div>
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={() => setServings(servings - 1)}
          disabled={servings <= 1}
          className="w-9 h-9 rounded-full border border-gray-300 text-lg font-bold text-gray-700
            hover:bg-gray-50 disabled:opacity-40 disabled:cursor-not-allowed"
          aria-label="Decrease servings"
        >
          −
        </button>
        <span className="min-w-[3rem] text-center text-lg font-semibold text-gray-900">
          {servings}
        </span>
        <button
          type="button"
          onClick={() => setServings(servings + 1)}
          className="w-9 h-9 rounded-full border border-gray-300 text-lg font-bold text-gray-700 hover:bg-gray-50"
          aria-label="Increase servings"
        >
          +
        </button>
        {multiplier !== 1 && (
          <button
            type="button"
            onClick={() => onChange(1)}
            className="text-xs text-orange-600 hover:text-orange-700 font-medium ml-1"
          >
            Reset
          </button>
        )}
      </div>
    </div>
  )
}

export default ServingsControl
