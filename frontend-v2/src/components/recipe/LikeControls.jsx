import { useState, useEffect } from 'react'
import { likeAPI } from '../../utils/api'
import { useAuth } from '../../contexts/AuthContext'

function LikeControls({
  recipeId,
  variant,
  likesCount = 0,
  likedByMe = false,
  onAuthRequired,
  onVariantUpdated,
  onRecipeLikeChange,
}) {
  const { isAuthenticated } = useAuth()
  const [loading, setLoading] = useState(false)
  const [showDislikeForm, setShowDislikeForm] = useState(false)
  const [dislikeReason, setDislikeReason] = useState('')
  const [error, setError] = useState('')
  const [localLikes, setLocalLikes] = useState(likesCount)
  const [localLiked, setLocalLiked] = useState(likedByMe)
  const [localDislikes, setLocalDislikes] = useState(variant?.dislikes_count || 0)
  const [localDisliked, setLocalDisliked] = useState(variant?.disliked_by_me || false)

  const isVariant = !!variant?.id

  useEffect(() => {
    setLocalLikes(likesCount)
    setLocalLiked(likedByMe)
    setLocalDislikes(variant?.dislikes_count || 0)
    setLocalDisliked(variant?.disliked_by_me || false)
  }, [likesCount, likedByMe, variant?.id, variant?.likes_count, variant?.dislikes_count, variant?.liked_by_me, variant?.disliked_by_me])

  const handleLike = async () => {
    if (!isAuthenticated) {
      onAuthRequired?.()
      return
    }
    setLoading(true)
    setError('')
    try {
      if (isVariant) {
        if (localLiked) {
          const res = await likeAPI.unlikeVariant(variant.id)
          setLocalLikes(res.data.likes_count)
          setLocalLiked(false)
          setLocalDislikes(res.data.dislikes_count)
          setLocalDisliked(res.data.disliked_by_me)
        } else {
          const res = await likeAPI.likeVariant(variant.id)
          setLocalLikes(res.data.likes_count)
          setLocalLiked(true)
          setLocalDislikes(res.data.dislikes_count)
          setLocalDisliked(false)
        }
      } else {
        if (localLiked) {
          const res = await likeAPI.unlikeRecipe(recipeId)
          setLocalLikes(res.data.likes_count)
          setLocalLiked(false)
          onRecipeLikeChange?.(res.data)
        } else {
          const res = await likeAPI.likeRecipe(recipeId)
          setLocalLikes(res.data.likes_count)
          setLocalLiked(true)
          onRecipeLikeChange?.(res.data)
        }
      }
    } catch (err) {
      if (err.response?.status === 401) {
        onAuthRequired()
      } else {
        setError('Could not update like')
      }
    } finally {
      setLoading(false)
    }
  }

  const handleDislikeSubmit = async (e) => {
    e.preventDefault()
    if (!isAuthenticated) {
      onAuthRequired?.()
      return
    }
    if (!dislikeReason.trim() || dislikeReason.trim().length < 3) {
      setError('Please describe the issue (at least 3 characters)')
      return
    }
    setLoading(true)
    setError('')
    try {
      const res = await likeAPI.dislikeVariant(variant.id, dislikeReason.trim())
      if (res.data.regenerated && res.data.variant) {
        onVariantUpdated?.(res.data.variant)
        setLocalLikes(0)
        setLocalLiked(false)
        setLocalDislikes(0)
        setLocalDisliked(false)
        setShowDislikeForm(false)
        setDislikeReason('')
        setError('')
        // Brief notice via error slot styled differently
        setError('Variant was updated based on feedback.')
      } else {
        setLocalLikes(res.data.likes_count)
        setLocalLiked(false)
        setLocalDislikes(res.data.dislikes_count)
        setLocalDisliked(true)
        setShowDislikeForm(false)
        setDislikeReason('')
      }
    } catch (err) {
      if (err.response?.status === 401) {
        onAuthRequired()
      } else {
        setError(err.response?.data?.detail || 'Could not submit dislike')
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex flex-col items-end gap-2">
      <div className="flex items-center gap-2">
        <button
          type="button"
          onClick={handleLike}
          disabled={loading}
          className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border text-sm font-medium transition
            ${localLiked
              ? 'bg-rose-50 border-rose-300 text-rose-700'
              : 'bg-white border-gray-300 text-gray-700 hover:border-rose-300'
            }
            disabled:opacity-50`}
          aria-label={localLiked ? 'Unlike' : 'Like'}
        >
          <span>{localLiked ? '♥' : '♡'}</span>
          <span>{localLikes}</span>
        </button>

        {isVariant && (
          <button
            type="button"
            onClick={() => {
              setShowDislikeForm((v) => !v)
              setError('')
            }}
            disabled={loading}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border text-sm font-medium transition
              ${localDisliked
                ? 'bg-gray-800 border-gray-800 text-white'
                : 'bg-white border-gray-300 text-gray-700 hover:border-gray-500'
              }
              disabled:opacity-50`}
            aria-label="Dislike variant"
            title="Report an issue with this AI variant"
          >
            <span>👎</span>
            <span>{localDislikes}</span>
          </button>
        )}
      </div>

      {showDislikeForm && isVariant && (
        <form onSubmit={handleDislikeSubmit} className="w-64 sm:w-72 bg-white border border-gray-200 rounded-xl p-3 shadow-lg">
          <p className="text-xs font-semibold text-gray-800 mb-2">What was wrong with this variant?</p>
          <textarea
            value={dislikeReason}
            onChange={(e) => setDislikeReason(e.target.value)}
            rows={3}
            maxLength={1000}
            placeholder="e.g. Substitution tastes off, wrong cooking time…"
            className="w-full text-sm border border-gray-300 rounded-lg px-2 py-1.5 focus:outline-none focus:ring-2 focus:ring-purple-300"
          />
          <div className="flex justify-end gap-2 mt-2">
            <button
              type="button"
              onClick={() => setShowDislikeForm(false)}
              className="text-xs px-2 py-1 text-gray-600 hover:text-gray-800"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading}
              className="text-xs px-3 py-1.5 bg-gray-800 text-white rounded-lg hover:bg-gray-900 disabled:opacity-50"
            >
              Submit
            </button>
          </div>
        </form>
      )}

      {error && (
        <p className={`text-xs max-w-xs text-right ${error.includes('updated') ? 'text-purple-700' : 'text-red-600'}`}>
          {error}
        </p>
      )}
    </div>
  )
}

export default LikeControls
