import { useState, useEffect, useCallback, useRef } from 'react'
import { useParams, useNavigate, useSearchParams } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { recipeAPI, favoriteAPI } from '../utils/api'
import CommentsSection from '../components/comments/CommentsSection'
import AuthModal from '../components/modals/AuthModal'
import NotesSection from '../components/NotesSection'
import RecipeBlockRenderer from '../components/recipe/RecipeBlockRenderer'
import RecipeHeader from '../components/recipe/RecipeHeader'
import AIAdjustmentPanel from '../components/recipe/AIAdjustmentPanel'
import ServingsControl from '../components/recipe/ServingsControl'
import SideSheet from '../components/ui/SideSheet'
import FloatingActionButton from '../components/ui/FloatingActionButton'
import LoadingSpinner from '../components/ui/LoadingSpinner'
import ErrorAlert from '../components/ui/ErrorAlert'
import { useRecipeOwnership } from '../hooks/useRecipeOwnership'
import { applyQuantityScale } from '../utils/quantityUtils'

function RecipeDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [searchParams, setSearchParams] = useSearchParams()
  const { isAuthenticated, loading: authLoading } = useAuth()
  const [recipe, setRecipe] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [showAuthModal, setShowAuthModal] = useState(false)
  const [isFavorited, setIsFavorited] = useState(false)
  const [checkingFavorite, setCheckingFavorite] = useState(true)
  const [variant, setVariant] = useState(null)
  const [aiSheetOpen, setAiSheetOpen] = useState(false)
  const [notesSheetOpen, setNotesSheetOpen] = useState(false)
  const [servingsMultiplier, setServingsMultiplier] = useState(1)
  const loadedAdjRef = useRef(null)

  const isOwner = useRecipeOwnership(recipe)

  const applyVariantFromResponse = useCallback((variantData, adjustments) => {
    setVariant({
      ...variantData,
      adjustments: adjustments || variantData.adjustments || variantData.adjustments_normalized || [],
    })
    setServingsMultiplier(1)
  }, [])

  const loadVariantFromQuery = useCallback(async (recipeId, adjParam) => {
    if (!adjParam) return
    const adjustments = adjParam.split(',').map((a) => a.trim()).filter(Boolean)
    if (adjustments.length === 0) return
    try {
      const response = await recipeAPI.generateVariant(recipeId, adjustments)
      applyVariantFromResponse(response.data, adjustments)
    } catch (err) {
      console.error('Failed to load variant from URL:', err)
    }
  }, [applyVariantFromResponse])

  useEffect(() => {
    fetchRecipe()
  }, [id])

  useEffect(() => {
    if (!authLoading) {
      checkFavoriteStatus()
    }
  }, [id, isAuthenticated, authLoading])

  // Restore variant from ?adj= once auth is ready (AI requires login)
  useEffect(() => {
    if (authLoading || !isAuthenticated || !recipe || variant) return
    const adjParam = searchParams.get('adj')
    if (!adjParam || loadedAdjRef.current === `${id}:${adjParam}`) return
    loadedAdjRef.current = `${id}:${adjParam}`
    loadVariantFromQuery(id, adjParam)
  }, [authLoading, isAuthenticated, recipe, id, variant, searchParams, loadVariantFromQuery])

  const checkFavoriteStatus = async () => {
    if (!isAuthenticated) {
      setCheckingFavorite(false)
      return
    }

    try {
      setCheckingFavorite(true)
      const response = await favoriteAPI.check(id)
      setIsFavorited(response.data.is_favorited)
    } catch {
      setIsFavorited(false)
    } finally {
      setCheckingFavorite(false)
    }
  }

  const handleFavoriteChange = (newValue) => {
    setIsFavorited(newValue)
  }

  const handleVariantGenerated = (variantData, adjustments) => {
    applyVariantFromResponse(variantData, adjustments)
    const adj = adjustments || variantData.adjustments || []
    setSearchParams(adj.length ? { adj: adj.join(',') } : {}, { replace: true })
    setAiSheetOpen(false)
  }

  const handleVariantReset = () => {
    setVariant(null)
    setServingsMultiplier(1)
    loadedAdjRef.current = null
    setSearchParams({}, { replace: true })
  }

  const handleVariantUpdated = (updatedVariant) => {
    setVariant((prev) => ({
      ...prev,
      ...updatedVariant,
      adjustments: prev?.adjustments || updatedVariant.adjustments || [],
    }))
  }

  const fetchRecipe = async () => {
    try {
      setLoading(true)
      const response = await recipeAPI.getById(id)
      setRecipe(response.data)
      setError(null)
      setVariant(null)
      setServingsMultiplier(1)
      loadedAdjRef.current = null
    } catch (err) {
      console.error('Error fetching recipe:', err)
      setError('Failed to load recipe.')
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="container mx-auto px-4 py-8">
        <LoadingSpinner message="Loading recipe..." />
      </div>
    )
  }

  if (error || !recipe) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="text-center py-12">
          <ErrorAlert
            message={error || 'Recipe not found'}
            actionText="Back to Home"
            onAction={() => navigate('/')}
            variant="error"
          />
        </div>
      </div>
    )
  }

  const quantityMap = variant?.quantity_map || recipe.quantity_map
  const baseBlocks = variant ? variant.modified_blocks : recipe.recipe
  const displayBlocks = applyQuantityScale(baseBlocks, quantityMap, servingsMultiplier)

  const aiPanelProps = {
    recipeId: id,
    onVariantGenerated: handleVariantGenerated,
    onReset: handleVariantReset,
    hasActiveVariant: variant !== null,
    onAuthRequired: () => {
      setAiSheetOpen(false)
      setShowAuthModal(true)
    },
  }

  return (
    <div className="container mx-auto px-4 py-6 sm:py-8">
      <div className="max-w-[1600px] mx-auto pt-12 lg:pt-0">
        <button
          onClick={() => navigate('/')}
          className="mb-4 text-gray-600 hover:text-orange-500 transition flex items-center"
        >
          <span className="mr-2">←</span> Back to Recipes
        </button>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
          {/* Desktop: left AI panel */}
          <div className="hidden lg:block lg:col-span-2">
            <div className="sticky top-24">
              <div className="bg-gradient-to-br from-purple-50 to-pink-50 rounded-lg shadow-lg p-4 border-2 border-purple-200">
                <h3 className="text-sm font-bold text-purple-900 mb-3">AI Adjust</h3>
                <AIAdjustmentPanel {...aiPanelProps} />
              </div>
            </div>
          </div>

          {/* Recipe content (full width on mobile, center on desktop) */}
          <div className="lg:col-span-6 space-y-6">
            <RecipeHeader
              recipe={recipe}
              variant={variant}
              isOwner={isOwner}
              isFavorited={isFavorited}
              onFavoriteChange={handleFavoriteChange}
              onAuthRequired={() => setShowAuthModal(true)}
              onEdit={() => navigate(`/recipes/${recipe.id}/edit`)}
              onVariantUpdated={handleVariantUpdated}
            />

            {quantityMap?.items?.length > 0 && (
              <ServingsControl
                baseServings={quantityMap.base_servings || 4}
                multiplier={servingsMultiplier}
                onChange={setServingsMultiplier}
              />
            )}

            <div className={`bg-white rounded-lg shadow-lg p-4 sm:p-8 ${variant ? 'border-2 border-purple-200' : ''}`}>
              <RecipeBlockRenderer
                blocks={displayBlocks}
                className={variant ? 'variant-highlight' : ''}
              />
            </div>

            <CommentsSection
              recipeId={recipe.id}
              onAuthRequired={() => setShowAuthModal(true)}
            />
          </div>

          {/* Desktop: right notes panel */}
          <div className="hidden lg:block lg:col-span-4">
            <div className="sticky top-24 h-[calc(100vh-8rem)]">
              <NotesSection
                recipeId={recipe.id}
                isFavorited={isFavorited}
                onAuthRequired={() => setShowAuthModal(true)}
              />
            </div>
          </div>
        </div>
      </div>

      {/* Mobile only: FABs + sheets */}
      <div className="lg:hidden">
        <FloatingActionButton
          position="left"
          label="AI Adjust"
          active={aiSheetOpen || !!variant}
          badge={!!variant}
          onClick={() => {
            setNotesSheetOpen(false)
            setAiSheetOpen(true)
          }}
        >
          ✦
        </FloatingActionButton>

        <FloatingActionButton
          position="right"
          label="Notes"
          active={notesSheetOpen}
          onClick={() => {
            setAiSheetOpen(false)
            setNotesSheetOpen(true)
          }}
        >
          ✎
        </FloatingActionButton>

        <SideSheet
          isOpen={aiSheetOpen}
          onClose={() => setAiSheetOpen(false)}
          title="AI Adjust"
          side="left"
        >
          <AIAdjustmentPanel {...aiPanelProps} />
        </SideSheet>

        <SideSheet
          isOpen={notesSheetOpen}
          onClose={() => setNotesSheetOpen(false)}
          title="My Notes"
          side="right"
        >
          <div className="h-[min(60vh,480px)]">
            <NotesSection
              recipeId={recipe.id}
              isFavorited={isFavorited}
              onAuthRequired={() => {
                setNotesSheetOpen(false)
                setShowAuthModal(true)
              }}
              compact
            />
          </div>
        </SideSheet>
      </div>

      <AuthModal
        isOpen={showAuthModal}
        onClose={() => setShowAuthModal(false)}
      />
    </div>
  )
}

export default RecipeDetail
