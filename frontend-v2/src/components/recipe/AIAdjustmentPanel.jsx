import { useState } from 'react'
import LoadingSpinner from '../ui/LoadingSpinner'
import { recipeAPI } from '../../utils/api'
import { useAuth } from '../../contexts/AuthContext'
import { ADJUSTMENT_CATEGORIES, getAdjustmentLabel } from '../../utils/adjustments'

const LOADING_MESSAGES = [
  'Analyzing ingredients…',
  'Applying substitutions…',
  'Adjusting method & timing…',
]

function AIAdjustmentPanel({ recipeId, onVariantGenerated, onReset, hasActiveVariant, onAuthRequired }) {
  const { isAuthenticated } = useAuth()
  const [selectedAdjustments, setSelectedAdjustments] = useState([])
  const [openCategory, setOpenCategory] = useState(ADJUSTMENT_CATEGORIES[0].id)
  const [isGenerating, setIsGenerating] = useState(false)
  const [error, setError] = useState('')
  const [loadingMessageIndex, setLoadingMessageIndex] = useState(0)

  const toggleAdjustment = (value) => {
    if (isGenerating || hasActiveVariant) return
    setSelectedAdjustments((prev) =>
      prev.includes(value) ? prev.filter((a) => a !== value) : [...prev, value]
    )
    setError('')
  }

  const removeAdjustment = (value) => {
    if (isGenerating || hasActiveVariant) return
    setSelectedAdjustments((prev) => prev.filter((a) => a !== value))
  }

  const handleGenerate = async () => {
    if (!isAuthenticated) {
      onAuthRequired?.()
      return
    }
    if (selectedAdjustments.length === 0) {
      setError('Please select at least one adjustment')
      return
    }

    setIsGenerating(true)
    setError('')
    setLoadingMessageIndex(0)

    const messageInterval = setInterval(() => {
      setLoadingMessageIndex((i) => (i + 1) % LOADING_MESSAGES.length)
    }, 2200)

    try {
      const response = await recipeAPI.generateVariant(recipeId, selectedAdjustments)
      onVariantGenerated(response.data, selectedAdjustments)
      window.scrollTo({ top: 0, behavior: 'smooth' })
    } catch (err) {
      const detail = err.response?.data?.detail
      const message = typeof detail === 'string'
        ? detail
        : Array.isArray(detail)
          ? detail.map((d) => d.msg || JSON.stringify(d)).join(', ')
          : 'Failed to generate variant. Please try again.'
      setError(message)
    } finally {
      clearInterval(messageInterval)
      setIsGenerating(false)
    }
  }

  const handleReset = () => {
    setSelectedAdjustments([])
    setError('')
    onReset()
  }

  return (
    <div className="space-y-4">
      <p className="text-sm text-gray-600">
        Adapt this recipe for dietary needs, cooking methods, time, or style.
        Select one or more options, then generate.
        {!isAuthenticated && (
          <span className="block mt-1 text-purple-700 font-medium">Sign in to use AI Adjust.</span>
        )}
      </p>

      {error && (
        <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
          {error}
        </div>
      )}

      {selectedAdjustments.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {selectedAdjustments.map((value) => (
            <button
              key={value}
              type="button"
              onClick={() => removeAdjustment(value)}
              disabled={isGenerating || hasActiveVariant}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium
                bg-purple-100 text-purple-900 border border-purple-200
                hover:bg-purple-200 disabled:opacity-60 disabled:cursor-not-allowed"
            >
              {getAdjustmentLabel(value)}
              {!hasActiveVariant && !isGenerating && <span className="text-purple-500">×</span>}
            </button>
          ))}
        </div>
      )}

      <div className="space-y-2">
        {ADJUSTMENT_CATEGORIES.map((category) => {
          const isOpen = openCategory === category.id
          const selectedInCategory = category.options.filter((o) =>
            selectedAdjustments.includes(o.value)
          ).length

          return (
            <div
              key={category.id}
              className="border border-gray-200 rounded-xl overflow-hidden bg-white"
            >
              <button
                type="button"
                onClick={() => setOpenCategory(isOpen ? null : category.id)}
                className="w-full flex items-center justify-between px-3 py-2.5 text-left hover:bg-gray-50"
              >
                <span className="text-sm font-semibold text-gray-800">{category.label}</span>
                <span className="flex items-center gap-2">
                  {selectedInCategory > 0 && (
                    <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-purple-100 text-purple-800">
                      {selectedInCategory}
                    </span>
                  )}
                  <span className={`text-gray-400 transition-transform ${isOpen ? 'rotate-180' : ''}`}>
                    ▾
                  </span>
                </span>
              </button>

              {isOpen && (
                <div className="px-3 pb-3 grid grid-cols-2 gap-2">
                  {category.options.map((option) => {
                    const selected = selectedAdjustments.includes(option.value)
                    return (
                      <button
                        key={option.value}
                        type="button"
                        onClick={() => toggleAdjustment(option.value)}
                        disabled={isGenerating || hasActiveVariant}
                        className={`
                          px-2.5 py-2 rounded-lg border text-left text-xs font-medium transition-all
                          ${selected
                            ? 'border-purple-500 bg-purple-50 text-purple-900 ring-1 ring-purple-300'
                            : 'border-gray-200 bg-gray-50 text-gray-700 hover:border-purple-300 hover:bg-white'
                          }
                          ${(isGenerating || hasActiveVariant) ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}
                        `}
                      >
                        {option.label}
                      </button>
                    )
                  })}
                </div>
              )}
            </div>
          )
        })}
      </div>

      {hasActiveVariant ? (
        <button
          type="button"
          onClick={handleReset}
          className="w-full px-4 py-3 bg-gray-600 text-white rounded-xl hover:bg-gray-700 transition text-sm font-semibold"
        >
          Reset to original
        </button>
      ) : (
        <button
          type="button"
          onClick={handleGenerate}
          disabled={isGenerating || selectedAdjustments.length === 0}
          className="w-full px-4 py-3 bg-gradient-to-r from-purple-600 to-fuchsia-500 text-white rounded-xl
            hover:from-purple-700 hover:to-fuchsia-600 transition text-sm font-semibold
            disabled:opacity-50 disabled:cursor-not-allowed shadow-md"
        >
          {isGenerating ? LOADING_MESSAGES[loadingMessageIndex] : `Generate${selectedAdjustments.length ? ` (${selectedAdjustments.length})` : ''}`}
        </button>
      )}

      {isGenerating && (
        <div className="flex flex-col items-center gap-2 py-2">
          <LoadingSpinner />
          <p className="text-xs text-purple-700">{LOADING_MESSAGES[loadingMessageIndex]}</p>
        </div>
      )}
    </div>
  )
}

export default AIAdjustmentPanel
